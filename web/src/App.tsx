import {Component,lazy,Suspense,useEffect,useState} from 'react';
import type {ErrorInfo,ReactNode} from 'react';
import {ArrowLeft,ShieldCheck} from 'lucide-react';
import {api,hasToken,post,setToken} from './api';
import type {User,Pilgrim,Catalog} from './api';
import {WorkspaceShell} from './components/WorkspaceShell';
import {PageHead,Surface,EmptyState} from './components/PlatformUI';
import {LanguageContext} from './i18n';
import {useRemote} from './platform';
import {RemoteState} from './components/RemoteState';
import './experience.css';

const Landing=lazy(()=>import('./Landing').then(m=>({default:m.Landing})));
const Dashboard=lazy(()=>import('./Dashboard').then(m=>({default:m.Dashboard})));
const AdminPage=lazy(()=>import('./Admin').then(m=>({default:m.AdminPage})));
const Directory=lazy(()=>import('./Pilgrims').then(m=>({default:m.Pilgrims})));
const Profile=lazy(()=>import('./Pilgrims').then(m=>({default:m.PilgrimProfile})));
const Programs=lazy(()=>import('./Programs').then(m=>({default:m.Programs})));
const SessionMonitoring=lazy(()=>import('./Monitoring').then(m=>({default:m.SessionMonitoring})));
const AlertCenter=lazy(()=>import('./Monitoring').then(m=>({default:m.AlertCenter})));
const Messages=lazy(()=>import('./Monitoring').then(m=>({default:m.Messages})));
const Assessments=lazy(()=>import('./Monitoring').then(m=>({default:m.Assessments})));
const Reports=lazy(()=>import('./Monitoring').then(m=>({default:m.Reports})));
const Governance=lazy(()=>import('./Monitoring').then(m=>({default:m.Governance})));
const Cohorts=lazy(()=>import('./Cohorts').then(m=>({default:m.Cohorts})));
type Lang='ar'|'fr'|'en';
function readRoute(){return window.location.hash.replace(/^#\/?/,'')||''}
const adminOnly=new Set(['supervisors','exercises','questionnaires','categories','templates','waiting']);
const known=new Set(['dashboard','pilgrims','supervisors','exercises','questionnaires','assessments','categories','templates','programs','sessions','alerts','messages','reports','settings','cohorts','rules','audit','waiting','notifications']);
const publicAnchors=new Set(['','about','features','journey','faq','download','jr-main']);

class RenderBoundary extends Component<{children:ReactNode},{error:boolean}>{
 state={error:false};
 static getDerivedStateFromError(){return {error:true}}
 componentDidCatch(error:Error,info:ErrorInfo){console.error('Jahiz page rendering failed',error,info.componentStack)}
 render(){return this.state.error?<div className="jz-error" role="alert"><h2>تعذر عرض هذه الصفحة</h2><p>أعد تحميلها للمحاولة مجددًا. لا تعني هذه الرسالة عدم وجود بيانات.</p><button className="jz-btn" onClick={()=>window.location.reload()}>إعادة تحميل الصفحة</button></div>:this.props.children}
}
export default function App(){
 const [route,setRoute]=useState(readRoute),[user,setUser]=useState<User|null>(null),[restoring,setRestoring]=useState(hasToken()),[sessionNotice,setSessionNotice]=useState('');
 const [lang,setLang]=useState<Lang>(()=>{const value=localStorage.getItem('jahiz.language');return value==='en'||value==='fr'?value:'ar'});
 useEffect(()=>{const change=()=>setRoute(readRoute());window.addEventListener('hashchange',change);return()=>window.removeEventListener('hashchange',change)},[]);
 useEffect(()=>{document.documentElement.dir=lang==='ar'?'rtl':'ltr';document.documentElement.lang=lang;localStorage.setItem('jahiz.language',lang)},[lang]);
 useEffect(()=>{let mounted=true;if(hasToken())api<User>('/auth/me').then(value=>{if(mounted)setUser(value)}).catch(()=>{if(mounted)setUser(null)}).finally(()=>{if(mounted)setRestoring(false)});return()=>{mounted=false}},[]);
 useEffect(()=>{const end=()=>{setUser(null);setSessionNotice('انتهت الجلسة. سجّل الدخول للمتابعة.');window.location.hash='login'};window.addEventListener('jahiz:session-ended',end);return()=>window.removeEventListener('jahiz:session-ended',end)},[]);
 function navigate(page:string){window.location.hash=page;setRoute(page);window.scrollTo({top:0,behavior:'instant'})}
 function logout(){setToken('');setUser(null);setSessionNotice('');navigate('login')}
 if(restoring)return <div className="jahiz"><div className="jz-login" role="status">جارٍ استعادة جلستك…</div></div>;
 if(!user&&publicAnchors.has(route))return <Suspense fallback={<div role="status">جارٍ التحميل…</div>}><Landing onEnter={()=>navigate('login')}/></Suspense>;
 if(!user)return <Login notice={sessionNotice} onLogin={value=>{setUser(value);setSessionNotice('');navigate('dashboard')}} onBack={()=>navigate('')}/>;
 const root=route.split('/')[0],page=known.has(root)?root:'dashboard';
 const openPilgrim=(id:number)=>navigate(`pilgrims/${id}`);
return <LanguageContext.Provider value={lang}><WorkspaceShell user={user} page={page} onNavigate={navigate} onLogout={logout} lang={lang} onLanguageChange={setLang}><RenderBoundary key={`${user.id}:${page}`}><Suspense fallback={<div className="jz-skeleton" role="status">جارٍ تحميل مساحة العمل…</div>}>
 {adminOnly.has(page)&&user.role!=='ADMIN'&&!(page==='exercises'&&user.clinical_authority)?<EmptyState title="هذه الصفحة خاصة بالإدارة"><button className="jz-btn" onClick={()=>navigate('dashboard')}>العودة للمتابعة</button></EmptyState>:
 page==='dashboard'?<Dashboard user={user} onNavigate={navigate} onOpenPilgrim={openPilgrim}/>:
 page==='pilgrims'?(route.split('/')[1]&&Number.isInteger(Number(route.split('/')[1]))?<Profile key={`${user.id}:${route}`} id={Number(route.split('/')[1])} user={user} onNavigate={navigate}/>:<Directory key={user.id} user={user} onOpen={openPilgrim}/>):
 page==='programs'?<Programs key={user.id} user={user} route={route} onNavigate={navigate} onOpenPilgrim={openPilgrim}/>:
 page==='cohorts'?<CohortsPage user={user} lang={lang} onOpen={openPilgrim}/>:
 page==='settings'&&user.role!=='ADMIN'?<PersonalSettings user={user} lang={lang} setLang={setLang}/>:
 ['supervisors','exercises','questionnaires','categories','templates','settings','waiting'].includes(page)||page==='assessments'&&user.role==='ADMIN'?<AdminPage page={page} user={user} onNavigate={navigate} onOpenPilgrim={openPilgrim}/>:
 <MonitoringPage page={page} route={route} user={user} onOpenPilgrim={openPilgrim}/>}
 </Suspense></RenderBoundary></WorkspaceShell></LanguageContext.Provider>;
}
function Login({onLogin,onBack,notice}:{onLogin:(user:User)=>void;onBack:()=>void;notice:string}){
 const [busy,setBusy]=useState(false),[error,setError]=useState('');
 return <div className="jahiz" dir="rtl"><main className="jz-login"><section className="jz-login-story"><img src="/landing/jahiz-mark.svg" alt="" width="50"/><strong>جاهز</strong><h1>خطوة اليوم،<br/>استعداد لرحلة العمر.</h1><p>مساحة مهنية لمرافقة الحجاج في التحضير البدني، من التقييم الأول إلى متابعة النتائج.</p><span><ShieldCheck size={20}/>إشراف إنساني · تحضير مسؤول</span></section><section className="jz-login-form"><button className="jz-text-btn" onClick={onBack}><ArrowLeft size={17}/>الصفحة الرئيسية</button><h2>مرحبًا بك في جاهز</h2><p className="jz-muted">سجّل الدخول إلى مساحة الإدارة والإشراف.</p>{notice&&<p className="jz-notice" role="status">{notice}</p>}<form onSubmit={async e=>{e.preventDefault();const f=new FormData(e.currentTarget);setBusy(true);setError('');try{const result=await post<{access_token:string;user?:User}>('/auth/login',{email:f.get('email'),password:f.get('password')});setToken(result.access_token);onLogin(result.user||await api<User>('/auth/me'))}catch(e){setError((e as Error).message)}finally{setBusy(false)}}}><label className="jz-field">البريد الإلكتروني<input name="email" type="email" autoComplete="username" dir="ltr" required maxLength={180}/></label><label className="jz-field">كلمة المرور<input name="password" type="password" autoComplete="current-password" dir="ltr" required maxLength={200}/></label>{error&&<p className="jz-error" role="alert">{error}</p>}<button className="jz-btn" disabled={busy}>{busy?'جارٍ تسجيل الدخول…':'تسجيل الدخول'}<ArrowLeft size={18}/></button></form><p className="jz-muted">حسابك وصلاحياتك يحددهما مسؤول المنصة.</p></section></main></div>;
}
function MonitoringPage({page,route,user,onOpenPilgrim}:{page:string;route:string;user:User;onOpenPilgrim:(id:number)=>void}){
 return page==='sessions'?<SessionMonitoring onOpenPilgrim={onOpenPilgrim}/>:page==='alerts'?<AlertCenter user={user} onOpenPilgrim={onOpenPilgrim}/>:page==='messages'||page==='notifications'?<Messages user={user} initialPilgrim={Number(route.split('/')[1])||undefined}/>:page==='assessments'?<Assessments user={user} onOpenPilgrim={onOpenPilgrim}/>:page==='reports'?<Reports onOpenPilgrim={onOpenPilgrim}/>:<Governance page={page} user={user}/>;
}
function CohortsPage({user,lang,onOpen}:{user:User;lang:Lang;onOpen:(id:number)=>void}){
 const pilgrims=useRemote<Pilgrim[]>('/pilgrims'),users=useRemote<User[]>(user.role==='ADMIN'?'/users':null),catalog=useRemote<Catalog>('/programs');
 return <><PageHead title="مجموعات الإشراف" description="إشراف مشترك محفوظ إلى جانب المشرف المسؤول عن الملف."/><RemoteState loading={pilgrims.loading||catalog.loading||users.loading} error={pilgrims.error||catalog.error||users.error} retry={()=>{pilgrims.refresh();catalog.refresh();users.refresh()}}/>{pilgrims.data&&catalog.data&&<Cohorts user={user} lang={lang} users={users.data||[]} pilgrims={pilgrims.data} catalog={catalog.data} onOpen={onOpen}/>}</>;
}
function PersonalSettings({user,lang,setLang}:{user:User;lang:Lang;setLang:(lang:Lang)=>void}){
 return <><PageHead title="حسابي وتفضيلاتي"/><Surface title="بيانات الحساب"><p>{user.name}</p><p dir="ltr">{user.email}</p><p>المشرف · {user.clinical_authority?'مفوّض للمراجعة المهنية':'دون تفويض لاعتماد المحتوى'}</p><label className="jz-field">لغة التنقل<select value={lang} onChange={e=>setLang(e.target.value as Lang)}><option value="ar">العربية</option><option value="fr">Français</option><option value="en">English</option></select></label><p className="jz-muted">المحتوى المهني الجديد بالعربية، مع الحفاظ على خيارات التنقل السابقة.</p></Surface></>;
}
