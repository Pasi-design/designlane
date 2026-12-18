"""Read-only public ATS endpoints. No private endpoints, login, or scraping."""
import json
import time
import urllib.request
import urllib.error
from urllib.parse import quote

def get_json(url):
    req = urllib.request.Request(url, headers={'Accept':'application/json','User-Agent':'DesignlaneJobFinder/1.0 (public job listings; read-only)'})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=25) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt:
                raise
            retry = exc.headers.get('Retry-After', '')
            if retry.isdigit() and int(retry) > 60:
                raise
            time.sleep(max(3, int(retry)) if retry.isdigit() else 5)
        except (TimeoutError, urllib.error.URLError):
            if attempt:
                raise
            time.sleep(3)

def greenhouse(board):
    data = get_json(f'https://boards-api.greenhouse.io/v1/boards/{quote(board,safe="")}/jobs?content=true')
    for j in data['jobs']:
        yield dict(external_id=j['id'], title=j['title'], location=(j.get('location') or {}).get('name',''), description=j.get('content',''), url=j.get('absolute_url'), posted=j.get('first_published'), workplace='', employment='', country='', addresses=[])

def lever(board, region='global'):
    host = 'api.eu.lever.co' if region=='eu' else 'api.lever.co'
    skip=0
    while True:
        data=get_json(f'https://{host}/v0/postings/{quote(board,safe="")}?mode=json&limit=100&skip={skip}')
        if not isinstance(data,list):
            raise ValueError('Unexpected Lever response')
        for j in data:
            c=j.get('categories') or {}
            locations=c.get('allLocations') or [c.get('location','')]
            yield dict(external_id=j['id'],title=j['text'],location='; '.join(x for x in locations if x),description=' '.join(j.get(k) or '' for k in ('descriptionPlain','additionalPlain')),url=j.get('applyUrl') or j.get('hostedUrl'),posted=None,workplace=j.get('workplaceType'),employment=c.get('commitment'),country=j.get('country'),addresses=[])
        if len(data)<100:
            break
        skip+=100
        if skip>=10000:
            raise ValueError('Pagination safety limit reached')
        time.sleep(0.3)

def ashby(board):
    data=get_json(f'https://api.ashbyhq.com/posting-api/job-board/{quote(board,safe="")}')
    for j in data['jobs']:
        if j.get('isListed') is False:
            continue
        addresses=[j.get('address') or {}]
        locations=[j.get('location') or '']
        for s in j.get('secondaryLocations') or []:
            if isinstance(s,dict):
                locations.append(s.get('location') or '')
                addresses.append(s.get('address') or {})
        yield dict(external_id=j['id'],title=j['title'],location='; '.join(dict.fromkeys(x for x in locations if x)),description=j.get('descriptionPlain') or j.get('descriptionHtml') or '',url=j.get('applyUrl') or j.get('jobUrl'),posted=j.get('publishedAt'),workplace=j.get('workplaceType') or ('Remote' if j.get('isRemote') is True else ''),employment=j.get('employmentType'),country='',addresses=addresses)

def fetch(source,board,region='global',config=None):
    if source=='greenhouse': return list(greenhouse(board))
    if source=='lever': return list(lever(board,region))
    if source=='ashby': return list(ashby(board))
    if source=='smartrecruiters':return list(smartrecruiters(board,(config or {}).get('country','')))
    if source=='careerpage':
        from .careerpages import careerpage
        return careerpage(config or {})
    raise ValueError('Unsupported provider')

def smartrecruiters(board, country=''):
    from .classifier import is_design, COUNTRIES
    base=f'https://api.smartrecruiters.com/v1/companies/{quote(board,safe="")}/postings'
    offset=0
    while True:
        data=get_json(f'{base}?destination=PUBLIC&limit=100&offset={offset}'+('&country='+quote(country.lower()) if country else ''))
        content=data['content']
        for j in content:
            if j.get('visibility','PUBLIC')!='PUBLIC' or not is_design(j.get('name','')):continue
            loc=j.get('location') or {}; c=(loc.get('country') or '').upper()
            location=loc.get('fullLocation') or ', '.join(x for x in [loc.get('city'),loc.get('region'),COUNTRIES.get(c,c)] if x)
            work='Hybrid' if loc.get('hybrid') is True else 'Remote' if loc.get('remote') is True else ''
            yield dict(external_id=j['id'],title=j['name'],location=location,description='',url=f'https://jobs.smartrecruiters.com/{quote(board,safe="")}/{quote(str(j["id"]),safe="")}',posted=j.get('releasedDate'),workplace=work,employment=(j.get('typeOfEmployment') or {}).get('label'),country=c,addresses=[])
        offset+=len(content)
        if offset>=data['totalFound']:break
        if not content or offset>=10000:raise ValueError('Incomplete SmartRecruiters pagination')
        time.sleep(0.4)
