import regions from './regions.json' with {type:'json'};
export const workTypes=['All','Remote','Hybrid','Onsite','Not specified'];
export const levels=['Internship','Junior','Mid-level','Senior','Lead / Staff','Not specified'];
export const defaults={query:'',country:'',city:'',workplace:'All',seniority:[],scope:'Any',includeUnknown:false,includeStale:false,sort:'newest',localOnly:false,postedWithin:'',verifiedWithin:'',includeLocalUnknown:false};
export function hasWork(job,work){return (job.workOptions||[job.workplace]).includes(work)}
export function remoteEligible(job,country){
  if(!country)return true;
  if(job.remoteScope==='Worldwide')return true;
  return (job.eligibleCountries||[]).includes(country)||(job.eligibleRegions||[]).some(r=>(regions[r]||[]).includes(country));
}
export function eligible(job,country){
  if(!country)return true;
  return ((job.workOptions||[job.workplace]).some(w=>w!=='Remote')&&(job.countries||[]).includes(country))||(hasWork(job,'Remote')&&remoteEligible(job,country));
}
export function filterJobs(jobs,f,savedOnly=false,saved=[]){
  const q=f.query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  return jobs.filter(j=>{
    if(j.duplicateOf||(!savedOnly&&j.status==='closed')||(!savedOnly&&!f.includeStale&&j.status==='stale'))return false;
    if(savedOnly&&!saved.includes(j.id))return false;
    if(f.workplace!=='All'&&!hasWork(j,f.workplace))return false;
    if(f.seniority.length&&!f.seniority.includes(j.seniority))return false;
    if(f.localOnly&&!(j.countries||[]).includes(f.country||'LK')&&!(f.includeLocalUnknown&&j.market==='Sri Lanka'&&!(j.countries||[]).length))return false;
    if(f.country&&!f.localOnly&&!(f.workplace==='Remote'?remoteEligible(j,f.country):eligible(j,f.country))&&!(f.includeUnknown&&hasWork(j,'Remote')&&j.remoteScope==='Not specified'))return false;
    if(f.postedWithin&&(!j.postedAt||!Number.isFinite(Date.parse(j.postedAt))||Date.now()-Date.parse(j.postedAt)>Number(f.postedWithin)*86400000))return false;
    if(f.verifiedWithin&&(!j.verifiedAt||!Number.isFinite(Date.parse(j.verifiedAt))||Date.now()-Date.parse(j.verifiedAt)>Number(f.verifiedWithin)*86400000))return false;
    if(f.city&&!j.location.toLowerCase().includes(f.city.trim().toLowerCase()))return false;
    if(f.scope!=='Any'&&(!hasWork(j,'Remote')||j.remoteScope!==f.scope))return false;
    const hay=[j.title,j.company,j.location,j.workplace,j.seniority,...(j.skills||[])].join(' ').toLowerCase();
    return q.every(x=>hay.includes(x));
  }).sort((a,b)=>f.sort==='company'?a.company.localeCompare(b.company)||a.title.localeCompare(b.title):(Date.parse(b.postedAt||b.firstSeen)||0)-(Date.parse(a.postedAt||a.firstSeen)||0)||a.company.localeCompare(b.company));
}
