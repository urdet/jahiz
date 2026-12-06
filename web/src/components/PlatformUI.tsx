import {useId} from 'react';
import type {ReactNode} from 'react';
import * as Dialog from '@radix-ui/react-dialog';
import {Inbox,X} from 'lucide-react';

export function PageHead({title,action}:{title:ReactNode;description?:ReactNode;action?:ReactNode}){
 return <><h1 className="jz-visually-hidden">{title}</h1>{action?<div className="jz-page-tools jz-actions">{action}</div>:null}</>;
}
export function Surface({title,children,className='',action}:{title?:ReactNode;children:ReactNode;className?:string;action?:ReactNode}){
 return <section className={`jz-surface ${className}`}>{title?<div className="jz-surface-head"><h2>{title}</h2>{action}</div>:null}{children}</section>;
}
export function EmptyState({title='لا توجد بيانات بعد',description,children}:{title?:ReactNode;description?:ReactNode;children?:ReactNode}){
 return <div className="jz-empty"><Inbox size={28} strokeWidth={1.4} aria-hidden="true"/><h3>{title}</h3>{description?<p>{description}</p>:null}{children}</div>;
}
export function Modal({title,onClose,children}:{title:ReactNode;onClose:()=>void;children:ReactNode}){
 const description=useId();
 return <Dialog.Root open onOpenChange={open=>{if(!open)onClose()}}><Dialog.Portal><Dialog.Overlay className="jz-modal-overlay"/><Dialog.Content className="jahiz jz-modal" dir="rtl" aria-describedby={description}><div className="jz-modal-head"><Dialog.Title>{title}</Dialog.Title><Dialog.Close className="jz-icon-btn" aria-label="إغلاق"><X size={21}/></Dialog.Close></div><Dialog.Description id={description} className="jz-visually-hidden">عرض التفاصيل وتسجيل المتابعة.</Dialog.Description><div className="jz-modal-body">{children}</div></Dialog.Content></Dialog.Portal></Dialog.Root>;
}
const statusLabels:Record<string,string>={
 paused:'إيقاف مؤقت',resting:'في استراحة',resume:'استئناف',pause:'إيقاف مؤقت',rest:'استراحة',interrupt:'توقف',available:'متاح',blocked:'تعذر التسليم',
 active:'نشط',inactive:'غير نشط',disabled:'معطل',open:'مفتوح',closed:'مغلق',draft:'مسودة',published:'منشور',archived:'مؤرشف',pending:'قيد الانتظار',waiting:'في قائمة الانتظار',assigned:'معيّن',completed:'مكتمل',planned:'مخطط',missed:'فائت',overdue:'متأخر',stopped:'متوقف',interrupted:'متوقف',resolved:'تم الحل',acknowledged:'تم الاستلام',escalated:'مُصعّد',critical:'عاجل',high:'أولوية عالية',medium:'للمراجعة',low:'متابعة اعتيادية',attention:'تحتاج متابعة',approved:'معتمد',unapproved:'غير معتمد',validated:'معتمد',pending_review:'بانتظار المراجعة',pending_medical_validation:'بانتظار الاعتماد المهني',in_progress:'جارٍ',suspended:'معلّق',bad:'صعوبة بدنية',good:'جيد',great:'جيد جداً',failed:'فشل التسليم',sent:'تم الإرسال',delivered:'تم التسليم',queued:'في قائمة الإرسال',ADMIN:'مدير',ENCADRANT:'مشرف'
};
export function Status({value}:{value:string}){
 const key=String(value||'').toLowerCase();
 const tone=['critical','high','stopped','interrupted','suspended','escalated','failed','bad'].includes(key)?'danger':['pending','waiting','draft','medium','overdue','missed','pending_review','pending_medical_validation','queued'].includes(key)?'warning':['active','completed','resolved','published','validated','delivered','good','great'].includes(key)?'success':'neutral';
 return <span className={`jz-status jz-status-${tone}`}>{statusLabels[value]||statusLabels[key]||value||'غير محدد'}</span>;
}
