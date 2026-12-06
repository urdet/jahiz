import {useState} from 'react';
import {ProgramBuilder} from './Workspace';
import {useRemote} from './platform';
import {RemoteState} from './Pilgrims';
import type {Catalog,Pilgrim,Plan,User} from './api';

export default function LegacyPrograms({user}:{user:User}){
 const plans=useRemote<Plan[]>('/program-plans'),pilgrims=useRemote<Pilgrim[]>('/pilgrims'),catalog=useRemote<Catalog>('/programs');
 const [busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('');
 async function save(fn:()=>Promise<unknown>,message:string){setBusy(true);setError('');try{await fn();setNotice(message);plans.refresh()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <div className="jz-legacy-compact"><RemoteState loading={plans.loading||pilgrims.loading||catalog.loading} error={error||plans.error||pilgrims.error||catalog.error} retry={()=>{plans.refresh();pilgrims.refresh();catalog.refresh()}}/>{notice&&<p className="jz-notice" role="status">{notice}</p>}{plans.data&&pilgrims.data&&catalog.data&&<ProgramBuilder lang="ar" user={user} plans={plans.data} pilgrims={pilgrims.data} catalog={catalog.data} busy={busy} onSave={save}/>}</div>;
}
