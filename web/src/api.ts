export type User={id:number;name:string;email:string;role:'ADMIN'|'ENCADRANT';active:boolean;clinical_authority:boolean};
export type Pilgrim={id:number;name:string;age:number;city:string;consent:boolean;suspended:boolean;program_id:number|null;completed:number;total:number;alerts:number;priority:string;last_rpe:number|null;last_pain:number|null};
export type Alert={id:number;pilgrim_id:number;pilgrim_name:string;rule:string;priority:string;reason:string;action:string;status:string;created_at:string;ai:{score?:number;safety_override?:boolean;model?:string;reasons?:{feature:string;contribution:number}[]};interventions:{id:number;note:string;outcome:string;created_at:string}[]};
export type Assessment={id:number;phase:string;results:{walk_m:number;goal_m?:number;tug_seconds?:number;chair_reps?:number};created_at:string};
export type Detail=Pilgrim&{sessions:{id:number;scheduled_at:string;status:string}[];reports:{id:number;session_id:number;rpe:number;pain:number;created_at:string}[];assessments:Assessment[];executions:{id:number;version:string;decisions:{rule:string;reason:string}[];created_at:string}[]};
export type Catalog={programs:{id:number;name:string;exercise_ids:number[];demo_only:boolean}[];exercises:{id:number;name:string;name_ar:string;source:string;instructions:string;status:string}[]};
export type Rules={version:string;status:string;source:string;rules:({id:string;name:string}&Record<string,unknown>)[]};
export type Metrics={version:string;training_samples:number;test_samples:number;metrics:{critical_cases:number;model_critical_sensitivity:number;hybrid_critical_sensitivity:number;accuracy:number};limitations:string};
export type Audit={id:number;action:string;pilgrim_id:number|null;actor_id:number|null;details:Record<string,unknown>;created_at:string};
let bearer=sessionStorage.getItem('jahiz.token')||'';
export function setToken(t:string){bearer=t;t?sessionStorage.setItem('jahiz.token',t):sessionStorage.removeItem('jahiz.token')}
export function hasToken(){return !!bearer}
export async function api<T>(path:string,options:RequestInit={}):Promise<T>{
 let response:Response;
 try{response=await fetch('/api'+path,{...options,headers:{'Content-Type':'application/json',...(bearer?{Authorization:`Bearer ${bearer}`} :{}),...options.headers}})}catch{throw new Error('API inaccessible. Vérifiez que le backend est lancé sur le port 8000.')}
 const data=await response.json();
 if(!response.ok){if(response.status===401)setToken('');throw new Error(typeof data.detail==='string'?data.detail:'Données non valides. Vérifiez les champs.')}
 return data as T;
}
export function post<T>(path:string,body?:unknown){return api<T>(path,{method:'POST',body:body===undefined?undefined:JSON.stringify(body)})}
