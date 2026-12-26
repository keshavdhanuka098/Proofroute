import {Component,ReactNode,useEffect,useRef,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {HashRouter,Link,NavLink,Route,Routes,useLocation,Navigate} from 'react-router-dom';
import {AnimatePresence,MotionConfig,motion} from 'framer-motion';
import gsap from 'gsap';
import Playground from './features/Playground';
import {Terminal,Activity,FlaskConical,GitBranch,Network,ShieldAlert,SlidersHorizontal} from 'lucide-react';
import './index.css';
import {Provider,useApp} from './state';
import Scene from './Scene';
import LoadingSplash from './LoadingSplash';
import Intro from './Intro';
import Command from './features/Command';
import {Efficiency,Failures,Simulator} from './features/Labs';
import {Topology,Trace} from './features/Trace';
const Logo=()=><Link to="/" className="flex items-center gap-2 text-white font-bold text-lg"><svg width="30" height="30" viewBox="0 0 30 30" fill="none" stroke="#C6FF4D" strokeWidth="2"><path className="logo" pathLength={1} d="M3 25V5h12l6 6-6 6H9m7 0 10 9"/></svg>ProofRoute</Link>;
const NAV=[['/command','Command',Activity],['/playground','Playground',Terminal],['/topology','Topology',Network],['/trace','X-ray and replay',GitBranch],['/simulator','What-if',SlidersHorizontal],['/failures','Failures',ShieldAlert],['/efficiency','Benchmarks',FlaskConical]] as const;
function Hero(){const {decisions}=useApp(),[i,set]=useState(0);useEffect(()=>{const t=setInterval(()=>set(n=>(n+1)%decisions.length),1600);return()=>clearInterval(t)},[decisions.length]);const d=decisions[i],h=useRef<HTMLHeadingElement>(null);
 useEffect(()=>{if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;const c=gsap.context(()=>{gsap.from('span',{yPercent:40,opacity:0,stagger:.12,duration:.7,delay:.4,ease:'power3.out'})},h);return()=>c.revert()},[]);
 return <main className="relative min-h-[calc(100svh-70px)] flex flex-col justify-end p-5 md:p-10 overflow-hidden"><div className="absolute inset-0 md:left-1/3 bottom-1/3 md:bottom-0"><Scene hero/></div>
 <div className="relative pointer-events-none"><h1 ref={h} className="text-white font-bold leading-[.9] tracking-tighter text-[clamp(3rem,10vw,9rem)]"><span className="block">Every answer</span><span className="block">takes a route.</span><span className="block">Prove it.</span></h1><div className="flex flex-wrap gap-6 items-end justify-between mt-8"><p className="max-w-md">Uncertainty-aware inference orchestration: pick the cheapest capable model, verify when unsure, and show why.</p><Link to="/command" className="btn on pointer-events-auto !px-6 !py-3">Open command centre</Link></div>
 <p className="font-mono text-xs border-t border-line mt-6 pt-3 text-mute">Simulated telemetry: {d.id} to {d.model?.name??'unrouted'}, {d.latency} ms{d.verified?', verified':''}</p></div></main>}
function Shell(){const loc=useLocation();return <><header className="h-auto min-h-[70px] flex flex-wrap items-center justify-between gap-3 px-5 py-3 border-b border-line"><Logo/><nav className="flex overflow-x-auto max-w-full">{NAV.map(([to,n,I])=><NavLink key={to} to={to} className={({isActive})=>`flex items-center gap-2 px-3 py-2 text-sm border-b-2 ${isActive?'border-lime text-white':'border-transparent'}`}><I size={15}/>{n}</NavLink>)}</nav><span className="font-mono text-xs text-mute">Simulated data</span></header>
 <AnimatePresence mode="wait"><motion.div key={loc.pathname} initial={{opacity:0,y:8}} animate={{opacity:1,y:0}} exit={{opacity:0}} transition={{duration:.18}} className={loc.pathname==='/'?'':'p-4 md:p-8 max-w-7xl mx-auto'}>
 <Routes location={loc}><Route path="/" element={<Hero/>}/><Route path="/command" element={<Command/>}/><Route path="/playground" element={<Playground/>}/><Route path="/topology" element={<Topology/>}/><Route path="/trace" element={<Trace/>}/><Route path="/simulator" element={<Simulator/>}/><Route path="/failures" element={<Failures/>}/><Route path="/efficiency" element={<Efficiency/>}/><Route path="*" element={<Navigate to="/"/>}/></Routes></motion.div></AnimatePresence></>}
class Guard extends Component<{children:ReactNode},{failed:boolean}>{state={failed:false};static getDerivedStateFromError(){return{failed:true}}render(){return this.state.failed?<div role="alert" className="p-8"><h2>This view stopped working</h2><button className="btn" onClick={()=>{location.hash='#/';location.reload()}}>Reload ProofRoute</button></div>:this.props.children}}
// Three stages, once per page load: boot, story, application.
function Root(){const [stage,setStage]=useState<'boot'|'story'|'app'>('boot'),[done]=useState(()=>()=>setStage('story'));
 const enter=()=>{location.hash='#/command';scrollTo(0,0);setStage('app')};
 return <Guard><Provider><AnimatePresence mode="wait">
  {stage==='boot'?<motion.div key="boot" exit={{opacity:0,scale:1.04}} transition={{duration:.6}}><LoadingSplash onDone={done}/></motion.div>
  :stage==='story'?<motion.div key="story" initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0,scale:1.08}} transition={{duration:.7}}><Intro onEnter={enter}/></motion.div>
  :<motion.div key="app" initial={{opacity:0}} animate={{opacity:1}} transition={{duration:.6}}><HashRouter><Shell/></HashRouter></motion.div>}
 </AnimatePresence></Provider></Guard>}
createRoot(document.getElementById('root')!).render(<MotionConfig reducedMotion="user"><Root/></MotionConfig>);
