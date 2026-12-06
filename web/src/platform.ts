import {useCallback,useEffect,useState} from 'react';
import {api} from './api';
export type Row=Record<string,any>;
export type LibraryItem={id:number;kind:string;name:string;archived:boolean;current_version:number;current_version_id:number;definition:Row;validation_status:string};
export const date=(value:unknown)=>value?new Intl.DateTimeFormat('ar-MA',{dateStyle:'medium',timeStyle:'short'}).format(new Date(String(value))):'—';
export const number=(value:unknown)=>typeof value==='number'?new Intl.NumberFormat('ar-MA',{maximumFractionDigits:1}).format(value):'—';
export function useRemote<T>(path:string|null){
 const [data,setData]=useState<T|null>(null),[loading,setLoading]=useState(!!path),[error,setError]=useState(''),[updated,setUpdated]=useState<Date|null>(null),[revision,setRevision]=useState(0);
 const refresh=useCallback(()=>setRevision(r=>r+1),[]);
 useEffect(()=>{setData(null);setUpdated(null)},[path]);
 useEffect(()=>{if(!path){setLoading(false);return}const controller=new AbortController();setLoading(true);setError('');api<T>(path,{signal:controller.signal}).then(value=>{if(!controller.signal.aborted){setData(value);setUpdated(new Date())}}).catch(e=>{if(e.name!=='AbortError')setError(e.message)}).finally(()=>{if(!controller.signal.aborted)setLoading(false)});return()=>controller.abort()},[path,revision]);
 return {data,loading,error,updated,refresh};
}
export function safeCSV(rows:unknown[][]){
 const cell=(value:unknown)=>{let text=String(value??'');if(/^[\s]*[=+@-]/.test(text))text="'"+text;return '"'+text.replaceAll('"','""')+'"'};
 const blob=new Blob(['\uFEFF'+rows.map(row=>row.map(cell).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),url=URL.createObjectURL(blob),link=document.createElement('a');link.href=url;link.download='jahiz-report.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
