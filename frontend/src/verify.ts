// Three separate kinds of check. Only an independent judge (server side) may fill in "factual".
export interface Check{kind:'format'|'heuristic'|'factual';name:string;status:'pass'|'fail'|'not_run'}
export function checkResponse(prompt:string,response:string):Check[]{const r=response.trim(),out:Check[]=[];
 const add=(kind:Check['kind'],name:string,ok:boolean)=>out.push({kind,name,status:ok?'pass':'fail'});
 add('format','Response is not empty',!!r);
 const n=prompt.match(/\b(one|two|three|[1-9])[ -]lines?\b/i);if(n){const k=n[1].toLowerCase(),max={one:1,two:2,three:3}[k as 'one']??Number(k);add('format',`At most ${max} lines`,r.split('\n').filter(x=>x.trim()).length<=max)}
 if(/\bjson\b/i.test(prompt)){let ok=true;try{JSON.parse(r)}catch{ok=false}add('format','Valid JSON',ok)}
 add('heuristic','Does not look like a refusal',!/^(i can.?t|i cannot|i.?m unable|sorry)/i.test(r));
 const words=prompt.toLowerCase().match(/[a-z]{5,}/g)??[];if(words.length)add('heuristic','Shares words with the prompt (relevance hint only)',words.some(w=>r.toLowerCase().includes(w)));
 out.push({kind:'factual',name:'Independent factual verification',status:'not_run'});return out}
