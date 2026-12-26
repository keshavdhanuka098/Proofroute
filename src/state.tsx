import {createContext,useContext,useMemo,useState,ReactNode} from 'react';
import {DEFAULTS,Fault,Faults,Limits,Request,loadRequests,route} from './data';
function useValue(){const [limits,setLimits]=useState<Limits>(DEFAULTS),[faults,setFaults]=useState<Faults>({}),[events,setEvents]=useState<string[]>(['Simulated session started']),[picked,pick]=useState('REQ-4104');
 const seed=useMemo(loadRequests,[]),[custom,setCustom]=useState<Request[]>([]),requests=useMemo(()=>[...seed,...custom],[seed,custom]);
 const submit=(task:string,difficulty:number,signals:string[])=>{const id='PG-'+(custom.length+1);setCustom(c=>[...c,{id,task,difficulty,signals,minute:510}]);pick(id);setEvents(e=>[`${new Date().toLocaleTimeString()}  ${id} submitted`,...e])};const decisions=useMemo(()=>requests.map(r=>route(r,limits,faults)),[requests,limits,faults]);
 const setFault=(id:string,f:Fault)=>{setFaults(o=>({...o,[id]:f}));setEvents(e=>[`${new Date().toLocaleTimeString()}  ${id} set to ${f}`,...e])};
 return{limits,setLimits,faults,setFault,events,decisions,picked,pick,submit,custom}}
const C=createContext<ReturnType<typeof useValue>|null>(null);
export const Provider=({children}:{children:ReactNode})=><C.Provider value={useValue()}>{children}</C.Provider>;
export const useApp=()=>useContext(C)!;
