"""Link-only index of explicitly configured public employer career pages.
No crawling arbitrary links, no JavaScript bypass, no copying descriptions.
"""
import hashlib
import json
import re
import urllib.request
import urllib.error
from urllib.parse import urlsplit,urljoin
from urllib.robotparser import RobotFileParser
from datetime import datetime,timezone
from lxml import html
from .classifier import is_design, COUNTRIES, safe_url
UA='DesignlaneJobFinder/2.0'
def get_text(url):
    req=urllib.request.Request(url,headers={'User-Agent':UA,'Accept':'text/html,text/plain,application/json'})
    with urllib.request.urlopen(req,timeout=18) as r:
        data=r.read(3_000_001)
        if len(data)>3_000_000: raise ValueError('Page too large')
        return data.decode(r.headers.get_content_charset() or 'utf-8',errors='replace'),r.url,r.headers.get('X-Robots-Tag','')
def allowed(url):
    p=urlsplit(url)
    robots=f'{p.scheme}://{p.netloc}/robots.txt'
    try: body,_,_=get_text(robots)
    except urllib.error.HTTPError as e:
        if e.code in (404,410):return
        raise
    if re.search(r'<(?:html|!doctype)\b',body,re.I):raise ValueError('Unrecognized robots.txt response; manual review needed')
    if re.search(r'content-signal\s*:[^\n]*search\s*=\s*no',body,re.I):raise ValueError('Source prohibits search indexing')
    rp=RobotFileParser();rp.parse(body.splitlines())
    if not rp.can_fetch(UA,url):raise ValueError('Disallowed by robots.txt')
def clean(e):
    return ' '.join((e.text_content() if hasattr(e,'text_content') else str(e)).split())
def val(node, xp):
    values=node.xpath(xp) if xp else []
    return ' '.join(clean(x) for x in values if clean(x))
def stable_id(*parts):
    return hashlib.sha256('|'.join(parts).encode()).hexdigest()[:24]
def employment(t):
    t=t.lower().replace('_',' ').replace('-',' ')
    labels=[]
    for expr,label in [(r'\bfull\s*time\b','Full-time'),(r'\bpart\s*time\b','Part-time'),(r'\binternship\b','Internship'),(r'\bcontract\b','Contract'),(r'\bpermanent\b','Permanent'),(r'\btemporary\b','Temporary')]:
        if re.search(expr,t):labels.append(label)
    return ' / '.join(labels)
def options(t):
    return [name for pat,name in [(r'\bhybrid\b','Hybrid'),(r'\bremote\b','Remote'),(r'\b(?:on[ -]?site|in[ -]office)\b','Onsite')] if re.search(pat,t,re.I)]
def workplace(t):
    # Mixed hybrid/remote adverts retain hybrid as the primary arrangement.
    if re.search(r'\bhybrid\b',t,re.I):return 'Hybrid'
    if re.search(r'\bremote\b',t,re.I):return 'Remote'
    if re.search(r'\b(?:on[ -]?site|in[ -]office)\b',t,re.I):return 'Onsite'
    return ''
def expired(s):
    if not s:return False
    try:
        dt=datetime.fromisoformat(s.replace('Z','+00:00'))
        if dt.tzinfo is None:dt=dt.replace(tzinfo=timezone.utc)
        return dt<datetime.now(timezone.utc)
    except (ValueError,TypeError):return False
def listify(x):return x if isinstance(x,list) else [x] if x else []
def json_objects(value):
    if isinstance(value,list):
        for x in value:yield from json_objects(x)
    elif isinstance(value,dict):
        if 'JobPosting' in listify(value.get('@type')):yield value
        if '@graph' in value:yield from json_objects(value['@graph'])
def parse_page(body,url,cfg):
    doc=html.fromstring(body)
    if any(re.search(r'\bnoindex\b',str(s),re.I) for s in doc.xpath('//meta[translate(@name,"ROBOTS","robots")="robots"]/@content')):raise ValueError('Page requests noindex')
    if cfg.get('format')=='jsonld':
        records=[]
        for s in doc.xpath('//script[@type="application/ld+json"]/text()'):
            try:records.extend(json_objects(json.loads(s)))
            except ValueError:continue
        if not records:raise ValueError('JobPosting data absent; check markup')
        for j in records:
            if expired(j.get('validThrough')) or not is_design(j.get('title','')):continue
            title=j['title']; addresses=[p.get('address') or {} for p in listify(j.get('jobLocation')) if isinstance(p,dict)]
            locations=[]
            for a in addresses:
                if isinstance(a,str):locations.append(a);continue
                country=a.get('addressCountry','')
                locality=str(a.get('addressLocality') or '')
                label=COUNTRIES.get(str(country).upper(),country)
                locations.append(', '.join(str(i) for i in [locality,a.get('addressRegion'),label if label and str(label).lower() not in locality.lower() else ''] if i))
            loc='; '.join(x for x in locations if x)
            loc_req=', '.join(x.get('name','') for x in listify(j.get('applicantLocationRequirements')) if isinstance(x,dict))
            work='Remote' if j.get('jobLocationType')=='TELECOMMUTE' else ''
            if work=='Remote' and loc_req:loc='Remote - '+loc_req
            # A configured role-header XPath reads only this listing's visible arrangement.
            if cfg.get('metadata_xpath'):
                metadata=val(doc,cfg['metadata_xpath']);work=work or workplace(metadata)
                if work=='Remote' and loc_req:loc='Remote - '+loc_req
            if cfg.get('job_metadata_xpath'):
                nodes=doc.xpath(cfg['job_metadata_xpath'])
                for n in nodes:
                    if clean(n.xpath('.//h3')[0])==title:
                        work=workplace(n.get('data-job-arrangement','') or val(n,'.//*[@data-job-arrangement]/@data-job-arrangement')) or work
            target=urljoin(url,j.get('url') or url)
            yield dict(external_id=stable_id(title,target),title=title,location=loc,description=j.get('description',''),url=target,posted=j.get('datePosted'),workplace=work,employment=employment(' '.join(listify(j.get('employmentType')))),country='',addresses=[a for a in addresses if isinstance(a,dict)],sharedPage=False)
        return
    cards=doc.xpath(cfg['cards_xpath'])
    if not cards:raise ValueError('Career listing markup changed or no cards; needs review')
    for card in cards:
        title=val(card,cfg['title_xpath'])
        if not title or not is_design(title):continue
        location=val(card,cfg['location_xpath'])
        local=bool(re.search(r'\b(?:sri lanka|colombo|nugegoda|bambalapitiya|piliyandala)\b',location,re.I))
        if not local and not cfg.get('allow_unknown_location'):continue
        if local and cfg.get('location_label'):location=cfg['location_label']
        if not local:location='Not specified'
        meta=val(card,cfg['metadata_xpath'])
        if work:=workplace(meta):
            if work=='Remote' and not local:location='Remote — eligibility not specified'
        target=val(card,cfg.get('link_xpath'))
        target=urljoin(url,target) if target and not target.startswith(('mailto:','#','javascript:')) else url
        # External application links can lead to social login; prefer the original employer page.
        if not safe_url(target) or urlsplit(target).hostname!=urlsplit(url).hostname:target=url
        yield dict(external_id=stable_id(title,target,location),title=title,location=location,description=clean(card),url=target,posted=None,workplace=workplace(meta),employment=employment(meta),country='LK' if local else '',addresses=[],workOptions=options(meta),sharedPage=(target==url))
def careerpage(cfg):
    url=cfg['url']
    if not safe_url(url):raise ValueError('HTTPS career page required')
    allowed(url)
    body,final,robots=get_text(url)
    if 'noindex' in robots.lower():raise ValueError('HTTP noindex directive')
    if urlsplit(final).hostname!=urlsplit(url).hostname:raise ValueError('Unexpected redirect; review source')
    rows=list(parse_page(body,final,cfg))
    if not cfg.get('enrich_jsonld'):return rows
    result=[]
    for row in rows:
        if row['url']==final:result.append(row);continue
        try:
            allowed(row['url']);details,detailurl,flags=get_text(row['url'])
            if 'noindex' in flags.lower() or urlsplit(detailurl).hostname!=urlsplit(final).hostname:continue
            parsed=list(parse_page(details,detailurl,{'format':'jsonld'}))
            match=next((j for j in parsed if j['title']==row['title']),None)
            if not match:continue # a structured detail posting that has expired is not live
            row['posted']=match.get('posted');row['description']=match.get('description') or row['description']
        except (OSError,ValueError,KeyError):pass # index still advertises role; leave date unknown
        result.append(row)
    return result
