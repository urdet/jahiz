export type User={id:number;name:string;email:string;role:'ADMIN'|'ENCADRANT';active:boolean;clinical_authority:boolean};
export type Pilgrim={id:number;name:string;age:number;city:string;consent:boolean;suspended:boolean;program_id:number|null;completed:number;total:number;alerts:number;priority:string;last_rpe:number|null;last_pain:number|null;assessment_phases:string[];inactive_days:number;planned:number;missed:number};
export type Alert={id:number;pilgrim_id:number;pilgrim_name:string;rule:string;priority:string;reason:string;action:string;status:string;created_at:string;ai:{score?:number;safety_override?:boolean;model?:string;reasons?:{feature:string;contribution:number}[]};interventions:{id:number;note:string;outcome:string;created_at:string}[]};
export type Assessment={id:number;phase:string;results:{walk_m:number;goal_m?:number;tug_seconds?:number;chair_reps?:number};created_at:string};
export type Intake={objectives:string;mobility:string;health_declarations:string;source_note:string;recorded_at?:string};
export type Detail=Pilgrim&{intake:Intake|null;checkins:{id:number;state:string;created_at:string}[];reviews:Alert[];sessions:{id:number;scheduled_at:string;status:string}[];reports:{id:number;session_id:number;rpe:number;pain:number;created_at:string}[];assessments:Assessment[];executions:{id:number;version:string;decisions:{rule:string;reason:string}[];created_at:string}[]};
export type Catalog={programs:{id:number;name:string;exercise_ids:number[];demo_only:boolean}[];exercises:{id:number;name:string;name_ar:string;source:string;instructions:string;status:string}[]};
export type Rules={version:string;status:string;source:string;rules:({id:string;name:string}&Record<string,unknown>)[]};
export type Metrics={version:string;training_samples:number;test_samples:number;metrics:{critical_cases:number;model_critical_sensitivity:number;hybrid_critical_sensitivity:number;accuracy:number};limitations:string};
export type Audit={id:number;action:string;pilgrim_id:number|null;actor_id:number|null;details:Record<string,unknown>;created_at:string};
export type PlanSession={exercise_id:number;scheduled_at:string;target_seconds:number|null;instructions:string};
export type Plan={id:number;pilgrim_id:number;author_id:number;name:string;objectives:string;weeks:number;schedule:PlanSession[];status:string;revision:number;created_at:string};
let bearer=sessionStorage.getItem('jahiz.token')||'';
let principalGeneration=0;
const pending=new Set<AbortController>();
export function setToken(t:string){
 principalGeneration++;
 for(const controller of pending)controller.abort();
 pending.clear();
 bearer=t;
 t?sessionStorage.setItem('jahiz.token',t):sessionStorage.removeItem('jahiz.token');
}
export function hasToken(){return !!bearer}
export class ApiError extends Error {status:number; constructor(message:string,status=0){super(message);this.name='ApiError';this.status=status}}
export async function api<T>(path:string,options:RequestInit={}):Promise<T>{
 const generation=principalGeneration, controller=new AbortController();
 const abort=()=>controller.abort();options.signal?.addEventListener('abort',abort,{once:true});
 if(options.signal?.aborted)controller.abort();
 pending.add(controller);
 try{
  let response:Response;
  const headers=new Headers(options.headers);if(!(options.body instanceof FormData))headers.set('Content-Type','application/json');
  if(bearer)headers.set('Authorization',`Bearer ${bearer}`);
  try{response=await fetch('/api'+path,{...options,signal:controller.signal,headers})}
  catch(error){if(controller.signal.aborted)throw new DOMException('Request cancelled','AbortError');throw new ApiError('تعذر الاتصال بالخادم. تحقق من الاتصال ثم أعد المحاولة.')}
  const body=await response.text();let data:unknown=null;
  if(response.status===401&&generation===principalGeneration&&bearer){setToken('');window.dispatchEvent(new Event('jahiz:session-ended'));throw new ApiError('انتهت الجلسة. سجّل الدخول للمتابعة.',401)}
  try{data=body?JSON.parse(body):null}catch{throw new ApiError('استجابة غير متوقعة من الخادم. أعد المحاولة بعد قليل.',response.status)}
  if(generation!==principalGeneration)throw new DOMException('Session changed','AbortError');
  if(!response.ok){
   const detail=(data as {detail?:unknown}|null)?.detail;
   const message=typeof detail==='string'?detail:Array.isArray(detail)?detail.map((v:{msg?:string;loc?:unknown[]})=>`${v.loc?.slice(1).join('.')||''}: ${v.msg||'قيمة غير صالحة'}`).join(' · '):'تعذر إتمام الطلب. تحقق من البيانات وأعد المحاولة.';
   if(response.status===401&&bearer){setToken('');window.dispatchEvent(new Event('jahiz:session-ended'))}
   throw new ApiError(message,response.status);
  }
  return data as T;
 }finally{pending.delete(controller);options.signal?.removeEventListener('abort',abort)}
}
export function post<T>(path:string,body?:unknown){return api<T>(path,{method:'POST',body:body===undefined?undefined:JSON.stringify(body)})}
