// All demonstration data is SIMULATED. Swap `loadRequests` for a FastAPI call to go live.
import SHARED from '../../shared/models.json';
export type Fault='ok'|'down'|'slow'|'degraded';
export interface Model{id:string;name:string;compute:number;cost:number;latency:number;reliability:number;accuracy:number;pos:[number,number,number]}
export interface Request{id:string;task:string;difficulty:number;minute:number;signals?:string[]}
// `cost` is always USD per 1,000 requests, here and in the backend.
export interface Limits{cost:number;latency:number;reliability:number;strict?:boolean}
export type Faults=Record<string,Fault>;
export interface Step{title:string;detail:string;upto?:number}
export interface Attempt{model:string;checked:boolean;passed:boolean}
export interface Decision extends Request{model?:Model;cost:number;latency:number;accuracy:number;verified:boolean;escalated:boolean;steps:Step[];verifyCost:number;verifyMs:number;confidence:number;correct:boolean;fallbackFrom?:string;path:string[];served:boolean;status:string;attempts:Attempt[]}
export const MODELS:Model[]=[
{id:'ember',name:'Ember 3B',compute:1,...SHARED.models.ember,reliability:97,accuracy:72,pos:[-3,1,0]},
{id:'quartz',name:'Quartz 13B',compute:2,...SHARED.models.quartz,reliability:98,accuracy:82,pos:[-1,-2,1.8]},
{id:'vector',name:'Vector 34B',compute:3,...SHARED.models.vector,reliability:99,accuracy:89,pos:[2.4,-1.2,-1.5]},
{id:'atlas',name:'Atlas 180B',compute:5,...SHARED.models.atlas,reliability:99.5,accuracy:96,pos:[2,2,1]}];
const TASKS:[string,number][]=[['Classify support ticket',60],['Summarise incident log',74],['Extract invoice fields',68],['Draft SQL migration',85],['Review contract clause',91],['Plan multi-step agent run',94]];
export const loadRequests=():Request[]=>Array.from({length:96},(_,i)=>{const [task,d]=TASKS[(i*7+Math.floor(i/5))%6];return{id:'REQ-'+(4100+i),task,difficulty:d+(i*13)%5-2,minute:Math.max(0,i*5+Math.round(60*Math.sin(i/7)))}});
export const DEFAULTS:Limits={cost:10,latency:2000,reliability:90};
export function apply(m:Model,f:Fault='ok'){return{...m,latency:f==='slow'?m.latency*3:m.latency,reliability:f==='degraded'?m.reliability-15:m.reliability}}
// Confidence is what the router ESTIMATES before answering. `correct` is a simulated outcome it cannot see.
const logistic=(x:number)=>1/(1+Math.exp(-x));
const hash=(s:string)=>{let h=2166136261;for(const c of s)h=Math.imul(h^c.charCodeAt(0),16777619);h^=h>>>15;h=Math.imul(h,2246822507);return((h^(h>>>13))>>>0)/4294967296};
export const confidence=(m:Model,d:number)=>logistic((m.accuracy-d)/5);
export const outcome=(r:Request,m:Model)=>hash(r.id+r.task)<logistic((m.accuracy-r.difficulty)/7);
const SIGNALS:[RegExp,number,string][]=[[/code|sql|function|debug|regex/i,14,'code'],[/prove|calculate|equation|optimi[sz]e/i,16,'maths or reasoning'],[/plan|design|architect|step[- ]by[- ]step|agent/i,15,'multi-step'],[/legal|contract|medical|financial|security|compliance/i,18,'high stakes'],[/maybe|something|somehow|stuff|whatever/i,8,'ambiguous wording']];
export function estimate(prompt:string){const hit=SIGNALS.filter(s=>s[0].test(prompt)),words=prompt.trim().split(/\s+/).length;
 return{difficulty:Math.min(98,Math.round(58+Math.min(12,words/8)+hit.reduce((a,s)=>a+s[1],0))),signals:[`${words} words`,...hit.map(s=>`${s[2]} (+${s[1]})`)]}}
// Histogram calibration fitted on 4,000 SIMULATED labelled samples. It says nothing about real models.
const bin=(x:number)=>Math.min(9,Math.floor(x*10));
const BINS=Array.from({length:10},()=>({hit:0,n:0}));
for(let i=0;i<4000;i++){const d=50+Math.floor(i/4)%49,m=MODELS[i%4],b=BINS[bin(confidence(m,d))];b.n++;if(outcome({id:'CAL-'+i,task:'cal',difficulty:d,minute:0},m))b.hit++}
export const calibrate=(score:number)=>{const b=BINS[bin(score)];return{p:b.n?b.hit/b.n:score,n:b.n}};
// Simulation only: a noisy error detector (85% recall, 5% false alarms). Real response checks live in verify.ts.
const detector=(r:Request,m:Model)=>hash('v'+r.id+r.task+m.id)<(outcome(r,m)?.05:.85);
const VC=SHARED.verify_cost_fraction,VMS=SHARED.verify_ms;
const fits=(cost:number,ms:number,l:Limits)=>cost<=l.cost+1e-9&&ms<=l.latency;
function pickIndex(ok:Model[],d:number){const i=ok.findIndex(m=>confidence(m,d)>=.6);return i<0?ok.length-1:i}
export function route(r:Request,l:Limits,faults:Faults,verifyOn=true,flags:(m:Model)=>boolean=m=>detector(r,m)):Decision{
 const check=(fs:Faults)=>MODELS.map(x=>{const f=fs[x.id]??'ok',m=apply(x,f);const no=f==='down'?'offline':m.cost>l.cost?'over cost limit':m.latency>l.latency?'over latency limit':m.reliability<l.reliability?'below reliability floor':'';return{m,no}});
 const why=check(faults),ok=why.filter(w=>!w.no).map(w=>w.m),healthy=check({}).filter(w=>!w.no).map(w=>w.m),preferred=healthy[pickIndex(healthy,r.difficulty)];
 const steps:Step[]=[{title:'Request received',detail:r.task},{title:'Uncertainty estimated',detail:`Difficulty ${r.difficulty}/100. ${r.signals?'Signals: '+r.signals.join(', '):'Preset for this simulated task type'}.`},{title:'Constraints applied',detail:why.map(w=>`${w.m.name}: ${w.no||'eligible'}`).join('; ')}];
 const base:Decision={...r,cost:0,latency:0,accuracy:0,verified:false,escalated:false,verifyCost:0,verifyMs:0,confidence:0,correct:false,served:false,status:'',attempts:[],steps,path:['input','uncertainty','router']};
 if(!ok.length){steps.push({title:'Routing failed',detail:'No model meets every limit. Relax a limit or restore a model.'});return{...base,status:'no eligible model'}}
 const strict=!!l.strict,score=(x:Model)=>confidence(x,r.difficulty),wants=(x:Model)=>strict||(verifyOn&&score(x)<.78);
 // Can this call (and its check) still fit inside what is left of both limits?
 const can=(x:Model,cost:number,ms:number,check:boolean)=>fits(cost+x.cost*(check?1+VC:1),ms+x.latency+(check?VMS:0),l);
 let i=pickIndex(ok,r.difficulty);
 if(wants(ok[i])&&!can(ok[i],0,0,true)){let j=ok.findIndex((x,k)=>k>i&&(!wants(x)||can(x,0,0,true)));
  if(j<0&&strict)for(let k=i-1;k>=0&&j<0;k--)if(can(ok[k],0,0,true))j=k;
  if(j>=0)i=j}
 const path=[...base.path],attempts:Attempt[]=[],log=(title:string,detail:string)=>steps.push({title,detail,upto:path.length});
 if(strict&&!can(ok[i],0,0,true)){log('Response withheld','Strict policy: no model can be called and checked within the limits. Nothing was spent.');return{...base,status:'budget exhausted'}}
 let m=ok[i],cost=0,latency=0,verifyCost=0,verifyMs=0,escalated=false,status='';
 const fallbackFrom=preferred&&faults[preferred.id]&&preferred.id!==m.id?preferred.id:undefined;
 const spend=(c:number,ms:number)=>{cost+=c;latency+=ms;if(!fits(cost,latency,l))throw new Error('Router exceeded a limit')};
 for(;;){m=ok[i];const retry=attempts.length>0,required=retry?verifyOn||strict:wants(m),checked=required&&can(m,cost,latency,true);
  spend(m.cost,m.latency);path.push(m.id);
  log(retry?`Escalated to ${m.name}`:`Routed to ${m.name}`,`${!retry&&fallbackFrom?`Fallback: ${preferred.name} is ${faults[preferred.id]}. `:''}Heuristic score ${(score(m)*100).toFixed(0)}% (not a calibrated probability).`);
  if(!checked){attempts.push({model:m.id,checked,passed:false});status=!verifyOn&&!strict?'verification off':required?'unchecked, budget exhausted':'check not needed';log('Verification skipped',`Status: ${status}.`);break}
  spend(m.cost*VC,VMS);verifyCost+=m.cost*VC;verifyMs+=VMS;path.push('verifier');
  const passed=!flags(m);attempts.push({model:m.id,checked,passed});
  log('Verification run',`The simulated detector ${passed?'passed':'failed'} this attempt.`);
  if(passed){status='passed simulated check';break}
  let next=ok.findIndex((x,k)=>k>i&&can(x,cost,latency,true));
  if(next<0&&!strict)next=ok.findIndex((x,k)=>k>i&&can(x,cost,latency,false));
  if(next<0){status='failed check, no budget or model left';break}
  i=next;escalated=true}
 const served=!strict||status==='passed simulated check';path.push('router');
 log(served?'Response returned':'Response withheld',served?`Served by ${m.name}. Status: ${status}.`:`Strict policy: ${status}. Spend already incurred is counted.`);
 return{...base,model:m,cost,latency,accuracy:m.accuracy,verified:served&&status==='passed simulated check',escalated,verifyCost,verifyMs,confidence:score(m),correct:served&&outcome(r,m),fallbackFrom,path,served,status,attempts}}
// One label for every screen. Only a passing check on the FINAL response counts as verified.
export function outcomeLabel(d:Decision){if(!d.served)return'Withheld';if(d.verified)return'Verified (simulated)';
 const last=d.attempts.at(-1);if(last?.checked)return'Served after failed verification';
 return d.attempts.some(a=>a.checked)?'Served without final verification (an earlier attempt failed)':'Served without verification'}
export interface Row{id:string;served:boolean;correct:boolean;cost:number;latency:number}
// Every strategy is scored on the same request list.
export function benchmark(requests:Request[],limits:Limits,faults:Faults){const loose={...limits,strict:false};
 const fixed=(m:Model):Row[]=>requests.map(r=>{const up=faults[m.id]!=='down',x=apply(m,faults[m.id]);return{id:r.id,served:up,correct:up&&outcome(r,m),cost:up?x.cost:0,latency:up?x.latency:0}});
 const strategies:[string,Row[]][]=[['Always largest',fixed(MODELS[3])],['Always smallest',fixed(MODELS[0])],['Adaptive',requests.map(r=>route(r,loose,faults,false))],['Adaptive + verification',requests.map(r=>route(r,limits,faults))]];
 return strategies.map(([name,ds])=>{const s=ds.filter(x=>x.served),all=ds.length||1;
  return{name,ids:ds.map(x=>x.id),served:s.length,correct:+(100*ds.filter(x=>x.correct).length/all).toFixed(1),cost:+(ds.reduce((sum:number,x:Row)=>sum+x.cost,0)/all).toFixed(2),latency:Math.round(s.reduce((sum:number,x:Row)=>sum+x.latency,0)/(s.length||1)),over:ds.filter(x=>x.cost>limits.cost+1e-9||x.latency>limits.latency).length}})}
export function stats(d:Decision[]){const s=d.filter(x=>x.served),n=s.length||1,sum=(k:'cost'|'latency'|'accuracy'|'verifyCost'|'verifyMs'|'confidence')=>s.reduce((a,x)=>a+x[k],0);
 return{confidence:100*sum('confidence')/n,correct:100*s.filter(x=>x.correct).length/n,fallbacks:s.filter(x=>x.fallbackFrom).length,total:d.length,served:s.length,spend:d.reduce((a,x)=>a+x.cost,0)/1000,cost:sum('cost')/n,latency:sum('latency')/n,accuracy:sum('accuracy')/n,vcost:sum('verifyCost')/n,vms:sum('verifyMs')/n,verify:100*s.filter(x=>x.verified).length/n}}
