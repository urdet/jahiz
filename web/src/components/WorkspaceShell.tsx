import {useRemote} from '../platform';
import type {Row} from '../platform';
import {useEffect,useRef,useState} from 'react';
import type {ReactNode} from 'react';
import {ArrowLeft, Bell, ChevronDown, Footprints, LayoutDashboard, LogOut, Menu, Settings2, Users, X} from 'lucide-react';
import '../workspace.css';
import '../compact-workspace.css';

type Lang='ar'|'fr'|'en';
type Label=[string,string,string];
type Destination={id:string;label:Label;admin?:boolean};
const groups:{id:string;label:Label;icon:typeof Users;items:Destination[]}[]=[
 {id:'dashboard',label:['لوحة المتابعة','Tableau de bord','Dashboard'],icon:LayoutDashboard,items:[{id:'dashboard',label:['نظرة عامة','Vue d’ensemble','Overview']}]},
 {id:'people',label:['الحجاج والإشراف','Pèlerins et suivi','Pilgrims'],icon:Users,items:[{id:'pilgrims',label:['ملفات الحجاج','Dossiers des pèlerins','Pilgrim profiles']},{id:'supervisors',label:['المشرفون','Encadrants','Supervisors'],admin:true},{id:'assessments',label:['التقييمات','Évaluations','Assessments']},{id:'cohorts',label:['مجموعات الإشراف','Groupes de suivi','Supervision groups']}]},
 {id:'preparation',label:['برامج التحضير','Préparation','Preparation'],icon:Footprints,items:[{id:'programs',label:['البرامج الفردية','Programmes individuels','Individual programs']},{id:'sessions',label:['متابعة الحصص','Suivi des séances','Session monitoring']},{id:'templates',label:['قوالب البرامج','Modèles de programmes','Program templates'],admin:true},{id:'categories',label:['الفئات','Catégories','Categories'],admin:true}]},
 {id:'followup',label:['التواصل والتقارير','Suivi et rapports','Follow-up'],icon:Bell,items:[{id:'alerts',label:['التنبيهات','Alertes','Alerts']},{id:'messages',label:['المراسلات','Messages','Messages']},{id:'reports',label:['التقارير والنتائج','Rapports et résultats','Reports and results']}]},
 {id:'library',label:['المحتوى والإعدادات','Contenu et réglages','Content and settings'],icon:Settings2,items:[{id:'exercises',label:['مكتبة التمارين','Bibliothèque d’exercices','Exercise vault'],admin:true},{id:'questionnaires',label:['استبيانات التسجيل','Questionnaires d’inscription','Registration questionnaires'],admin:true},{id:'settings',label:['الإعدادات','Paramètres','Settings']},{id:'rules',label:['قواعد المتابعة','Règles de suivi','Follow-up rules']},{id:'audit',label:['سجل النشاط','Journal d’activité','Activity log']}]}
];

export type WorkspaceShellProps={user:{name:string;email:string;role:string;clinical_authority?:boolean};page:string;onNavigate:(page:string)=>void;onLogout:()=>void;children:ReactNode;lang?:Lang;onLanguageChange?:(lang:Lang)=>void};

export function WorkspaceShell({user,page,onNavigate,onLogout,children,lang='ar',onLanguageChange}:WorkspaceShellProps){
 const [mobileOpen,setMobileOpen]=useState(false);
 const alerts=useRemote<{items:Row[]}>('/platform/alerts');
 const alertCount=alerts.data?alerts.data.items.filter(a=>!['closed','resolved'].includes(a.status)).length:null;
 useEffect(()=>{const refresh=()=>alerts.refresh();const timer=setInterval(refresh,30000);window.addEventListener('jahiz:alerts-updated',refresh);return()=>{clearInterval(timer);window.removeEventListener('jahiz:alerts-updated',refresh)}},[alerts.refresh]);
 const badge=alertCount!==null?<span className="jz-count">{alertCount}</span>:null;
 const trigger=useRef<HTMLButtonElement>(null),navigation=useRef<HTMLDivElement>(null);
 const index=lang==='ar'?0:lang==='fr'?1:2;
 const label=(v:Label)=>v[index];
 const available=groups.map(group=>({...group,items:group.items.filter(item=>!item.admin||user.role==='ADMIN'||(item.id==='exercises'&&user.clinical_authority))})).filter(group=>group.items.length);
 const section=page.split('/')[0];
 const activeGroup=available.find(group=>group.items.some(item=>item.id===section))||available[0];
 const current=activeGroup.items.find(item=>item.id===section);
 function navigate(id:string){setMobileOpen(false);onNavigate(id)}
 useEffect(()=>{
  if(!mobileOpen)return;
  const panel=navigation.current;
  panel?.querySelector<HTMLButtonElement>('button')?.focus();
  function dismiss(event:KeyboardEvent){if(event.key==='Escape'){setMobileOpen(false);trigger.current?.focus()}}
  function outside(event:PointerEvent){if(!panel?.contains(event.target as Node)&&!trigger.current?.contains(event.target as Node))setMobileOpen(false)}
  document.addEventListener('keydown',dismiss);document.addEventListener('pointerdown',outside);
  return()=>{document.removeEventListener('keydown',dismiss);document.removeEventListener('pointerdown',outside)};
 },[mobileOpen]);
 return <div className="jahiz jz-workspace" dir={lang==='ar'?'rtl':'ltr'} lang={lang}>
  <a href="#jz-main" className="jz-skip" onClick={event=>{event.preventDefault();document.getElementById('jz-main')?.focus()}}>{label(['انتقل إلى المحتوى','Aller au contenu','Skip to content'])}</a>
  <header className="jz-header">
   <div className="jz-header-inner">
    <button className="jz-brand" aria-label={label(['جاهز، لوحة المتابعة','Jahiz, tableau de bord','Jahiz dashboard'])} onClick={()=>navigate('dashboard')}><img src="/landing/jahiz-mark.svg" alt="" width="36" height="42"/><span><strong>جاهز<span>JAHIZ</span></strong><small>{label(['رفقة في كل خطوة','À chaque pas','Together, at every step'])}</small></span></button>
    <nav className="jz-primary-nav" aria-label={label(['التنقل الرئيسي','Navigation principale','Primary navigation'])}>{available.map(group=>{const Icon=group.icon;return <button type="button" key={group.id} className={activeGroup.id===group.id?'is-active':''} onClick={()=>navigate(group.items[0].id)} aria-current={activeGroup.id===group.id?'true':undefined}><Icon size={17}/>{label(group.label)}{group.id==='followup'&&badge}</button>})}</nav>
    <div className="jz-account"><span className="jz-user-avatar" aria-hidden="true">{user.name.split(' ').slice(0,2).map(word=>word[0]).join('')}</span><div className="jz-user-name"><strong><bdi>{user.name}</bdi></strong><small>{user.role==='ADMIN'?label(['إدارة المنصة','Administration','Administrator']):label(['مشرف التحضير','Encadrant','Supervisor'])}</small></div><button type="button" className="jz-icon-btn" aria-label={label(['تسجيل الخروج','Se déconnecter','Sign out'])} title={label(['تسجيل الخروج','Se déconnecter','Sign out'])} onClick={onLogout}><LogOut size={18}/></button></div>
    <button type="button" ref={trigger} className="jz-icon-btn jz-menu-trigger" aria-expanded={mobileOpen} aria-controls="jz-mobile-navigation" aria-label={mobileOpen?label(['إغلاق القائمة','Fermer le menu','Close menu']):label(['فتح القائمة','Ouvrir le menu','Open menu'])} onClick={()=>setMobileOpen(open=>!open)}>{mobileOpen?<X size={22}/>:<Menu size={22}/>}</button>
   </div>
   <div className="jz-context-bar"><div className="jz-context-inner"><nav className="jz-secondary-nav" aria-label={label(['التنقل ضمن القسم','Navigation de la rubrique','Section navigation'])}>{activeGroup.items.map(item=><button type="button" key={item.id} aria-current={page===item.id?'page':undefined} className={page===item.id?'is-active':''} onClick={()=>navigate(item.id)}>{label(item.label)}{item.id==='alerts'&&badge}</button>)}</nav><div className="jz-context-end">{onLanguageChange?<label className="jz-language"><span className="jz-visually-hidden">{label(['لغة الواجهة','Langue de l’interface','Interface language'])}</span><select value={lang} onChange={event=>onLanguageChange(event.target.value as Lang)}><option value="ar">العربية</option><option value="fr">Français</option><option value="en">English</option></select><ChevronDown size={13} aria-hidden="true"/></label>:null}<span className="jz-human"><span/>{label(['بإشراف إنساني','Supervision humaine','Human supervision'])}</span></div></div></div>
   {mobileOpen?<div className="jz-mobile-nav" id="jz-mobile-navigation" ref={navigation}><nav aria-label={label(['جميع الصفحات','Toutes les pages','All pages'])}>{available.map(group=><section key={group.id}><h2>{label(group.label)}</h2>{group.items.map(item=><button type="button" className={page===item.id?'is-active':''} aria-current={page===item.id?'page':undefined} key={item.id} onClick={()=>navigate(item.id)}>{label(item.label)}{item.id==='alerts'&&badge}<ArrowLeft size={15}/></button>)}</section>)}</nav></div>:null}
  </header>
  <main id="jz-main" className="jz-main" tabIndex={-1}>{children}</main>
  <footer className="jz-footer"><span><strong>جاهز</strong> · {label(['التحضير للحج، برفقة مختص','Préparer le Hajj, accompagné','Preparing for Hajj, together'])}</span><span>{current?label(current.label):label(activeGroup.label)}</span></footer>
 </div>;
}
