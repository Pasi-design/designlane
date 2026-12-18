import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {filterJobs,defaults,eligible} from '../src/filters.js';
const jobs=JSON.parse(readFileSync(new URL('../public/data/demo.json',import.meta.url))).jobs;
test('Sri Lanka location includes local, APAC and worldwide jobs, not US-only or unknown',()=>{
 const found=filterJobs(jobs,{...defaults,country:'LK'});
 assert.deepEqual(found.map(j=>j.id).sort(),['demo:0','demo:1','demo:3','demo:4']);
});
test('country + remote eligibility toggle',()=>{
 const f={...defaults,country:'LK',workplace:'Remote'};
 assert.equal(filterJobs(jobs,f).length,2);
 assert.equal(filterJobs(jobs,{...f,includeUnknown:true}).length,3);
});
test('hybrid, onsite, search and seniority compose',()=>{
 assert.equal(filterJobs(jobs,{...defaults,country:'LK',workplace:'Hybrid',query:'Figma',seniority:['Mid-level']}).length,1);
 assert.equal(filterJobs(jobs,{...defaults,workplace:'Onsite'}).length,2);
});
test('saved and stale behavior',()=>{
 assert.equal(filterJobs(jobs,defaults,true,['demo:0']).length,1);
 const j={...jobs[0],status:'stale'};
 assert.equal(filterJobs([j],defaults).length,0);
 assert.equal(filterJobs([j],{...defaults,includeStale:true}).length,1);
 assert.equal(filterJobs([{...j,status:'closed'}],defaults,true,[j.id]).length,1);
 assert.equal(filterJobs([{...j,duplicateOf:'other'}],defaults,true,[j.id]).length,0);
});
test('remote scope does not accept every country',()=>{
 assert.equal(eligible(jobs.find(j=>j.id==='demo:5'),'LK'),false);
});
test('Sri Lanka quick filter distinguishes local roles from international remote eligibility',()=>{
 const local=filterJobs(jobs,{...defaults,country:'LK',localOnly:true});
 assert.deepEqual(local.map(j=>j.id).sort(),['demo:1','demo:4']);
 assert.equal(filterJobs(jobs,{...defaults,country:'LK',workplace:'Remote'}).length,2);
});
test('date filters do not invent dates',()=>{
 const fresh={...jobs[0],id:'recent',postedAt:new Date().toISOString(),verifiedAt:new Date().toISOString()};
 const old={...jobs[0],id:'old',postedAt:'2020-01-01',verifiedAt:'2020-01-01'};
 assert.deepEqual(filterJobs([fresh,old,jobs[0]],{...defaults,postedWithin:'7',verifiedWithin:'1'}).map(j=>j.id),['recent']);
});
test('multi-arrangement roles are eligible for remote and hybrid without assuming global access',()=>{
 const role={...jobs[0],id:'multi',workplace:'Hybrid',workOptions:['Hybrid','Remote'],remoteScope:'Restricted',eligibleCountries:['LK'],countries:['LK']};
 assert.equal(filterJobs([role],{...defaults,country:'LK',workplace:'Remote'}).length,1);
 assert.equal(filterJobs([role],{...defaults,country:'US',workplace:'Remote'}).length,0);
 assert.equal(filterJobs([role],{...defaults,country:'LK',workplace:'Hybrid'}).length,1);
});
