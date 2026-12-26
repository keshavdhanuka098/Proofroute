import {useEffect,useRef,useState,ReactNode} from 'react';
import {motion,useReducedMotion} from 'framer-motion';
import gsap from 'gsap';
import {ScrollTrigger} from 'gsap/ScrollTrigger';
import {DEFAULTS,MODELS,Fault,Faults,benchmark,confidence,loadRequests,outcomeLabel,route} from './data';
import Scene from './Scene';
gsap.registerPlugin(ScrollTrigger);
const LIME='#C6FF4D',DIM='#2b3337',SILVER='#aab3b7';
const NAMES=['The problem','The idea','Pipeline','Uncertainty','Routing','Trust','Results','Enter'];
const at=(p:number,n:number)=>Math.min(n-1,Math.floor(p*n));

/* One scroll chapter: a pinned-by-CSS screen whose progress (0 to 1) drives its diagram. */
function Chapter({i,title,onActive,children}:{i:number;title:string;onActive:(i:number)=>void;children:(p:number)=>[ReactNode,ReactNode]}){
 const ref=useRef<HTMLElement>(null),still=!!useReducedMotion(),[p,setP]=useState(still?1:0);
 useEffect(()=>{const c=gsap.context(()=>{
   ScrollTrigger.create({trigger:ref.current,start:'top center',end:'bottom center',onToggle:s=>s.isActive&&onActive(i)});
   if(!still)ScrollTrigger.create({trigger:ref.current,start:'top top',end:'bottom bottom',onUpdate:s=>setP(Math.round(s.progress*100)/100)})},ref);return()=>c.revert()},[i,still,onActive]);
 const [text,art]=children(p);
 return <section ref={ref} id={'c'+i} aria-label={NAMES[i]} style={{height:still?'auto':'190vh'}}><div className={`${still?'min-h-screen':'sticky top-0 h-[100dvh] overflow-hidden'} flex flex-col lg:grid lg:grid-cols-[1fr_1.3fr] gap-3 lg:gap-12 lg:items-center px-5 lg:px-16 pt-14 pb-14`}>
  <div><motion.h2 initial={{opacity:0,y:30}} whileInView={{opacity:1,y:0}} transition={{duration:.6}} className="!text-3xl md:!text-5xl !font-bold tracking-tight leading-[1.02]">{title}</motion.h2><div className="text-sm md:text-base max-w-md space-y-2">{text}</div></div>
  <div className="flex-1 min-h-0 min-w-0 flex flex-col justify-center" style={still?undefined:{transform:`translateY(${(0.5-p)*24}px) scale(${.96+p*.04})`}}>{art}</div></div></section>}

const Svg=({label,children}:{label:string;children:ReactNode})=><svg viewBox="0 0 400 300" role="img" aria-label={label} className="w-full h-full max-h-[62dvh] min-h-[220px]" fontSize="12" fill={SILVER}>{children}</svg>;
function Wire({d,on,dur=1.8}:{d:string;on:boolean;dur?:number}){const still=useReducedMotion();return <g><path d={d} fill="none" stroke={on?LIME:DIM} strokeWidth={on?2:1} style={{transition:'stroke .4s'}}/>{on&&!still&&[0,.5].map(k=><circle key={k} r="3.5" fill="#fff"><animateMotion dur={dur+'s'} begin={`-${k*dur}s`} repeatCount="indefinite" path={d}/></circle>)}</g>}
const Node=({x,y,t,sub,on,w=92}:{x:number;y:number;t:string;sub?:string;on?:boolean;w?:number})=><g><rect x={x-w/2} y={y-18} width={w} height="36" rx="3" fill="#080A0B" stroke={on?LIME:DIM}/><text x={x} y={sub?y-2:y+4} textAnchor="middle" fill={on?'#fff':SILVER}>{t}</text>{sub&&<text x={x} y={y+12} textAnchor="middle" fontSize="9">{sub}</text>}</g>;
const Note=({children}:{children:ReactNode})=><p className="text-[11px] text-mute font-mono mt-1">{children}</p>;
const price=(i:number)=>`$${MODELS[i].cost}, ${MODELS[i].latency} ms`;

const STAGES:[string,string][]=[['Request','A prompt arrives with cost and latency limits, and optionally a strict policy.'],['Analysis','The simulator scores task difficulty. The live backend enforces the limits before each call.'],['Model selection','Models that break a limit are excluded. In live mode the cheapest configured tier goes first.'],['Inference','The model answers. Timeouts and retries guard live calls; a failed model means moving to the next.'],['Verification','An independent judge model can check the answer. A trained predictor can decide when to ask it.'],['Final response','Served with an honest label, or withheld.']];

type Run=Record<string,Record<string,number|null>>;
function useResults(){const [real,setReal]=useState<Run|null>(null);
 useEffect(()=>{const url=(import.meta as unknown as {env:Record<string,string|undefined>}).env.VITE_API_URL;if(url)fetch(url+'/benchmarks',{signal:AbortSignal.timeout(8000)}).then(r=>r.json()).then(j=>{const x=j.find((v:{source:string})=>v.source==='real');if(x)setReal(x.summary)}).catch(()=>{})},[]);
 const [sim]=useState(()=>{const reqs=loadRequests(),rows=benchmark(reqs,DEFAULTS,{}),ds=reqs.map(r=>route(r,DEFAULTS,{}));
  const share=100*ds.reduce((a,d)=>a+d.verifyCost,0)/(ds.reduce((a,d)=>a+d.cost,0)||1);
  const pick=(r:typeof rows[number],v:number)=>({cost_per_request:r.cost/1000,p:r.latency,verify_cost_pct:v,correct_pct:r.correct,cost_per_correct:r.correct?r.cost/1000/(r.correct/100):null});
  return{base:pick(rows[0],0),ours:pick(rows[3],share)}});
 const base=real?real.strongest_first:sim.base,ours=real?real.adaptive:sim.ours;
 const M:[string,string,string][]=[['Cost per request ($)','cost_per_request','cost_per_request'],[real?'P95 latency (ms)':'Mean latency (ms)','p95_ms','p'],['Verification share of cost (%)','verify_cost_pct','verify_cost_pct'],['Correct answers (%)','correct_pct','correct_pct'],['Cost per correct answer ($)','cost_per_correct','cost_per_correct']];
 return{real:!!real,rows:M.map(([t,rk,sk])=>{const k=real?rk:sk;return{t,a:(base as Record<string,number|null>)[k],b:(ours as Record<string,number|null>)[k]}})}}

function Lab(){const [cost,setCost]=useState(10),[ms,setMs]=useState(2000),[diff,setDiff]=useState(75),[faults,setF]=useState<Faults>({});
 const d=route({id:'INTRO-1',task:'Your request',difficulty:diff,minute:0},{...DEFAULTS,cost,latency:ms},faults);
 return <><Svg label={`Route: ${d.model?.name??'no eligible model'}`}><Node x={55} y={150} t="Request" on/><Node x={180} y={150} t="Router" on/><Wire d="M101 150H134" on/>
   {MODELS.map((m,i)=>{const y=45+i*70,used=d.attempts.some(a=>a.model===m.id),down=faults[m.id]==='down';return <g key={m.id} role="button" tabIndex={0} aria-pressed={down} aria-label={`Fail ${m.name}`} style={{cursor:'pointer'}} onClick={()=>setF(f=>({...f,[m.id]:(down?'ok':'down') as Fault}))} onKeyDown={e=>e.key==='Enter'&&setF(f=>({...f,[m.id]:(down?'ok':'down') as Fault}))}><Wire d={`M226 150C270 150 260 ${y} 300 ${y}`} on={used}/><Node x={346} y={y} t={m.name} sub={down?'FAILED (tap to restore)':price(i)} on={used&&!down} w={104}/></g>})}</Svg>
  <div className="grid grid-cols-3 gap-3 text-xs">{([['Max cost $',cost,setCost,.4,10,.1],['Max ms',ms,setMs,150,2000,10],['Difficulty',diff,setDiff,50,100,1]] as const).map(([l,v,set,min,max,step])=><label key={l}>{l} <b className="text-lime">{v}</b><input type="range" min={min} max={max} step={step} value={v} onChange={e=>set(+e.target.value)}/></label>)}</div>
  <p className="text-sm mt-1" data-testid="route">{d.model?`${d.model.name}: ${outcomeLabel(d)}${d.fallbackFrom?' (fallback)':''}`:'No model meets these limits'}</p><Note>SIMULATED. Runs the app’s routing function. Tap a model to make it fail.</Note></>}

export default function Intro({onEnter}:{onEnter:()=>void}){
 const [active,setActive]=useState(0),{real,rows}=useResults(),still=!!useReducedMotion();
 const go=(i:number)=>document.getElementById('c'+i)?.scrollIntoView({behavior:still?'auto':'smooth'});
 useEffect(()=>{scrollTo(0,0)},[]);
 const c=(i:number,title:string,f:(p:number)=>[ReactNode,ReactNode])=><Chapter i={i} title={title} onActive={setActive}>{f}</Chapter>;
 return <main>
  <svg aria-hidden className="fixed inset-0 w-full h-full pointer-events-none opacity-30" style={{transform:`translateY(${-active*8}px)`,transition:'transform 1s'}}>{Array.from({length:40},(_,i)=><circle key={i} cx={`${(i*37)%100}%`} cy={`${(i*61)%110}%`} r={1+i%2} fill={LIME}/>)}</svg>
  <button className="btn fixed top-3 right-4 z-20 bg-ink" onClick={onEnter}>Skip introduction</button>
  <nav aria-label="Story sections" className="fixed z-20 bottom-3 left-0 right-0 flex justify-center items-center gap-1">{NAMES.map((n,i)=><button key={n} aria-label={n} aria-current={i===active} onClick={()=>go(i)} className="p-1"><span className={`block h-1.5 transition-all ${i===active?'w-8 bg-lime':'w-3 bg-line'}`}/></button>)}<span className="text-xs font-mono ml-2 w-24">{NAMES[active]}</span></nav>
  {active<7&&<button onClick={()=>go(active+1)} className="fixed z-20 bottom-9 right-4 text-xs text-mute">Scroll <span aria-hidden>↓</span></button>}

  {c(0,'Not Every AI Request Needs the Most Expensive Model.',p=>{const smart=p>.5;return[<><p>Bigger models cost more and answer more slowly. They help on hard tasks, and are wasted on easy ones.</p><p className="text-white">{smart?'Intelligent routing: each request goes to a model that suits it.':'Blind routing: everything goes to the biggest model.'}</p></>,
   <><Svg label="Blind versus intelligent routing">{MODELS.map((m,i)=>{const y=45+i*70,on=smart||i===3;return <g key={m.id}><Wire d={`M100 150C200 150 180 ${y} 260 ${y}`} on={on} dur={.8+i*.6}/><Node x={306} y={y} t={m.name} sub={price(i)} on={on}/><rect x="360" y={y+18-m.cost*5} width="10" height={m.cost*5} fill={on?LIME:DIM}/></g>})}<Node x={55} y={150} t="Requests" on/></Svg><Note>SIMULATED prices per 1,000 requests and latencies. Bars show relative cost.</Note></>]})}

  {c(1,'Intelligence Should Be Routed, Not Blindly Assigned.',p=>{const k=at(p,3),pick=[0,1,2][k];return[<><p>ProofRoute sits between your request and the models, and chooses within limits you set.</p><p className="text-lime">{['Cost limit is tight: the small model wins.','Latency matters: slower models drop out.','Reliability floor rises: a stronger model is needed.'][k]}</p></>,
   <><Svg label="Constraints shaping the route"><Node x={50} y={150} t="Request" on w={80}/><Wire d="M90 150H150" on/><circle cx="190" cy="150" r="40" fill="none" stroke={LIME}/><text x="190" y="154" textAnchor="middle" fill="#fff">ProofRoute</text>{['Cost','Latency','Reliability'].map((t,i)=><g key={t}><Wire d={`M${110+i*80} 40L190 110`} on={i===k}/><Node x={110+i*80} y={30} t={t} on={i===k} w={74}/></g>)}{MODELS.map((m,i)=>{const y=80+i*60;return <g key={m.id}><Wire d={`M230 150C270 150 270 ${y} 308 ${y}`} on={i===pick}/><Node x={350} y={y} t={m.name} on={i===pick} w={84}/></g>})}</Svg><Note>ILLUSTRATIVE choices.</Note></>]})}

  {c(2,'One request, six accountable steps.',p=>{const k=at(p,6);return[<><p className="!text-xl text-white">{STAGES[k][0]}</p><p data-testid="stage">{STAGES[k][1]}</p></>,
   <><Svg label="ProofRoute pipeline and architecture">{STAGES.map(([t],i)=>{const x=i<3?70+i*130:330-(i-3)*130,y=i<3?50:140;return <g key={t}>{i<5&&<Wire d={i===2?'M330 68V122':i<2?`M${x+48} 50H${x+82}`:`M${x-48} 140H${x-82}`} on={i<k} dur={.9}/>}<Node x={x} y={y} t={t} on={i<=k} w={96}/></g>})}<path d="M20 190H380" stroke={DIM}/>{[['React UI',55,k===0||k===5],['FastAPI router',155,k===1||k===2],['Model APIs',255,k===3],['Judge + ML',350,k===4]].map(([t,x,on])=><Node key={String(t)} x={Number(x)} y={240} t={String(t)} on={!!on} w={92}/>)}</Svg><Note>Architecture as implemented. Without a backend, the UI routes in the browser in simulation.</Note></>]})}

  {c(3,'An Answer Is Not Automatically a Reliable Answer.',p=>{const diff=55+Math.round(p*45),m=MODELS[1],s=confidence(m,diff),X=(v:number)=>40+(v-55)*7.6,Y=(v:number)=>250-v*220;
   const curve=Array.from({length:46},(_,i)=>`${i?'L':'M'}${X(55+i)} ${Y(confidence(m,55+i))}`).join('');return[<><p>In the simulator, a heuristic score below 78% triggers a check. A passing check accepts the answer. A failed one escalates to a stronger model, or withholds it under strict policy.</p><p>With a trained model in live mode, predicted uncertainty of 0.2 or more asks for a check, and 0.7 or more withholds an answer that can’t be checked. HTTP errors are retried.</p></>,
   <><Svg label={`Difficulty ${diff}, score ${Math.round(s*100)} percent`}><path d="M40 20V250H390" fill="none" stroke={DIM}/><path d={`M40 ${Y(.78)}H390`} stroke={SILVER} strokeDasharray="4 4"/><text x="388" y={Y(.78)-6} textAnchor="end">78% check line</text><path d={curve} fill="none" stroke={LIME} strokeWidth="2"/><circle cx={X(diff)} cy={Y(s)} r="7" fill="#fff"/><text x="40" y="272">easier</text><text x="390" y="272" textAnchor="end">harder</text><text x="215" y="295" textAnchor="middle" fill="#fff">{m.name}: {Math.round(s*100)}%, {s>=.78?'accept without check':'verify'}</text></Svg><Note>SIMULATED heuristic score, not a calibrated probability.</Note></>]})}

  {c(4,'Change the limits. Watch the route change.',()=>[<p>Set cost, latency and difficulty, or fail a model. The router skips what it can’t use and falls back.</p>,<Lab/>])}

  {c(5,'Before an Answer Is Trusted, It Is Evaluated.',p=>{const k=at(p,3);return[<><p>A second model, never one of the generators, judges the response. You then get accept, escalate or withhold. Retries are for failed network calls.</p><p className="text-white">A judge’s verdict is an opinion, not mathematical proof. It can be wrong, and without a configured judge nothing is verified.</p></>,
   <Svg label="Verification outcomes"><Node x={200} y={30} t="Model response" on w={130}/><Wire d="M200 48V102" on/><Node x={200} y={120} t="Independent judge" on w={140}/>{[['Accept','check passed'],['Escalate','check failed'],['Withhold','strict, no pass']].map(([t,s],i)=><g key={t}><Wire d={`M200 138C200 190 ${70+i*130} 170 ${70+i*130} 222`} on={i===k}/><Node x={70+i*130} y={240} t={t} sub={s} on={i===k} w={104}/></g>)}<Wire d="M135 30C50 30 50 120 130 120" on={false}/><text x="20" y="80" fontSize="10">retry on errors</text></Svg>]})}

  {c(6,'Judge it by the numbers.',p=>[<><p>{real?'Measured on real models: strongest-first against adaptive routing.':'No real benchmark is loaded, so these are demo values from the built-in simulator: always-largest against adaptive routing with verification.'}</p><p>Every value is shown as computed, including where adaptive does worse.</p></>,
   <div className="space-y-3" data-testid="results"><p className="font-mono text-xs text-lime">{real?'MEASURED':'ILLUSTRATIVE DEMO DATA'}</p>{rows.map(r=>{const max=Math.max(r.a??0,r.b??0)||1;return <div key={r.t}><p className="text-xs text-white">{r.t}</p>{[['Baseline',r.a,'bg-mute'],['ProofRoute',r.b,'bg-lime']].map(([n,v,col])=><div key={String(n)} className="flex items-center gap-2 text-[11px]"><span className="w-16">{n}</span><span className="flex-1 h-2"><span className={`block h-2 ${col}`} style={{width:`${(Number(v)||0)/max*100*Math.min(1,p*2.5)}%`}}/></span><span className="w-16 text-right font-mono">{v==null?'n/a':Number((v as number).toPrecision(3))}</span></div>)}</div>})}</div>])}

  <section id="c7" aria-label="Enter" className="relative h-[100dvh] overflow-hidden grid place-items-center text-center px-5"><Finale show={active===7} onActive={setActive}/>
   <motion.div className="relative" initial={{opacity:0,scale:.9}} whileInView={{opacity:1,scale:1}} transition={{duration:.9}}><h2 className="!text-4xl md:!text-7xl !font-bold tracking-tight">THE INFRASTRUCTURE IS READY.</h2><button className="btn on !text-lg !px-10 !py-4 mt-6" onClick={onEnter}>ENTER PROOFROUTE</button><p className="text-xs text-mute mt-4">Opens the Command Centre. Data there is simulated unless you connect a backend.</p></motion.div></section>
 </main>}

function Finale({show,onActive}:{show:boolean;onActive:(i:number)=>void}){const ref=useRef<HTMLDivElement>(null);
 useEffect(()=>{const t=ScrollTrigger.create({trigger:ref.current,start:'top center',onEnter:()=>onActive(7)});return()=>t.kill()},[onActive]);
 return <div ref={ref} aria-hidden className="absolute inset-0 opacity-40">{show&&<Scene hero/>}</div>}
