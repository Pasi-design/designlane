import re
import json
import html
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
from datetime import datetime, timezone
COUNTRIES=json.loads((Path(__file__).resolve().parents[1]/'config/countries.json').read_text())
ALIASES={**{v.lower():k for k,v in COUNTRIES.items() if len(v)>3 and k not in ('GE','TD','NE','ML','OM','JO','JE','IM','CG','CD')}, 'usa':'US','u.s.':'US','u.s.a.':'US','united states of america':'US','uk':'GB','u.k.':'GB','great britain':'GB','england':'GB','scotland':'GB','south korea':'KR','uae':'AE','czech republic':'CZ'}
# Only explicit location labels; avoid guessing country from ambiguous names.
CITIES={'colombo':'LK','nugegoda':'LK','bambalapitiya':'LK','piliyandala':'LK','kandy':'LK','galle':'LK','jaffna':'LK','negombo':'LK','malabe':'LK','moratuwa':'LK','port city':'LK','london':'GB','san francisco':'US','new york':'US','seattle':'US','boston':'US','los angeles':'US','toronto':'CA','vancouver':'CA','berlin':'DE','munich':'DE','paris':'FR','amsterdam':'NL','dublin':'IE','sydney':'AU','melbourne':'AU','bengaluru':'IN','bangalore':'IN','mumbai':'IN','hyderabad':'IN','tokyo':'JP','dubai':'AE','singapore':'SG','stockholm':'SE','helsinki':'FI','copenhagen':'DK','lisbon':'PT','barcelona':'ES','madrid':'ES','zurich':'CH','tel aviv':'IL','warsaw':'PL','prague':'CZ'}
REGIONS={
 'APAC':'AU BN KH CN FJ HK IN ID JP KR LA LK MY MV MM MN NP NZ PK PH SG TW TH TL VN BD BT'.split(),
 'Europe':'AL AD AT BY BE BA BG HR CY CZ DK EE FI FR DE GR HU IS IE IT XK LV LI LT LU MT MD MC ME NL MK NO PL PT RO SM RS SK SI ES SE CH TR UA GB VA'.split(),
 'EU':'AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE'.split(),
 'EMEA':'AL AD AT BH BE BA BG HR CY CZ DK EE FI FR DE GR HU IS IE IL IT JO KW LV LI LT LU MT MD MC ME NL MK NO OM PL PT QA RO SA RS SK SI ES SE CH TR UA AE GB ZA EG MA KE NG GH TN'.split(),
 'LATAM':'AR BO BR CL CO CR CU DO EC SV GT HN MX NI PA PY PE UY VE'.split(),
 'North America':['US','CA','MX']
}
class Plain(HTMLParser):
    def __init__(self): super().__init__(); self.parts=[]
    def handle_data(self,data): self.parts.append(data)
def plain(s):
    p=Plain(); p.feed(html.unescape(str(s or ''))); return re.sub(r'\s+',' ',' '.join(p.parts)).strip()
def is_design(title):
    t=title.lower().replace('–','-')
    if re.search(r'\b(?:software engineer(?:ing)?|full[- ]stack|backend|back-end|frontend|front-end|product management|physical engineering)\b',t):return False
    return bool(re.search(r'\b(?:product design(?:er| lead| manager| director)?|ux(?:/ui)?|ui/ux|ui designer|user experience|user interface|interaction design|design systems?|experience design(?:er)?|ux research|usability research)\b',t)) and not bool(re.search(r'\b(?:industrial|fashion|interior|mechanical|hardware|electrical|sales|recruiter|marketing|product design engineer)\b',t))
def seniority(t):
    if re.search(r'\b(?:intern(?:ship)?|trainee|apprentice)\b',t,re.I): return 'Internship'
    if re.search(r'\b(?:head|director|principal|staff|lead|manager|vp|vice president)\b',t,re.I):return 'Lead / Staff'
    if re.search(r'\b(?:senior|sr\.?|iii)\b',t,re.I):return 'Senior'
    if re.search(r'\b(?:junior|jr\.?|associate|entry.level|graduate)\b',t,re.I):return 'Junior'
    if re.search(r'\b(?:mid.level|intermediate|ii)\b',t,re.I):return 'Mid-level'
    return 'Not specified'
def countries_from(s, city=False):
    original=str(s or '')
    s=original.lower()
    found={code for word,code in ALIASES.items() if re.search(r'(?<!\w)'+re.escape(word)+r'(?!\w)',s)}
    if re.search(r'(?<!\w)us(?!\w)',s) and re.search(r'(?<!\w)US(?!\w)',str(original)):found.add('US')
    if re.search(r'(?<!\w)UK(?!\w)',str(original)):found.add('GB')
    if city:
        found.update(code for word,code in CITIES.items() if re.search(r'(?<!\w)'+re.escape(word)+r'(?!\w)',s))
    return sorted(found)
def regions_from(s):
    rules={'APAC':r'\b(?:apac|asia[- ]pacific)\b','Europe':r'\beurope\b','EU':r'\b(?:eu|european union)\b','EMEA':r'\bemea\b','LATAM':r'\b(?:latam|latin america)\b','North America':r'\bnorth america\b'}
    return [k for k,v in rules.items() if re.search(v,s,re.I)]
def arrange(raw, description):
    w=re.sub(r'[^a-z]','',str(raw.get('workplace') or '').lower())
    if w in ('remote','hybrid','onsite','inoffice'):return {'remote':'Remote','hybrid':'Hybrid','onsite':'Onsite','inoffice':'Onsite'}[w]
    loc=raw.get('location','')
    if re.search(r'\bhybrid\b',loc,re.I):return 'Hybrid'
    if re.search(r'\b(?:on[- ]?site|in.office)\b',loc,re.I):return 'Onsite'
    if re.search(r'\bremote\b|\bwork from anywhere\b',loc,re.I):return 'Remote'
    # Only explicit statements in the body, no default onsite.
    if re.search(r'\b(?:this (?:role|position|job) is (?:a )?hybrid|hybrid work (?:model|arrangement))\b',description,re.I):return 'Hybrid'
    if re.search(r'\bthis (?:role|position|job) is (?:a )?(?:fully )?remote\b',description,re.I):return 'Remote'
    if re.search(r'\bthis (?:role|position|job) is (?:a )?(?:fully )?(?:on[- ]?site|in.office)\b',description,re.I):return 'Onsite'
    return 'Not specified'
def safe_url(url):
    try:
        p=urlsplit(url or '')
        return url if p.scheme=='https' and p.hostname and not p.username and not p.password else None
    except ValueError:return None
def canonical_url(url):
    p=urlsplit(url)
    params=[(k,v) for k,v in parse_qsl(p.query) if not (k.startswith('utm_') or k in ('gh_src','source','ref'))]
    return urlunsplit((p.scheme,p.netloc.lower(),p.path.rstrip('/'),urlencode(sorted(params)),''))
def normalize(raw, company, now):
    url=safe_url(raw.get('url'))
    if not url or not is_design(raw.get('title','')):return None
    t=plain(raw['title']);
    if not t or not is_design(t):return None
    loc=plain(raw.get('location')) or 'Not specified'; desc=plain(raw.get('description'))
    work=arrange(raw,desc)
    codes=set(countries_from(loc,city=True))
    if raw.get('country') in COUNTRIES:codes.add(raw['country'])
    for a in raw.get('addresses',[]):
        a=a.get('postalAddress',a) if isinstance(a,dict) else {}
        c=a.get('addressCountry','')
        if c in COUNTRIES:codes.add(c)
        else:codes.update(countries_from(c))
    scope='Not specified'; eligible=[]; regions=[]; evidence=''
    work_options=list(dict.fromkeys([work]+[w for w in raw.get('workOptions',[]) if w in ('Remote','Hybrid','Onsite')]))
    if 'Remote' in work_options:
        # A location on a remote posting is evidence of geographic scope, not work authorization.
        if re.search(r'\b(?:worldwide|work from anywhere|anywhere in the world|global remote|remote global)\b',loc,re.I) and not codes and not regions_from(loc):
            scope='Worldwide';evidence=loc
        else:
            remote_parts=[part.strip() for part in loc.split(';') if re.search(r'\bremote\b',part,re.I)]
            remote_loc='; '.join(re.sub(r'^.*?(?=\bremote\b)', '', part, flags=re.I) for part in remote_parts) or loc
            remote_codes=set(countries_from(remote_loc,city=False))
            if not remote_parts or raw.get('country')=='LK':remote_codes.update(codes)
            regions=regions_from(remote_loc)
            # Narrow explicit sentences in the description; never infer from generic benefits.
            matches=re.findall(r'\b(?:must (?:be based|reside|live)|only open to candidates|remote (?:work )?(?:only )?(?:within|in|from))\s+(?:in\s+|from\s+)?([^.!?;]{1,110})',desc,re.I)
            restricted=set(); restricted_regions=[]
            for m in matches:
                restricted.update(countries_from(m));restricted_regions.extend(regions_from(m))
            if restricted or restricted_regions:
                eligible=sorted(restricted);regions=list(dict.fromkeys(restricted_regions));evidence='Explicit location restriction in posting'
            else:
                eligible=sorted(remote_codes);evidence=remote_loc if eligible or regions else ''
            if eligible or regions:scope='Restricted'
            elif re.search(r'\b(?:we hire worldwide|work from anywhere in the world|remote from anywhere in the world)\b',desc,re.I) and not re.search(r'\b(?:must be based|only open|eligibility|work authorization|work authorisation)\b',desc,re.I):
                scope='Worldwide';evidence='Explicit worldwide language in posting'
        # Prefer restrictions whenever contradictory evidence appears.
        if scope=='Worldwide' and re.search(r'\b(?:must (?:be based|reside|live)|only open to candidates|remote (?:work )?(?:only )?(?:within|in|from))\b',desc,re.I):
            scope='Not specified';evidence='Worldwide label with possible restrictions; verify posting'
    skills=[s for s in ['Figma','Prototyping','Wireframing','User research','Usability testing','Design systems','Interaction design','Accessibility','Visual design','HTML','CSS','Framer','Sketch'] if re.search(r'(?<!\w)'+re.escape(s)+r'(?!\w)',desc,re.I)]
    return {'id':f"{company['source']}:{company['board']}:{raw['external_id']}",'sourceKey':f"{company['source']}:{company['board']}",'title':t,'company':company['company'],'location':loc,'countries':sorted(codes),'workplace':work,'workOptions':work_options,'remoteScope':scope,'eligibleCountries':eligible,'eligibleRegions':regions,'eligibilityEvidence':evidence,'seniority':seniority(t),'employment':plain(raw.get('employment')) or 'Not specified','skills':skills,'url':url,'source':company['source'],'postedAt':raw.get('posted') or None,'firstSeen':now,'verifiedAt':now,'status':'active','missingCount':0,'sample':False,'sharedPage':bool(raw.get('sharedPage')),'market':company.get('market','International')}
