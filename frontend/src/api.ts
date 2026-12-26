import {Decision,estimate,outcomeLabel} from './data';
export interface LiveResult{mode:'simulated'|'live';served:boolean;verified:boolean;label:string;answer:string|null;status:string;stop:string;latency_ms:number;cost_usd_per_1k:number;attempts:{model:string;format:string;factual:string}[]}
export interface GenerateBody{prompt:string;tiers:string[];max_cost_usd_per_1k:number;max_latency_ms:number;strict:boolean;check_first:boolean;reference?:string;sim?:{verdicts:boolean[];latency_ms:Record<string,number>}}
const url=(import.meta as unknown as {env:Record<string,string|undefined>}).env.VITE_API_URL;
export const api={source:url?'FastAPI backend '+url:'Simulation mode',
 estimate:async(p:string)=>{await new Promise(r=>setTimeout(r,250));return estimate(p)},
 generate:async(body:GenerateBody,d:Decision):Promise<LiveResult>=>{
  // Without a backend, report exactly what the local routing decision did.
  if(!url)return{mode:'simulated',served:d.served,verified:d.verified,label:outcomeLabel(d),answer:d.served?'[SIMULATED] No model ran. Set VITE_API_URL to generate a real response.':null,status:d.status,stop:'',latency_ms:d.latency,cost_usd_per_1k:d.cost,attempts:d.attempts.map(a=>({model:a.model,format:'not_run',factual:a.checked?(a.passed?'pass (simulated)':'fail (simulated)'):'not_run'}))};
  const r=await fetch(url+'/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal:AbortSignal.timeout(body.max_latency_ms+5000)});
  if(!r.ok)throw new Error('Backend returned '+r.status);const j:LiveResult=await r.json();
  if(typeof j.served!=='boolean'||typeof j.verified!=='boolean'||typeof j.label!=='string'||!Array.isArray(j.attempts))throw new Error('Unexpected response shape');
  if(j.verified&&(!j.served||j.status!=='passed'))throw new Error('Backend claimed verification without a passing check');
  if(body.strict&&j.served&&!j.verified)return{...j,served:false,answer:null,label:'Withheld'};return j}};
