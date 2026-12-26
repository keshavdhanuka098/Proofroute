import {useEffect,useRef,useState} from 'react';
import gsap from 'gsap';
import {Area,AreaChart,ResponsiveContainer,Tooltip,XAxis,YAxis} from 'recharts';
import {Link} from 'react-router-dom';
import {MODELS,outcomeLabel,stats} from '../data';
import {useApp} from '../state';
export function Num({v,d=0,pre='',suf=''}:{v:number;d?:number;pre?:string;suf?:string}){const el=useRef<HTMLSpanElement>(null),o=useRef({v:0});useEffect(()=>{const t=gsap.to(o.current,{v,duration:.5,onUpdate:()=>{if(el.current)el.current.textContent=pre+o.current.v.toFixed(d)+suf}});return()=>{t.kill()}},[v,d,pre,suf]);return <span ref={el}/>}
export default function Command(){const {decisions,faults,events,pick}=useApp(),s=stats(decisions),[f,setF]=useState('all');
 const rows=decisions.filter(x=>f==='all'||(f==='verified'&&x.verified)||(f==='escalated'&&x.escalated)||(f==='failed'&&!x.served)).slice(-8).reverse();
 const series=Array.from({length:18},(_,i)=>({t:`${i*30}m`,served:decisions.filter(x=>x.model&&Math.floor(x.minute/30)===i).length}));
 return <div className="grid gap-4 lg:grid-cols-3">
 <div className="lg:col-span-3 grid grid-cols-2 md:grid-cols-4 border border-line">{([['Inference requests',<Num v={s.total}/>],['Average latency',<Num v={s.latency} suf=" ms"/>],['Estimated spend',<Num v={s.spend} d={3} pre="$"/>],['Verified responses',<Num v={s.verify} d={1} suf="%"/>],['Cost per 1k requests',<Num v={s.cost} d={2} pre="$"/>],['Heuristic score',<Num v={s.confidence} d={1} suf="%"/>],['Simulated accuracy',<Num v={s.correct} d={1} suf="%"/>],['Fallback routes',<Num v={s.fallbacks}/>]] as const).map(([k,v])=><div key={k} className="p-5"><div className="text-sm text-mute">{k}</div><div className="text-4xl text-white tabular-nums">{v}</div></div>)}</div>
 <section className="panel lg:col-span-2"><h2>Inference throughput</h2><div className="h-52"><ResponsiveContainer><AreaChart data={series}><XAxis dataKey="t" stroke="#7C8588"/><YAxis width={24} stroke="#7C8588"/><Tooltip contentStyle={{background:'#080A0B',border:'1px solid #22282B'}}/><Area dataKey="served" stroke="#C6FF4D" fill="#C6FF4D22"/></AreaChart></ResponsiveContainer></div></section>
 <section className="panel"><h2>Model health</h2>{MODELS.map(m=><div key={m.id} className="flex justify-between border-b border-line py-2"><span>{m.name}</span><span className={(faults[m.id]??'ok')==='ok'?'text-lime':'text-orange-400'}>{faults[m.id]??'ok'}</span></div>)}</section>
 <section className="panel lg:col-span-2 overflow-x-auto"><h2>Recent routing decisions</h2><div className="flex gap-2 mb-2 flex-wrap">{['all','verified','escalated','failed'].map(x=><button key={x} className={`btn ${f===x?'on':''}`} onClick={()=>setF(x)}>{x}</button>)}</div>
  <table className="w-full text-sm"><tbody>{rows.map(r=><tr key={r.id}><td><Link className="text-lime underline font-mono" to="/trace" onClick={()=>pick(r.id)}>{r.id}</Link></td><td className="max-w-[16rem] truncate">{r.task}</td><td>{r.served?r.model?.name:'Not served'}<span className={`block text-xs ${r.verified?'text-lime':'text-mute'}`}>{outcomeLabel(r)}</span></td><td>{r.latency} ms</td></tr>)}</tbody></table>{!rows.length&&<p className="text-mute py-3">No {f} requests under the current settings.</p>}</section>
 <section className="panel"><h2>System activity</h2><ol className="border-l border-line pl-3 font-mono text-xs space-y-2 max-h-72 overflow-auto">{events.map((e,i)=><li key={i}>{e}</li>)}</ol></section>
</div>}
