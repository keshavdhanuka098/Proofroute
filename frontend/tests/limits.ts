import assert from 'node:assert';
import {Fault,Faults,MODELS,benchmark,loadRequests,outcomeLabel,route} from '../src/data';
import cases from '../../shared/parity.json';
const F:Fault[]=['ok','down','slow','degraded'],R=loadRequests();
const faultSets:Faults[]=[{},...MODELS.flatMap(m=>F.slice(1).map(f=>({[m.id]:f}))),{ember:'down',quartz:'down'},{vector:'down',atlas:'slow'},Object.fromEntries(MODELS.map(m=>[m.id,'down' as Fault]))];
const seen={decisions:0,repeatedChecks:0,retryPassed:0,strictFailedWithheld:0,exhausted:0};
for(const cost of [.3,.4,.48,.5,1.32,1.8,2.5,4,4.2,9,9.6,13,20])for(const latency of [180,300,460,760,1100,1500,2000,2500,4500])for(const strict of [false,true])for(const faults of faultSets)for(const on of [true,false])for(const r of R){
 const d=route(r,{cost,latency,reliability:80,strict},faults,on),last=d.attempts.at(-1);seen.decisions++;
 assert(d.cost<=cost+1e-9&&d.latency<=latency,'limit exceeded');
 assert(d.attempts.every(a=>faults[a.model]!=='down'),'called a model that is down');
 if(strict&&d.served)assert(last?.checked&&last.passed,'strict served an unchecked or failed answer');
 if(d.attempts.filter(a=>a.checked).length>1){seen.repeatedChecks++;if(last?.passed)seen.retryPassed++}
 if(strict&&last&&!last.passed){seen.strictFailedWithheld++;assert(!d.served)}
 assert.strictEqual(d.verified,!!(d.served&&last?.checked&&last.passed),'verified must describe the final response');
 if(!d.verified&&d.served)assert(outcomeLabel(d).startsWith('Served'),'unverified response mislabelled');
 if(d.status.includes('budget'))seen.exhausted++}
for(const k of Object.values(seen))assert(k>0,'a scenario was never exercised');
const rows=benchmark(R,{cost:10,latency:2000,reliability:90,strict:true},{});
for(const row of rows)assert.deepStrictEqual(row.ids,R.map(r=>r.id),'benchmark requests differ');
console.log(seen);
for(const c of cases){let i=0;const d=route({id:'P',task:'p',difficulty:c.difficulty,minute:0},{cost:c.max_cost,latency:c.max_latency,reliability:90,strict:c.strict},{},true,()=>!c.verdicts[i++]);
 assert.deepStrictEqual(d.attempts.map(a=>a.model),c.called,c.name);assert(Math.abs(d.cost-c.cost)<1e-9,c.name+' cost');assert.strictEqual(d.served,c.served,c.name);assert.strictEqual(d.verified,c.verified,c.name)}
console.log(cases.length+' shared parity cases passed');
