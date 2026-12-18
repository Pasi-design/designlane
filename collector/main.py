"""Collect public published job metadata; run with python -m collector.main."""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from .adapters import fetch
from .classifier import normalize, canonical_url
ROOT=Path(__file__).resolve().parents[1]
def timestamp():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def read(path,default):
    if not path.exists():return default
    return json.loads(path.read_text(encoding='utf-8'))
def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    os.replace(temp,path)
def collect_one(company, now):
    key=f"{company['source']}:{company['board']}"
    try:
        raws=fetch(company['source'],company['board'],company.get('region','global'),company)
        jobs=[j for raw in raws if (j:=normalize(raw,company,now))]
        return key, jobs, dict(company=company['company'],source=company['source'],board=company['board'],market=company.get('market','International'),url=company.get('url'),status='ok',checkedAt=now,designJobs=len(jobs),totalPublished=len(raws))
    except Exception as e:
        return key,None,dict(company=company['company'],source=company['source'],board=company['board'],market=company.get('market','International'),url=company.get('url'),status='error',checkedAt=now,error=f'{type(e).__name__}: {str(e)[:220]}')
def merge(old, results, now):
    previous={j['id']:j for j in old if not j.get('sample')}
    out=dict(previous)
    for key,jobs,report in results:
        if jobs is None:
            for oldj in previous.values():
                if oldj['sourceKey']==key and oldj['status']!='closed':
                    out[oldj['id']]={**oldj,'status':'stale'}
            continue
        seen=set()
        for j in jobs:
            seen.add(j['id'])
            if j['id'] in previous:j['firstSeen']=previous[j['id']]['firstSeen']
            out[j['id']]=j
        for oldj in previous.values():
            if oldj['sourceKey']==key and oldj['id'] not in seen:
                missed=oldj.get('missingCount',0)+1
                out[oldj['id']]={**oldj,'missingCount':missed,'status':'closed' if missed>=2 else 'stale'}
    # Keep original records for independent source monitoring; mark duplicates only for display.
    urls={}
    rank={'active':0,'stale':1,'closed':2}
    for j in sorted(out.values(),key=lambda x:(rank[x['status']],x['id'])):
        j.pop('duplicateOf',None)
        if j['status']=='closed':continue
        url=canonical_url(j['url'])
        if j.get('sharedPage'):url=(url,j['company'],j['title'],j['location'])
        if url in urls:j['duplicateOf']=urls[url]
        else:urls[url]=j['id']
    return sorted(out.values(),key=lambda j:j['id'])
def main():
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,default=ROOT/'config/companies.json');p.add_argument('--output',type=Path,default=ROOT/'public/data/jobs.json');p.add_argument('--workers',type=int,default=3);a=p.parse_args()
    companies=read(a.config,[])
    if not companies:raise SystemExit('No company boards configured.')
    keys=[(x['source'],x['board']) for x in companies]
    if len(keys)!=len(set(keys)):raise SystemExit('Duplicate company board configuration.')
    now=timestamp()
    old=read(a.output,{'jobs':[]})
    with ThreadPoolExecutor(max_workers=max(1,min(a.workers,4))) as pool:
        results=list(pool.map(lambda c:collect_one(c,now),companies))
    for _,_,report in results:print(report['company'],report['status'],report.get('designJobs',report.get('error')),flush=True)
    reports=[r for _,_,r in results]
    jobs=merge(old.get('jobs',[]),results,now)
    configured={f'{s}:{b}' for s,b in keys}
    jobs=[j for j in jobs if j['sourceKey'] in configured]
    # Bound retained closed records to 60 days from last successful verification.
    cutoff=datetime.now(timezone.utc).timestamp()-60*86400
    jobs=[j for j in jobs if j['status']!='closed' or datetime.fromisoformat(j['verifiedAt']).timestamp()>=cutoff]
    ok=sum(r['status']=='ok' for r in reports)
    write(a.output,{'version':1,'mode':'live','collectedAt':now,'successfulSources':ok,'configuredSources':len(companies),'sources':reports,'jobs':jobs})
    print(f'{ok}/{len(companies)} sources successful; {sum(j["status"]=="active" and not j.get("duplicateOf") for j in jobs)} active unique jobs',flush=True)
    # A total failure preserves data as stale, but signals failure to the workflow.
    return 0 if ok else 2
if __name__=='__main__':sys.exit(main())
