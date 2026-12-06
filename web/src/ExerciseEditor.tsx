import {SearchSelect} from './components/SearchSelect';
import {useEffect,useId,useRef,useState} from 'react';
import type {FormEvent} from 'react';
import {ArrowLeft,Check,CheckCircle2,ChevronLeft,FileImage,ImagePlus,Link2,LoaderCircle,Plus,RotateCcw,Save,ShieldCheck,Smartphone,Trash2,UploadCloud,Video,X} from 'lucide-react';
import {api} from './api';
import {ExerciseMedia} from './ExerciseMedia';
import {mediaUrlKind,safeMediaUrl} from './media';
import {MeasurementEditor,moveItem,newKey,Reorder} from './ProgramEditor';
import type {ExerciseDefinition,MeasurementDefinition} from './ProgramEditor';
import './ExerciseEditor.css';

type Section='general'|'media'|'measurements'|'review';
type Media=NonNullable<ExerciseDefinition['media']>[number];
type UploadResult={url:string;name:string;mime_type:string;size:number;type:'image'|'gif'|'video'};
type UploadState={id:string;file:File;status:'uploading'|'failed';error?:string};
type Props={name:string;definition:ExerciseDefinition;revision?:number;busy:boolean;error?:string;onChange:(name:string,definition:ExerciseDefinition)=>void;onSave:(event:FormEvent<HTMLFormElement>)=>void|Promise<void>;onCancel:()=>void;validate:(definition:ExerciseDefinition)=>string};
const sections:{id:Section;label:string}[]=[{id:'general',label:'المعلومات العامة'},{id:'media',label:'الوسائط'},{id:'measurements',label:'القياسات'},{id:'review',label:'المراجعة'}];
const mediaLabel=(m:Media)=>m.type==='slides'?'شرائح صور':mediaUrlKind(m.url)==='youtube'?'فيديو YouTube':m.type==='video'?'فيديو':m.type==='gif'?'صورة متحركة':'صورة';
const measurementLabel=(m:MeasurementDefinition)=>({timer:'مؤقت',repetitions:'تكرارات',number:'قيمة رقمية',text:'نص',boolean:'نعم / لا'})[m.type];
const formatBytes=(bytes:number)=>`${new Intl.NumberFormat('ar-MA',{maximumFractionDigits:1}).format(bytes/1024/1024)} م.ب`;
function validMedia(m:Media){const urls=m.type==='slides'?Array.from(new Set([m.url,...m.urls||[]].filter(Boolean))):[m.url];return urls.length>0&&urls.every(url=>safeMediaUrl(url)&&mediaUrlKind(url)!=='invalid')}
function numeric(value:string|number|boolean|undefined){return typeof value==='number'&&Number.isFinite(value)}

export function ExerciseEditor({name,definition,revision,busy,error,onChange,onSave,onCancel,validate}:Props){
 const [section,setSection]=useState<Section>('general'),[attempted,setAttempted]=useState(false),[localError,setLocalError]=useState(''),[uploads,setUploads]=useState<UploadState[]>([]),[link,setLink]=useState(''),[linkType,setLinkType]=useState<'video'|'image'|'gif'>('video'),[dragging,setDragging]=useState(false);
 const initial=useRef(JSON.stringify({name,definition})),latest=useRef({name,definition,onChange}),mounted=useRef(true),controllers=useRef(new Map<string,AbortController>()),mediaIds=useRef(new WeakMap<Media,string>()),fileInput=useRef<HTMLInputElement>(null),form=useRef<HTMLFormElement>(null);
 const prefix=useId();latest.current={name,definition,onChange};
 useEffect(()=>{mounted.current=true;return()=>{mounted.current=false;for(const controller of controllers.current.values())controller.abort();controllers.current.clear()}},[]);
 const media=definition.media||[],measurements=definition.measurements||[];
 const pending=uploads.filter(u=>u.status==='uploading').length;
 const dirty=initial.current!==JSON.stringify({name,definition});
 const errors:Partial<Record<Section,string>>={};
 if(name.trim().length<2)errors.general='أدخل اسماً للتمرين من حرفين على الأقل.';
 if(media.some(m=>!validMedia(m)))errors.media='أكمل روابط الوسائط أو احذف البطاقات غير المكتملة.';
 const measurementError=validate({...definition,media:[]});if(measurementError)errors.measurements=measurementError;
 const invalidMeasurement=measurements.find(m=>m.mode==='fixed'&&(['timer','repetitions','number'].includes(m.type)&&(!numeric(m.value)||(m.type==='repetitions'&&!Number.isInteger(m.value))||(m.type!=='number'&&Number(m.value)<0))));
 if(invalidMeasurement)errors.measurements='تحقق من القيمة الثابتة: المدد والتكرارات غير سالبة، والتكرارات عدد صحيح.';
 const idFor=(m:Media)=>{let id=mediaIds.current.get(m);if(!id){id=newKey();mediaIds.current.set(m,id)}return id};
 const update=(patch:Partial<ExerciseDefinition>)=>onChange(name,{...definition,...patch});
 const updateMedia=(index:number,patch:Partial<Media>)=>update({media:media.map((m,i)=>{if(i!==index)return m;const next={...m,...patch};mediaIds.current.set(next,idFor(m));return next})});
 const abortUploads=()=>{for(const controller of controllers.current.values())controller.abort();controllers.current.clear()};
 function cancel(){if(dirty&&!window.confirm('تجاهل التغييرات غير المحفوظة والعودة إلى المكتبة؟'))return;abortUploads();onCancel()}
 useEffect(()=>{if(!dirty&&!pending)return;const unload=(event:BeforeUnloadEvent)=>{event.preventDefault();event.returnValue=''};window.addEventListener('beforeunload',unload);return()=>window.removeEventListener('beforeunload',unload)},[dirty,pending]);

 async function upload(file:File){
  const type=file.type==='image/gif'?'gif':file.type.startsWith('image/')?'image':file.type.startsWith('video/')?'video':null;
  const limit=type==='video'?100: type==='gif'?20:10;
  if(!type||!['image/jpeg','image/png','image/webp','image/gif','video/mp4','video/webm'].includes(file.type)){setLocalError('اختر صورة JPEG أو PNG أو WebP أو GIF، أو فيديو MP4 أو WebM.');return}
  if(file.size>limit*1024*1024){setLocalError(`حجم ${file.name} يتجاوز الحد المسموح (${limit} م.ب).`);return}
  if((latest.current.definition.media||[]).length+controllers.current.size>=30){setLocalError('يمكن إضافة ٣٠ وسيطاً كحد أقصى.');return}
  const id=newKey(),controller=new AbortController();controllers.current.set(id,controller);setLocalError('');setUploads(rows=>[...rows,{id,file,status:'uploading'}]);
  try{
   const body=new FormData();body.append('file',file);
   const result=await api<UploadResult>('/platform/media/upload',{method:'POST',body,signal:controller.signal});
   if(!mounted.current||controller.signal.aborted)return;
   const current=latest.current,next={...current.definition,media:[...current.definition.media||[],{type:result.type,url:result.url,caption:''}]};latest.current={...current,definition:next};current.onChange(current.name,next);
   setUploads(rows=>rows.filter(row=>row.id!==id));
  }catch(cause){if(mounted.current&&!controller.signal.aborted&&!(cause instanceof DOMException&&cause.name==='AbortError'))setUploads(rows=>rows.map(row=>row.id===id?{...row,status:'failed',error:cause instanceof Error?cause.message:'تعذر رفع الملف. أعد المحاولة.'}:row))}
  finally{controllers.current.delete(id)}
 }
 function files(files:FileList|null){if(files)for(const file of Array.from(files))void upload(file)}
 function addLink(){
  const url=link.trim(),kind=mediaUrlKind(url);if(!safeMediaUrl(url)||kind==='invalid'){setLocalError('أدخل رابط HTTPS صالحاً لفيديو YouTube أو ملف وسائط.');return}
  if(media.length>=30){setLocalError('يمكن إضافة ٣٠ وسيطاً كحد أقصى.');return}
  update({media:[...media,{type:kind==='youtube'||kind==='video'?'video':kind==='image'?'image':kind==='gif'?'gif':linkType,url,caption:''}]});setLink('');setLocalError('');
 }
 async function submit(event:FormEvent<HTMLFormElement>){
  event.preventDefault();setAttempted(true);setLocalError('');
  if(pending){setLocalError('انتظر اكتمال رفع الملفات قبل الحفظ.');return}
  const first=sections.find(s=>errors[s.id]);if(first){setSection(first.id);setLocalError(errors[first.id]||'راجع البيانات المطلوبة.');return}
  await onSave(event);
 }
 function selectSection(next:Section){setSection(next);setLocalError('')}
 const reviewIssueCount=Object.keys(errors).length;
 return <form ref={form} className="jz-exercise-editor" dir="rtl" onSubmit={submit} noValidate>
  <header className="jz-exercise-editor-head"><div><button className="jz-text-btn" type="button" disabled={busy} onClick={cancel}><ArrowLeft size={16}/> مكتبة التمارين</button></div><span className={`jz-editor-save-state ${dirty?'is-unsaved':''}`} role="status">{pending?<><LoaderCircle size={15}/> جارٍ رفع {pending} ملفات</>:dirty?'تغييرات غير محفوظة':revision?'نسخة محفوظة':'مسودة جديدة'}</span></header>
  <div className="jz-editor-layout">
   <div className="jz-editor-main">
    <div className="jz-editor-tabs" role="tablist" aria-label="أقسام تحرير التمرين">{sections.map((tab,index)=><button key={tab.id} id={`${prefix}-tab-${tab.id}`} role="tab" type="button" aria-selected={section===tab.id} aria-controls={`${prefix}-panel-${tab.id}`} tabIndex={section===tab.id?0:-1} className={section===tab.id?'is-active':''} onClick={()=>selectSection(tab.id)} onKeyDown={event=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(event.key)){event.preventDefault();const next=event.key==='Home'?0:event.key==='End'?sections.length-1:(index+(event.key==='ArrowLeft'?1:-1)+sections.length)%sections.length;selectSection(sections[next].id);document.getElementById(`${prefix}-tab-${sections[next].id}`)?.focus()}}}>{tab.label}{attempted&&errors[tab.id]&&<span className="jz-editor-tab-error" aria-label="يحتاج مراجعة"/>}{tab.id==='media'&&!!media.length&&<small>{media.length}</small>}{tab.id==='measurements'&&!!measurements.length&&<small>{measurements.length}</small>}</button>)}</div>
    {(localError||error)&&<div className="jz-error" role="alert">{localError||error}</div>}
    <fieldset disabled={busy} className="jz-editor-fields">
    <section className="jz-editor-section" id={`${prefix}-panel-general`} role="tabpanel" aria-labelledby={`${prefix}-tab-general`} hidden={section!=='general'}>
     <div className="jz-editor-section-heading"><div><h3>المعلومات العامة</h3><p>ما الذي سيقرأه الحاج قبل بدء التمرين؟</p></div><span className="jz-status">بانتظار المراجعة المهنية</span></div>
     <div className="jz-editor-card jz-editor-general-card"><label className="jz-field">اسم التمرين بالعربية <span className="jz-required-mark">*</span><input required minLength={2} maxLength={180} autoFocus value={name} aria-invalid={attempted&&!!errors.general} aria-describedby={attempted&&errors.general?`${prefix}-name-error`:undefined} placeholder="مثال: الوقوف من الكرسي" onChange={e=>onChange(e.target.value,definition)}/>{attempted&&errors.general&&<small className="jz-field-error" id={`${prefix}-name-error`}>{errors.general}</small>}</label><div className="jz-form-grid"><label className="jz-field">الفئة<input maxLength={180} placeholder="مثال: توازن، قوة، مرونة" value={definition.category||''} onChange={e=>update({category:e.target.value})}/></label><label className="jz-field">الغرض من التمرين<input maxLength={2000} placeholder="القدرة التي يدعمها هذا التمرين" value={definition.purpose||''} onChange={e=>update({purpose:e.target.value})}/></label></div><label className="jz-field">وصف التمرين<textarea rows={3} maxLength={4000} value={definition.description||''} placeholder="وصف مختصر وواضح للحركة" onChange={e=>update({description:e.target.value})}/></label></div>
     <div className="jz-editor-card jz-editor-instructions-card"><h4>التنفيذ والسلامة</h4><label className="jz-field">تعليمات التنفيذ<textarea rows={3} maxLength={8000} value={definition.instructions||''} placeholder="اكتب خطوات التنفيذ بالترتيب" onChange={e=>update({instructions:e.target.value})}/></label><label className="jz-field">تعليمات السلامة<textarea rows={3} maxLength={4000} value={definition.safety_instructions||''} placeholder="الاحتياطات التي يجب الانتباه إليها" onChange={e=>update({safety_instructions:e.target.value})}/></label><p className="jz-editor-help"><ShieldCheck size={16}/> تبقى الجرعات وحدود السلامة خاضعة للمراجعة المهنية.</p></div>
    </section>
    <section className="jz-editor-section" id={`${prefix}-panel-media`} role="tabpanel" aria-labelledby={`${prefix}-tab-media`} hidden={section!=='media'}>
     <div className="jz-editor-section-heading"><div><h3>وسائط توضح الحركة</h3><p>ارفع من جهازك أو أضف رابط فيديو وصور.</p></div><span><bdi dir="ltr">{media.length} / 30</bdi></span></div>
     <div className={`jz-editor-upload ${dragging?'is-dragging':''}`} onDragOver={event=>{event.preventDefault();setDragging(true)}} onDragLeave={()=>setDragging(false)} onDrop={event=>{event.preventDefault();setDragging(false);if(!busy)files(event.dataTransfer.files)}}><UploadCloud size={30}/><strong>اسحب ملفاتك إلى هنا</strong><p>صور حتى ١٠ م.ب · GIF حتى ٢٠ م.ب · فيديو حتى ١٠٠ م.ب</p><button type="button" className="jz-btn-secondary" disabled={busy||media.length+pending>=30} onClick={()=>fileInput.current?.click()}><ImagePlus size={17}/> اختيار ملفات من الحاسوب</button><input ref={fileInput} type="file" multiple accept="image/jpeg,image/png,image/webp,image/gif,video/mp4,video/webm" aria-label="رفع وسائط التمرين من الحاسوب" className="jz-visually-hidden" onChange={event=>{files(event.target.files);event.target.value=''}}/></div>
     <div className="jz-editor-link"><label className="jz-field">رابط YouTube أو ملف وسائط<input type="url" dir="ltr" value={link} placeholder="https://www.youtube.com/watch?v=…" onChange={e=>setLink(e.target.value)} onKeyDown={event=>{if(event.key==='Enter'){event.preventDefault();addLink()}}}/></label>{mediaUrlKind(link)==='unknown'&&safeMediaUrl(link)&&<label className="jz-field">نوع الملف المرتبط<SearchSelect value={linkType} onChange={e=>setLinkType(e.target.value as typeof linkType)}><option value="video">فيديو</option><option value="image">صورة</option><option value="gif">صورة متحركة</option></SearchSelect></label>}<button className="jz-btn-secondary" type="button" disabled={!link.trim()||media.length+pending>=30} onClick={addLink}><Link2 size={17}/> إضافة الرابط</button></div>
     {uploads.map(upload=><div className={`jz-editor-upload-status ${upload.status==='failed'?'is-failed':''}`} key={upload.id}>{upload.status==='uploading'?<LoaderCircle size={20}/>:<FileImage size={20}/>}<div><strong dir="auto">{upload.file.name}</strong><small>{formatBytes(upload.file.size)} · {upload.status==='uploading'?'جارٍ الرفع…':upload.error}</small></div>{upload.status==='failed'?<button className="jz-btn-secondary" type="button" onClick={()=>{setUploads(rows=>rows.filter(row=>row.id!==upload.id));void uploadFileAgain(upload.file)}}><RotateCcw size={15}/> إعادة المحاولة</button>:null}<button className="jz-icon-btn" type="button" aria-label={upload.status==='uploading'?`إلغاء رفع ${upload.file.name}`:`إزالة خطأ ${upload.file.name}`} onClick={()=>{controllers.current.get(upload.id)?.abort();controllers.current.delete(upload.id);setUploads(rows=>rows.filter(row=>row.id!==upload.id))}}><X size={17}/></button></div>)}
     <div className="jz-media-grid">{media.map((m,index)=><article className={`jz-media-card ${attempted&&!validMedia(m)?'is-invalid':''}`} key={idFor(m)}><div className="jz-media-card-head"><span><b className="jz-media-order" aria-label={`الوسيط ${index+1}`}>{index+1}</b>{m.type==='video'?<Video size={17}/>:<FileImage size={17}/>} {mediaLabel(m)}</span><div className="jz-actions"><Reorder index={index} count={media.length} label={`الوسيط ${index+1}`} onMove={delta=>update({media:moveItem(media,index,delta)})}/><button className="jz-icon-btn" type="button" aria-label={`حذف الوسيط ${index+1}`} onClick={()=>update({media:media.filter((_,i)=>i!==index)})}><Trash2 size={16}/></button></div></div><ExerciseMedia media={m} compact/><div className="jz-media-card-fields" hidden><label className="jz-field">الوصف البديل والتعليق<input maxLength={500} value={m.caption||''} placeholder="وصف ما توضحه هذه الوسائط" onChange={e=>updateMedia(index,{caption:e.target.value})}/></label><details><summary>الرابط وإعدادات الوسيط</summary><label className="jz-field">نوع الوسيط<SearchSelect value={m.type} onChange={e=>updateMedia(index,{type:e.target.value as Media['type']})}><option value="video">فيديو</option><option value="image">صورة</option><option value="gif">صورة متحركة GIF</option><option value="slides">شرائح صور</option></SearchSelect></label><label className="jz-field">{m.type==='slides'?'رابط الصورة الأولى':'رابط الوسيط'}<input dir="ltr" value={m.url} aria-invalid={attempted&&!validMedia(m)} onChange={e=>updateMedia(index,{url:e.target.value})}/></label>{m.type==='slides'&&<label className="jz-field">روابط الشرائح الإضافية، رابط في كل سطر<textarea dir="ltr" rows={3} value={(m.urls||[]).join('\n')} onChange={e=>updateMedia(index,{urls:e.target.value.split('\n').filter(Boolean)})}/></label>}</details>{attempted&&!validMedia(m)&&<small className="jz-field-error">راجع روابط هذا الوسيط.</small>}</div></article>)}</div>
     {!media.length&&!pending&&<div className="jz-editor-media-empty"><FileImage size={28}/><p>ستظهر الوسائط هنا وبالمعاينة فور إضافتها.</p></div>}
    </section>
    <section className="jz-editor-section" id={`${prefix}-panel-measurements`} role="tabpanel" aria-labelledby={`${prefix}-tab-measurements`} hidden={section!=='measurements'}><div className="jz-editor-section-heading"><div><h3>ما الذي يُقاس في التمرين؟</h3><p>عرّف القياسات مرة واحدة لإعادة استخدامها في الحصص والتقييمات.</p></div><span>{measurements.length} قياسات</span></div><MeasurementEditor compact showErrors={attempted} value={measurements} onChange={value=>update({measurements:value})}/></section>
    <section className="jz-editor-section" id={`${prefix}-panel-review`} role="tabpanel" aria-labelledby={`${prefix}-tab-review`} hidden={section!=='review'}><div className="jz-editor-section-heading"><div><h3>راجع التمرين قبل الحفظ</h3><p>تحقق من المحتوى الذي سيظهر للحاج ومن تعريفات القياس.</p></div>{reviewIssueCount?<span className="jz-status">{reviewIssueCount} أقسام تحتاج استكمالاً</span>:<CheckCircle2 size={24}/>}</div><div className="jz-editor-review-list">{sections.filter(s=>s.id!=='review').map(tab=><button className="jz-editor-review-row" type="button" key={tab.id} onClick={()=>selectSection(tab.id)}><span className={errors[tab.id]?'is-incomplete':'is-complete'}>{errors[tab.id]?<Plus size={17}/>:<Check size={17}/>}</span><div><strong>{tab.label}</strong><p>{errors[tab.id]|| (tab.id==='general'?name:tab.id==='media'?`${media.length} وسائط · ${media.length?'رتّبت كما ستظهر في المعاينة':'الوسائط اختيارية'}`:`${measurements.length} قياسات · ${measurements.filter(m=>m.required).length} نتائج مطلوبة`)}</p></div><ChevronLeft size={17}/></button>)}</div><div className="jz-editor-review-note"><ShieldCheck size={22}/><div><strong>المراجعة المهنية تسبق الاعتماد</strong><p>الحفظ ينشئ إصداراً بانتظار المراجعة. لا يغيّر التمارين المسجلة أو وصفات الحجاج السابقة.</p></div></div></section>
    </fieldset>
    <div className="jz-editor-navigation">
     {section!=='general'&&<button type="button" className="jz-btn-secondary" disabled={busy} onClick={()=>selectSection(sections[sections.findIndex(s=>s.id===section)-1].id)}>السابق</button>}
     {section==='review'?<><button type="button" className="jz-btn-secondary" disabled={busy} onClick={cancel}>إلغاء التحرير</button><button className="jz-btn" disabled={busy||pending>0}>{busy?<LoaderCircle size={17}/>:<Save size={17}/>} {busy?'جارٍ الحفظ…':'حفظ إصدار جديد'}</button></>:<button type="button" className="jz-btn" disabled={busy||pending>0} onClick={()=>{selectSection(sections[sections.findIndex(s=>s.id===section)+1].id);form.current?.scrollIntoView({block:'start'})}}>التالي <ArrowLeft size={17}/></button>}
    </div>
   </div>
   <aside className="jz-editor-preview" aria-label="معاينة التمرين على الهاتف"><div className="jz-editor-preview-heading"><Smartphone size={17}/><strong>معاينة الحاج</strong><span>تتحدث أثناء التحرير</span></div><PhonePreview name={name} definition={definition}/><p className="jz-editor-preview-note">معاينة لمحتوى التمرين، ولا تعدّل تطبيق الهاتف.</p></aside>
  </div>
 </form>;
 function uploadFileAgain(file:File){return upload(file)}
}

function PhonePreview({name,definition}:{name:string;definition:ExerciseDefinition}){
 const media=definition.media||[],[selected,setSelected]=useState(0);const item=media[Math.min(selected,Math.max(0,media.length-1))];
 return <div className="jz-editor-phone"><div className="jz-editor-phone-status"><span>9:41</span><span aria-hidden="true">•••</span></div><div className="jz-editor-phone-bar"><ArrowLeft size={17}/><strong>التمرين</strong><span>جاهز</span></div><div className="jz-editor-phone-body">{definition.category&&<span className="jz-editor-phone-category">{definition.category}</span>}<h3>{name||'اسم التمرين'}</h3>{definition.description&&<p>{definition.description}</p>}{item?<ExerciseMedia key={`${item.type}:${item.url}`} media={item} compact/>:<div className="jz-editor-phone-media"><ImagePlus size={36}/><span>أضف صورة أو فيديو لتوضيح الحركة</span></div>}{media.length>1&&<div className="jz-editor-media-dots" role="group" aria-label="وسائط المعاينة">{media.map((m,i)=><button type="button" key={`${m.url}:${i}`} className={i===Math.min(selected,media.length-1)?'is-active':''} aria-label={`معاينة الوسيط ${i+1}`} aria-pressed={i===Math.min(selected,media.length-1)} onClick={()=>setSelected(i)}/>)}</div>}{definition.instructions&&<section><h4>طريقة التنفيذ</h4><p className="jz-editor-instructions">{definition.instructions}</p></section>}{!!definition.measurements?.length&&<section><h4>قياسات التمرين</h4><div className="jz-editor-phone-measurements">{definition.measurements.map((m,i)=><div key={`${m.key}:${i}`}><span>{m.label||`القياس ${i+1}`}<small>{measurementLabel(m)}</small></span><strong>{m.mode==='fixed'&&m.value!==undefined?(typeof m.value==='boolean'?m.value?'نعم':'لا':m.value):'—'}<small>{m.unit}</small></strong></div>)}</div></section>}{definition.safety_instructions&&<section className="jz-editor-phone-safety"><ShieldCheck size={17}/><div><h4>انتبه لسلامتك</h4><p>{definition.safety_instructions}</p></div></section>}<div className="jz-editor-phone-bottom"><ShieldCheck size={14}/> بإشراف مختص</div></div></div>
}
