import {SearchSelect} from './components/SearchSelect';
import {lazy,Suspense,useEffect,useRef,useState} from 'react';
import {Plus,ArrowLeft,Check,Copy} from 'lucide-react';
import {api,ApiError,post} from './api';
import type {User} from './api';
import {PageHead,Surface,Modal,EmptyState,Status} from './components/PlatformUI';
import {ProgramEditor,emptyProgram,validateProgram,loadExerciseLibrary} from './ProgramEditor';
import type {LibraryItem,ExerciseDefinition,ProgramDefinition} from './ProgramEditor';
import {RemoteState} from './Pilgrims';
import {useRemote,date} from './platform';
import type {Row} from './platform';
const LegacyPrograms=lazy(()=>import('./LegacyPrograms'));

export function Programs({user,route,onNavigate,onOpenPilgrim}:{user:User;route:string;onNavigate:(page:string)=>void;onOpenPilgrim:(id:number)=>void}){
 const [legacy,setLegacy]=useState(false);
 const remote=useRemote<{items:Row[]}>('/platform/programs'),pilgrims=useRemote<{items:Row[]}>('/platform/pilgrims');
 const templates=useRemote<{items:LibraryItem<ProgramDefinition>[]}>('/platform/library/templates');
 const exercises=useRemote<{items:LibraryItem<ExerciseDefinition>[]}>('/platform/library/exercises');
 const [historical,setHistorical]=useState<LibraryItem<ExerciseDefinition>[]>([]);
 const [definition,setDefinition]=useState<ProgramDefinition>(emptyProgram),[name,setName]=useState(''),[startDate,setStartDate]=useState(''),[pid,setPid]=useState(''),[template,setTemplate]=useState(''),[editing,setEditing]=useState<Row|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState(''),[complete,setComplete]=useState<Row|null>(null);
 const isNew=route.startsWith('programs/new');
 const editId=route.startsWith('programs/edit')?Number(route.split('/')[2]):null;
 const isEditor=isNew||editId!==null;
 const detail=useRemote<Row>(editId?'/platform/programs/'+editId:null);
 const currentRoute=useRef(route);
 currentRoute.current=route;
 const saving=useRef(false);
 const errorBanner=useRef<HTMLParagraphElement>(null);
 useEffect(()=>{if(error)errorBanner.current?.focus()},[error]);
 const loaded=useRef('');
 const copied=useRef<{name:string;definition:ProgramDefinition}|null>(null);
 const followSave=useRef<number|null>(null);
 const [conflict,setConflict]=useState<Row|null>(null);
 const [busyLabel,setBusyLabel]=useState('');
 function applyProgram(item:Row){
  setEditing(item);
  setName(item.name);
  setStartDate(item.start_date);
  setPid(String(item.pilgrim_id));
  setDefinition(structuredClone(item.definition));
  setTemplate('');
 }
 const dossier=useRemote<Row>(isEditor&&pid?`/platform/pilgrims/${pid}`:null);
 const recommended=templates.data?.items.find(t=>!t.archived&&t.id===dossier.data?.category_decisions?.[0]?.default_template_id);
 function loadTemplate(t:LibraryItem<ProgramDefinition>){setTemplate(String(t.current_version_id));setDefinition(structuredClone(t.definition));setName(t.name)}
 useEffect(()=>{
  if(editId!==null&&followSave.current===editId){
   followSave.current=null;
   loaded.current=route;
   return;
  }
  loaded.current='';
  setConflict(null);
  setNotice('');
  setError('');
  setEditing(null);
  if(isNew){
   const copy=copied.current;
   copied.current=null;
   setDefinition(copy?.definition??emptyProgram());
   setName(copy?.name??'');
   setStartDate('');
   setPid(route.split('/')[2]||'');
   setTemplate('');
  }
 },[route,isNew,editId]);
 useEffect(()=>{
  if(editId&&detail.data?.id===editId&&loaded.current!==route){
   applyProgram(detail.data);
   loaded.current=route;
  }
 },[detail.data,editId,route]);
 useEffect(()=>{if(!exercises.data)return;let live=true;loadExerciseLibrary().then(items=>{if(live)setHistorical(items)}).catch(e=>{if(live)setError((e as Error).message)});return()=>{live=false}},[exercises.data]);
 const library=historical.length?historical:exercises.data?.items||[];
 async function save(activate=false){
  if(saving.current||conflict||editing&&editing.status!=='draft')return;
  const issue=validateProgram(definition);
  if(issue){setError(issue);return}
  if(!pid||name.trim().length<2||!startDate){
   setError('اختر الحاج وأدخل اسمًا من حرفين على الأقل وتاريخ البداية.');
   return;
  }
  saving.current=true;
  setBusy(true);
  setBusyLabel('جارٍ حفظ المسودة…');
  setError('');
  setNotice('');
  const origin=route;
  let saved:Row|null=null;
  const id=editing?.id;
  try{
   const body={name:name.trim(),start_date:startDate,definition};
   saved=id?await api<Row>('/platform/programs/'+id,{method:'PATCH',
    body:JSON.stringify({...body,revision:editing!.revision})}):
    await post<Row>('/platform/pilgrims/'+pid+'/programs',
     {...body,...(template?{template_version_id:Number(template)}:{})});
   if(currentRoute.current!==origin)return;
   applyProgram(saved);
   if(activate){
    setBusyLabel('جارٍ تفعيل البرنامج…');
    const active=await post<Row>('/platform/programs/'+saved.id+'/activate?revision='+saved.revision);
    if(currentRoute.current!==origin)return;
    applyProgram(active);
   }
   setNotice(activate?'فُعّل البرنامج وأُضيف إشعار في تطبيق الحاج.':'حُفظت المسودة.');
  }catch(e){
   if(currentRoute.current!==origin)return;
   const detail=e instanceof Error?e.message:'تعذّر إتمام العملية. أعد المحاولة.';
   if(!saved&&id&&e instanceof ApiError&&e.status===409){
    try{
     const latest=await api<Row>('/platform/programs/'+id);
     if(currentRoute.current!==origin)return;
     if(latest.status==='draft'){
      setConflict(latest);
      setError('حُدّثت المسودة منذ فتحها. تعديلاتك ما زالت ظاهرة. يمكنك تحميل النسخة المحفوظة بعد مراجعتها.');
     }else{
      applyProgram(latest);
      setError('تغيّرت حالة البرنامج. عُرضت النسخة المحفوظة للقراءة.');
     }
    }catch{
     if(currentRoute.current===origin)setError('تعذّر التحقق من النسخة الحالية. افحص الاتصال ثم أعد المحاولة.');
    }
   }else{
    if(saved){
     try{
      const latest=await api<Row>('/platform/programs/'+saved.id);
      if(currentRoute.current!==origin)return;
      if(latest.status!=='draft'){
       applyProgram(latest);
       setNotice('حالة البرنامج الحالية معروضة أدناه.');
       return;
      }
      if(latest.revision!==saved.revision){
       setConflict(latest);
       setError('حُفظت المسودة، ثم عُدّلت من جلسة أخرى. حمّل النسخة المحفوظة قبل التفعيل.');
       return;
      }
     }catch{
      if(currentRoute.current!==origin)return;
     }
    }
    setError(saved?'حُفظت المسودة. تعذّر تأكيد التفعيل. '+detail:detail);
   }
  }finally{
   saving.current=false;
   if(currentRoute.current===origin){
    setBusy(false);
    setBusyLabel('');
    if(saved){
     remote.refresh();
     if(isNew){
      followSave.current=saved.id;
      onNavigate('programs/edit/'+saved.id);
     }
    }
   }else{
    setBusy(false);
    setBusyLabel('');
   }
  }
 }
 const readOnly=!!editing&&editing.status!=='draft';
 return <><PageHead title={isEditor?(editing?'البرنامج الفردي':'برنامج تحضير جديد'):'برامج التحضير'} description="أربعة عشر يومًا، بتفاصيل تناسب كل حاج." action={!isEditor?(legacy?undefined:<button className="jz-btn" onClick={()=>onNavigate('programs/new')}><Plus size={18}/>برنامج فردي</button>):<button className="jz-btn jz-btn-secondary" disabled={busy} onClick={()=>onNavigate('programs')}><ArrowLeft size={17}/>جميع البرامج</button>}/><RemoteState loading={(isEditor?detail.loading:remote.loading)||exercises.loading} error={(isEditor?detail.error:remote.error)||exercises.error} retry={()=>{if(isEditor)detail.refresh();else remote.refresh();exercises.refresh()}}/>{error&&<p className="jz-error" role="alert" ref={errorBanner} tabIndex={-1}>{error}</p>}{notice&&<p className="jz-notice" role="status">{notice}</p>}{conflict&&<button type="button" className="jz-btn jz-btn-secondary" onClick={()=>{if(!window.confirm('تحميل النسخة المحفوظة والتخلي عن التعديلات الحالية؟'))return;applyProgram(conflict);setConflict(null);setError('');}}>تحميل النسخة المحفوظة</button>}
 {!isEditor&&<div className="jz-tabs"><button aria-pressed={!legacy} onClick={()=>setLegacy(false)}>برامج الأربعة عشر يومًا</button><button aria-pressed={legacy} onClick={()=>setLegacy(true)}>الخطط السابقة</button></div>}{legacy&&!isEditor?<Suspense fallback={<p role="status">جارٍ تحميل الخطط السابقة…</p>}><LegacyPrograms user={user}/></Suspense>:isEditor?(editId!==null&&editing?.id!==editId?null:<><Surface title="معلومات البرنامج" action={editing?<Status value={editing.status}/>:undefined}><fieldset disabled={busy||readOnly}><div className="jz-form-grid"><label className="jz-field">الحاج<SearchSelect required value={pid} disabled={!!editing} onChange={e=>setPid(e.target.value)}><option value="">اختر الحاج</option>{pilgrims.data?.items.map(p=><option key={p.id} value={p.id}>{p.name}{p.suspended?' · نشاط معلّق':''}</option>)}</SearchSelect></label><label className="jz-field">اسم البرنامج<input required maxLength={180} value={name} onChange={e=>setName(e.target.value)}/></label><label className="jz-field">تاريخ البداية<input required type="date" value={startDate} onChange={e=>setStartDate(e.target.value)}/></label>{!editing&&<label className="jz-field">البدء من قالب (اختياري)<SearchSelect value={template} onChange={e=>{const v=e.target.value;setTemplate(v);const t=templates.data?.items.find(t=>String(t.current_version_id)===v);if(t){setDefinition(structuredClone(t.definition));setName(t.name)}}}><option value="">إنشاء برنامج مخصص</option>{templates.data?.items.filter(t=>!t.archived).map(t=><option key={t.id} value={t.current_version_id}>{t.name} · الإصدار {t.current_version}</option>)}</SearchSelect></label>}</div>{!editing&&recommended&&<button type="button" className="jz-btn-secondary" onClick={()=>loadTemplate(recommended)}>استخدام قالب التصنيف: {recommended.name}</button>}</fieldset>{editing&&<p className="jz-muted">الإصدار {editing.revision} · {date(editing.created_at)}. كل تعديل هنا مستقل عن القالب.</p>}{readOnly&&<p className="jz-notice">البرنامج المفعّل محفوظ كتاريخ. أنشئ نسخة جديدة لتغيير وصفة التحضير.</p>}</Surface><Surface><ProgramEditor value={definition} onChange={setDefinition} exercises={library} readOnly={readOnly} disabled={busy}/></Surface><div className="jz-actions" aria-label="إجراءات البرنامج" aria-busy={busy}>{busyLabel&&<span role="status">{busyLabel}</span>}{!readOnly&&<><button className="jz-btn jz-btn-secondary" disabled={busy||!!conflict} onClick={()=>void save()}>حفظ المسودة</button><button className="jz-btn" disabled={busy||!!conflict||!user.clinical_authority} title={!user.clinical_authority?'يتطلب تفويضًا مهنيًا صريحًا':undefined} onClick={()=>void save(true)}><Check size={18}/>حفظ وتفعيل البرنامج</button></>}{readOnly&&<button className="jz-btn jz-btn-secondary" onClick={()=>{copied.current={definition:structuredClone(definition),name:name+' — نسخة'};onNavigate('programs/new/'+pid)}}><Copy size={17}/>إنشاء نسخة مستقلة</button>}</div></>):<Surface title="البرامج الفردية">{remote.data?.items.length?<div className="jz-table-wrap"><table className="jz-table"><thead><tr><th>البرنامج</th><th>الحاج</th><th>البداية</th><th>الحالة</th><th>الإجراءات</th></tr></thead><tbody>{remote.data.items.map(p=><tr key={p.id}><td><strong>{p.name}</strong><small className="jz-muted"> · إصدار {p.revision}</small></td><td><button className="jz-text-btn" onClick={()=>onOpenPilgrim(p.pilgrim_id)}>{p.pilgrim_name||pilgrims.data?.items.find(i=>i.id===p.pilgrim_id)?.name||`#${p.pilgrim_id}`}</button></td><td>{p.start_date}</td><td><Status value={p.status}/></td><td><div className="jz-actions"><button className="jz-text-btn" onClick={()=>onNavigate(`programs/edit/${p.id}`)}>{p.status==='draft'?'تعديل المسودة':'عرض البرنامج'}</button>{p.status==='active'&&<button className="jz-text-btn" onClick={()=>setComplete(p)}>إغلاق البرنامج</button>}</div></td></tr>)}</tbody></table></div>:!remote.loading&&<EmptyState title="لم تُنشأ برامج فردية بعد" description="ابدأ من قالب معتمد أو أنشئ برنامجًا يلائم نتائج الحاج."><button className="jz-btn" onClick={()=>onNavigate('programs/new')}>إنشاء برنامج</button></EmptyState>}</Surface>}
 {complete&&<Modal title="إتمام البرنامج" onClose={()=>setComplete(null)}><form onSubmit={async e=>{e.preventDefault();const f=new FormData(e.currentTarget);setBusy(true);try{await post(`/platform/programs/${complete.id}/complete`,{observations:f.get('observations')});setComplete(null);remote.refresh();setNotice('سُجّل إتمام البرنامج. تُراجع النتائج النهائية بشكل مستقل.')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}}><p>{complete.name} — لا تُستنتج أهلية صحية من إتمام البرنامج.</p><label className="jz-field">ملاحظات الختام<textarea name="observations" required minLength={5} maxLength={2000}/></label><button className="jz-btn" disabled={busy}>تسجيل الإتمام</button></form></Modal>}</>;
}
