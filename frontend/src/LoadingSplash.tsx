import {useEffect,useRef,useState,ReactNode} from 'react';
import {DEFAULTS,MODELS,loadRequests,route} from './data';

export const BOOT_MS=8000;
const PATH='M3 25V5h12l6 6-6 6H9m7 0 10 9';
const LINES=[[[3,25],[3,5],[15,5],[21,11],[15,17],[9,17]],[[16,17],[26,26]]];
const MSG=['INITIALIZING CORE','ESTABLISHING MODEL NETWORK','LOADING UNCERTAINTY ENGINE','SYNCHRONIZING ROUTING POLICIES','INITIALIZING VERIFICATION','CALIBRATING INFERENCE PIPELINE','SYSTEM READY'];
const clamp=(n:number)=>Math.max(0,Math.min(1,n));

// Figures come from the app's own simulation, not from any live model.
function demo(){const d=loadRequests().map(r=>route(r,DEFAULTS,{})).filter(x=>x.served),mean=(f:(x:typeof d[number])=>number)=>d.reduce((a,x)=>a+f(x),0)/(d.length||1);
 return{unc:100*(1-mean(x=>x.confidence)),ms:mean(x=>x.latency),save:100*(1-mean(x=>x.cost)/MODELS[MODELS.length-1].cost)}}

// Points evenly along the logo's segments.
const along=(u:number)=>{const s=LINES.flatMap(l=>l.slice(1).map((b,i)=>[l[i],b])),len=s.map(([a,b])=>Math.hypot(b[0]-a[0],b[1]-a[1]));let d=u*len.reduce((a,b)=>a+b);let i=0;while(i<s.length-1&&d>len[i])d-=len[i++];const [a,b]=s[i],k=d/len[i];return[a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k]};

function Widget({title,show,tag='SIMULATED',children}:{title:string;show:boolean;tag?:string;children:ReactNode}){
 return <section className="border-t border-line pt-2 min-w-0 transition-opacity duration-700 motion-reduce:transition-none" style={{opacity:show?1:0}}><div className="flex justify-between gap-2 text-[11px] md:text-xs text-mute"><span>{title}</span><span className="font-mono text-[9px]">{tag}</span></div><div className="mt-1 text-sm md:text-base text-white font-mono">{children}</div></section>}

export default function LoadingSplash({onDone}:{onDone:()=>void}){
 const [t,setT]=useState(0),[ready,setReady]=useState(false),[d]=useState(demo),canvas=useRef<HTMLCanvasElement>(null),logo=useRef<SVGSVGElement>(null),done=useRef(false);
 const still=useRef(matchMedia('(prefers-reduced-motion: reduce)').matches).current;
 // Real readiness: page resources and fonts. No backend or ML model is checked.
 useEffect(()=>{let live=true;const load=new Promise<void>(r=>document.readyState==='complete'?r():addEventListener('load',()=>r(),{once:true}));Promise.allSettled([load,document.fonts.ready]).then(()=>live&&setReady(true));return()=>{live=false}},[]);
 useEffect(()=>{const start=performance.now(),c=canvas.current!,g=c.getContext('2d');let id=0;
  const size=()=>{const r=Math.min(devicePixelRatio||1,2);c.width=innerWidth*r;c.height=innerHeight*r;g?.setTransform(r,0,0,r,0,0)};size();addEventListener('resize',size);
  const n=innerWidth<768?110:220,dots=Array.from({length:n},(_,i)=>({p:along(i/(n-1)),x:Math.random(),y:Math.random()}));
  const frame=()=>{const e=performance.now()-start;setT(Math.min(e,BOOT_MS));
   if(g&&!still&&logo.current){const b=logo.current.getBoundingClientRect(),k=b.width/30;g.clearRect(0,0,innerWidth,innerHeight);
    const m=1-Math.pow(1-clamp((e-300)/2500),3),fade=1-.75*clamp((e-2600)/900);
    g.fillStyle='#C6FF4D';g.globalAlpha=clamp(e/900)*fade;
    for(const q of dots){const x=q.x*innerWidth*(1-m)+(b.left+q.p[0]*k)*m,y=q.y*innerHeight*(1-m)+(b.top+q.p[1]*k)*m;g.fillRect(x,y,2,2)}
    if(e>2800){g.globalAlpha=1;g.fillStyle='#fff';g.shadowColor='#C6FF4D';g.shadowBlur=12;for(let i=0;i<4;i++){const p=along((e/1800+i/4)%1);g.beginPath();g.arc(b.left+p[0]*k,b.top+p[1]*k,3,0,7);g.fill()}g.shadowBlur=0}}
   id=requestAnimationFrame(frame)};
  id=requestAnimationFrame(frame);return()=>{cancelAnimationFrame(id);removeEventListener('resize',size)}},[still]);
 useEffect(()=>{if(t>=BOOT_MS&&ready&&!done.current){done.current=true;onDone()}},[t,ready,onDone]);

 const pct=Math.floor(t/BOOT_MS*100),waiting=!ready&&pct>=90,msg=waiting?'WAITING FOR PAGE RESOURCES':MSG[Math.min(6,Math.floor(pct/15))];
 const ramp=clamp((t-4000)/2000),step=still?0:Math.floor(t/350)%4,verify=t<4000?'Pending':t<6200?'Checking':'Passed',lit=t>=6800;
 const reveal=still?1:clamp((t-2400)/1200);
 return <div role="status" aria-label={`Loading ProofRoute. ${msg}`} className="h-[100dvh] w-screen overflow-hidden bg-ink text-silver flex flex-col px-4 py-3 md:px-10 md:py-6 gap-3">
  <canvas ref={canvas} aria-hidden className="fixed inset-0 w-screen h-[100dvh] pointer-events-none"/>
  <div className="flex-1 min-h-0 grid grid-cols-2 grid-rows-[1fr_auto_auto_auto] gap-x-4 gap-y-2 md:grid-cols-[1fr_1.6fr_1fr] md:grid-rows-3 md:gap-x-10 md:items-center">
   <div className="col-span-2 md:col-span-1 md:col-start-2 md:row-start-1 md:row-span-3 flex flex-col items-center justify-center text-center min-h-0">
    <svg ref={logo} viewBox="0 0 30 30" fill="none" stroke="#C6FF4D" strokeWidth="1" className="w-[min(42vw,20dvh)] md:w-[min(20vw,34dvh)] aspect-square" aria-hidden><path d={PATH} pathLength={1} strokeDasharray="1" strokeDashoffset={still?0:1-clamp((t-1600)/1600)}/></svg>
    <h1 className="text-white font-bold text-3xl md:text-5xl mt-3" style={{clipPath:`inset(0 ${100-reveal*100}% 0 0)`,letterSpacing:`${.5-.32*reveal}em`}}>PROOFROUTE</h1>
    <p className="text-[10px] md:text-xs tracking-[.18em] mt-2 transition-opacity duration-700" style={{opacity:still||t>3400?1:0}}>INTELLIGENCE. ROUTED WITH PROOF.</p>
   </div>
   <div className="md:col-start-1 md:row-start-1"><Widget title="Model routing" tag="DEMO" show={t>2000}><div className="flex flex-wrap gap-x-1 text-xs">{MODELS.map((m,i)=><span key={m.id} className={lit||i===step&&t>4000?'text-lime':'text-mute'}>{m.name}{i<MODELS.length-1?' →':''}</span>)}</div></Widget></div>
   <div className="md:col-start-1 md:row-start-2"><Widget title="Uncertainty index" show={t>4000}>{(d.unc*ramp).toFixed(1)}%</Widget></div>
   <div className="md:col-start-1 md:row-start-3"><Widget title="Inference latency" show={t>4300}>{Math.round(d.ms*ramp)} ms</Widget></div>
   <div className="md:col-start-3 md:row-start-1"><Widget title="Cost optimization" show={t>4600}>{Math.round(d.save*ramp)}% <span className="text-mute text-xs">saved vs {MODELS[MODELS.length-1].name}</span></Widget></div>
   <div className="md:col-start-3 md:row-start-2"><Widget title="Verification engine" tag="DEMO" show={t>4900}><span className={verify==='Passed'?'text-lime':''}>{verify}</span></Widget></div>
   <div className="md:col-start-3 md:row-start-3"><Widget title="Network topology" tag="DEMO" show={t>2200}><svg viewBox="0 0 120 34" className="w-full h-8 md:h-20" aria-hidden><path d="M10 17L45 6L78 27L110 12M10 17L78 27M45 6L110 12" stroke="#2a3235" fill="none"/>{[[10,17],[45,6],[78,27],[110,12]].map(([x,y],i)=><circle key={i} cx={x} cy={y} r="4" fill={lit||t>2500+i*400?'#C6FF4D':'#4a5356'}/>)}</svg></Widget></div>
  </div>
  <ol aria-label="Request pipeline, demo" className="grid grid-cols-4 gap-1 text-[10px] md:text-xs font-mono">{['Incoming','Routing','Evaluation','Delivery'].map((s,i)=><li key={s} className={`border-t-2 pt-1 ${lit||t>2000+i*1300?'border-lime text-white':'border-line text-mute'}`}>{s}</li>)}</ol>
  <div>
   <div className="flex justify-between items-end font-mono"><span className="text-xs md:text-sm text-white">{pct===100&&ready?'READY':msg}</span><span className="text-3xl md:text-5xl text-lime tabular-nums" data-testid="pct">{pct}%</span></div>
   <div role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} className="relative h-3 mt-1 flex gap-[3px]">{Array.from({length:40},(_,i)=><i key={i} className={`flex-1 ${i<pct*.4?'bg-lime':'bg-line'}`}/>)}{!still&&<i className="absolute -top-1 h-5 w-1 bg-white shadow-[0_0_16px_4px_#C6FF4D]" style={{left:`calc(${t/BOOT_MS*100}% - 4px)`}}/>}</div>
   <p className="text-[10px] text-mute mt-2">Intro animation with simulated and demo values. It does not check the backend or load an ML model.</p>
  </div>
 </div>}
