import {useEffect} from 'react';
import {ArrowUpLeft, Bell, Check, ClipboardCheck, Footprints, RefreshCw, TriangleAlert, Users, Layers, Target, Download} from 'lucide-react';
import './Dashboard.css';
import type {User} from './api';
import {useRemote,date,number,safeCSV} from './platform';
import {EmptyState,Status,Surface} from './components/PlatformUI';

type Capacity={id:number;name:string;email:string;active:boolean;clinical_authority:boolean;assigned:number;capacity:number;available:number};
type Metrics={total_pilgrims:number;total_supervisors:number;waiting:number;pending_initial:number;pending_program:number;active_programs:number;completed_programs:number;open_alerts:number;completed_sessions:number;total_sessions:number;adherence:number|null};
type Attention={id:number;name:string;suspended:boolean;open_alerts:number;missed:number;has_initial_assessment:boolean;program:unknown|null};
type Overview={metrics:Metrics;capacity:Capacity[];attention:Attention[]};
type DashboardAlert={id:number;pilgrim_id:number;pilgrim_name:string;severity?:string;priority?:string;reason:string;created_at:string;status:string};
type Props={user:User;onNavigate:(page:string)=>void;onOpenPilgrim:(id:number)=>void};
const severityOrder:Record<string,number>={critical:0,high:1,medium:2,low:3};

function Freshness({updated,stale}:{updated:Date|null;stale:boolean}){
 if(!updated)return null;
 return <span className={`jz-freshness ${stale?'is-stale':''}`}>{stale?'تعذر التحديث · آخر بيانات: ':'آخر تحديث: '}<time dateTime={updated.toISOString()}>{new Intl.DateTimeFormat('ar-MA',{hour:'2-digit',minute:'2-digit'}).format(updated)}</time></span>;
}
function LoadingPanel(){return <div className="jz-dashboard-loading" role="status" aria-label="جارٍ تحميل البيانات"><div className="jz-skeleton-line"/><div className="jz-skeleton-line"/><div className="jz-skeleton"/></div>}

export function Dashboard({user,onNavigate,onOpenPilgrim}:Props){
 const overview=useRemote<Overview>('/platform/overview');
 const alerts=useRemote<{items:DashboardAlert[]}>('/platform/alerts');
 useEffect(()=>{const interval=setInterval(()=>{overview.refresh();alerts.refresh()},30000);return()=>clearInterval(interval)},[overview.refresh,alerts.refresh]);
 const admin=user.role==='ADMIN',data=overview.data,metrics=data?.metrics;
 const openAlerts=(alerts.data?.items||[]).filter(alert=>!['closed','resolved'].includes(alert.status)).sort((a,b)=>(severityOrder[a.severity||a.priority||'low']??4)-(severityOrder[b.severity||b.priority||'low']??4));
 const urgent=openAlerts.filter(alert=>['critical','high'].includes(alert.severity||alert.priority||''));
 const mine=data?.capacity.find(row=>row.id===user.id);
 const totalSessions=metrics?.total_sessions||0,completed=metrics?.completed_sessions||0;
 const progress=totalSessions?Math.min(100,Math.round(completed/totalSessions*100)):null;
 const activeSupervisors=data?.capacity.filter(row=>row.active)||[];
 const assigned=admin?activeSupervisors.reduce((sum,row)=>sum+row.assigned,0):mine?.assigned;
 const capacity=admin?activeSupervisors.reduce((sum,row)=>sum+row.capacity,0):mine?.capacity;
 const available=admin?activeSupervisors.reduce((sum,row)=>sum+row.available,0):mine?.available;
 function refresh(){overview.refresh();alerts.refresh()}
 return <div className="jz-overview">
  <h1 className="jz-visually-hidden">لوحة الإشراف</h1><div className="jz-overview-toolbar"><div className="jz-overview-scope"><span/>{admin?'نطاق المنصة':'نطاق إشرافك'}<Freshness updated={overview.updated} stale={!!overview.error}/></div><div className="jz-actions"><button type="button" className="jz-btn-secondary" disabled={overview.loading||alerts.loading} onClick={refresh}><RefreshCw size={16}/>تحديث</button><button type="button" className="jz-btn" disabled={!metrics} onClick={()=>metrics&&safeCSV([['المؤشر','القيمة'],['الحجاج',metrics.total_pilgrims],['الحصص المكتملة',metrics.completed_sessions],['مجموع الحصص',metrics.total_sessions],['إكمال الحصص المستحقة',metrics.adherence],['البرامج النشطة',metrics.active_programs],['البرامج المكتملة',metrics.completed_programs],['التنبيهات المفتوحة',metrics.open_alerts]])}><Download size={16}/>تصدير الملخص</button></div></div>
  <div className="jz-overview-stats">{[
   {label:admin?'الحجاج المسجّلون':'الحجاج ضمن نطاقك',value:metrics?.total_pilgrims,detail:'ملفات ضمن صلاحياتك',route:'pilgrims',icon:Users},
   {label:'إكمال الحصص المستحقة',value:metrics?.adherence,suffix:'%',detail:'المكتمل من الحصص المستحقة',route:'reports',icon:Target},
   {label:'الحصص المكتملة',value:metrics?.completed_sessions,detail:metrics?`من ${number(metrics.total_sessions)} حصة مخططة`:'سجل الحصص',route:'sessions',icon:ClipboardCheck},
   {label:'تنبيهات عاجلة وعالية',value:alerts.data?urgent.length:undefined,detail:alerts.data?`${number(openAlerts.length)} تنبيه مفتوح`:'متابعة التنبيهات',route:'alerts',icon:TriangleAlert,danger:true},
   {label:'البرامج المكتملة',value:metrics?.completed_programs,detail:metrics?`${number(metrics.active_programs)} برامج نشطة`:'برامج التحضير',route:'programs',icon:Layers}
  ].map(stat=>{const Icon=stat.icon;return <a className={`jz-overview-stat ${stat.danger?'is-danger':''}`} href={`#${stat.route}`} key={stat.route} onClick={e=>{if(!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&!e.altKey){e.preventDefault();onNavigate(stat.route)}}}><span className="jz-overview-stat-label"><span className="jz-overview-symbol"><Icon size={19}/></span>{stat.label}<ArrowUpLeft size={14}/></span><strong>{number(stat.value)}{typeof stat.value==='number'&&stat.suffix&&<small>{stat.suffix}</small>}</strong><span className="jz-overview-stat-detail">{stat.detail}</span></a>})}</div>
  <div className="jz-dashboard-grid">
   <Surface title={<><Bell size={19}/> الأولوية الآن</>} className="jz-span-8 jz-priority-surface" action={<a className="jz-text-link" href="#alerts" onClick={e=>{if(!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&!e.altKey){e.preventDefault();onNavigate('alerts')}}}>مركز التنبيهات<ArrowUpLeft size={16}/></a>}>
    {alerts.error?<div className="jz-error" role="alert"><TriangleAlert size={18}/><p>{alerts.error}</p><button className="jz-btn jz-btn-secondary" onClick={alerts.refresh}>أعد المحاولة</button></div>:null}
    {alerts.loading&&!alerts.data?<LoadingPanel/>:alerts.data?<>
     <div className="jz-priority-summary"><strong>{number(openAlerts.length)}</strong><div><h3>{openAlerts.length?'تنبيهات تحتاج متابعة':'المتابعة محدّثة'}</h3><p>{urgent.length?`${number(urgent.length)} بأولوية عاجلة أو عالية`:openAlerts.length?'راجع الحالات وسجّل إجراء المتابعة.':'لا توجد تنبيهات مفتوحة حالياً.'}</p></div><Freshness updated={alerts.updated} stale={!!alerts.error}/></div>
     {openAlerts.slice(0,4).map(alert=><div className="jz-list-row jz-alert-item" key={alert.id}><span className={`jz-alert-marker ${['critical','high'].includes(alert.severity||alert.priority||'')?'is-urgent':''}`}><TriangleAlert size={20}/></span><div><div className="jz-inline-title"><button className="jz-name-link" onClick={()=>onOpenPilgrim(alert.pilgrim_id)}><bdi>{alert.pilgrim_name}</bdi></button><Status value={alert.severity||alert.priority||'low'}/></div><p dir="auto">{alert.reason}</p><small><time dateTime={alert.created_at}>{date(alert.created_at)}</time></small></div><button className="jz-icon-btn" aria-label={`متابعة تنبيه ${alert.pilgrim_name}`} onClick={()=>onNavigate('alerts')}><ArrowUpLeft size={18}/></button></div>)}
     {!openAlerts.length?<div className="jz-clear-state"><span><Check size={22}/></span><p>ستظهر هنا الحالات التي تستدعي تدخلك.</p></div>:null}
    </>:null}
   </Surface>
   <Surface title={admin?'قدرة فريق الإشراف':'نطاق إشرافك'} className="jz-span-4 jz-highlight jz-capacity-surface">
    {overview.error&&!data?<><p>تعذر تحميل بيانات الإشراف.</p><button className="jz-btn" onClick={overview.refresh}>أعد المحاولة</button></>:!data?<LoadingPanel/>:<>
     {assigned!==undefined&&capacity!==undefined?<><div className="jz-capacity-number" dir="ltr"><strong>{number(assigned)}</strong><span>/ {number(capacity)}</span></div><p>{admin?'حاج معيّن إلى فريق الإشراف النشط':'حاج معيّن إليك مباشرة'}</p><progress value={assigned} max={capacity||1} aria-label={admin?'السعة المستخدمة لفريق الإشراف':'الحجاج المعيّنون من السعة القصوى'}/><div className="jz-capacity-foot"><span>{number(available)} {admin?'مكان متاح':'مكاناً متاحاً'}</span><strong>{admin?`${number(activeSupervisors.length)} مشرف نشط`:'الحد الأقصى: 49 حاجاً'}</strong></div></>:<EmptyState title="لا توجد بيانات سعة" description="لم يتوفر سجل التعيين لهذا الحساب."/>}
     {admin&&metrics?.waiting?<div className="jz-waiting-note"><Users size={19}/><p><strong>{number(metrics.waiting)} في قائمة الانتظار</strong><span>بانتظار توفر مشرف.</span></p></div>:null}
     <button className="jz-btn" onClick={()=>onNavigate(admin?'supervisors':'pilgrims')}>{admin?'إدارة توزيع الحجاج':'عرض الحجاج'}<ArrowUpLeft size={17}/></button><Freshness updated={overview.updated} stale={!!overview.error}/>
    </>}
   </Surface>
   <Surface title="الخطوة التالية" className="jz-span-8 jz-next-surface">
    {overview.error?<div className="jz-error" role="alert"><TriangleAlert size={18}/><p>{overview.error}</p><button className="jz-btn jz-btn-secondary" onClick={overview.refresh}>أعد المحاولة</button></div>:null}
    {!metrics?overview.loading?<LoadingPanel/>:null:<>
     <div className="jz-task-steps"><button onClick={()=>onNavigate('assessments')} className="jz-task-step"><span className="jz-task-icon"><ClipboardCheck size={21}/></span><div><strong>{number(metrics.pending_initial)}</strong><h3>بانتظار التقييم الأولي</h3><p>مراجعة النتائج قبل اختيار مسار التحضير</p></div><ArrowUpLeft size={18}/></button><button onClick={()=>onNavigate('programs')} className="jz-task-step"><span className="jz-task-icon"><Footprints size={21}/></span><div><strong>{number(metrics.pending_program)}</strong><h3>بحاجة إلى برنامج</h3><p>إعداد برنامج فردي ومراجعته قبل النشر</p></div><ArrowUpLeft size={18}/></button></div>
     <div className="jz-attention-heading"><h3>حجاج يحتاجون انتباهك</h3><a className="jz-text-link" href="#pilgrims" onClick={e=>{if(!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&!e.altKey){e.preventDefault();onNavigate('pilgrims')}}}>جميع الملفات<ArrowUpLeft size={15}/></a></div>
     {data?.attention.length?data.attention.slice(0,4).map(person=><button className="jz-list-row" onClick={()=>onOpenPilgrim(person.id)} key={person.id}><span className="jz-row-avatar" aria-hidden="true">{person.name[0]}</span><div><strong><bdi>{person.name}</bdi></strong><small>{person.suspended?'التمرين معلّق · متابعة مطلوبة':person.open_alerts?`${number(person.open_alerts)} تنبيهات للمتابعة`:person.missed?`${number(person.missed)} حصص فائتة · تواصل مطلوب`:!person.has_initial_assessment?'بانتظار التقييم الأولي':!person.program?'بانتظار برنامج فردي':'مراجعة المتابعة'}</small></div>{person.suspended?<Status value="suspended"/>:null}<ArrowUpLeft size={17}/></button>):<div className="jz-inline-empty"><Check size={18}/><p>لا توجد ملفات تتطلب متابعة إضافية حالياً.</p></div>}
    </>}
   </Surface>
   <Surface title="الحصص المسجّلة" className="jz-span-4 jz-progress-surface">
    {!metrics?<>{overview.loading?<LoadingPanel/>:<EmptyState title="البيانات غير متاحة" description="أعد تحديث بيانات اللوحة."/>}</>:<>
     {progress!==null?<><div className="jz-overview-donut"><svg viewBox="0 0 160 160" aria-hidden="true"><circle cx="80" cy="80" r="64" className="jz-donut-track"/><circle cx="80" cy="80" r="64" className="jz-donut-value" pathLength="100" strokeDasharray={`${progress} 100`}/></svg><div><strong>{number(progress)}<small>%</small></strong><span>إكمال الحصص</span></div></div><p className="jz-muted">نسبة الحصص المكتملة من إجمالي الحصص</p><progress value={completed} max={totalSessions} aria-label="نسبة الحصص المسجلة"/><div className="jz-progress-denominator"><strong>{number(completed)}</strong><span>من {number(totalSessions)} حصة</span></div></>:<EmptyState title="لم تُخطط حصص بعد" description="يظهر التقدم عند تعيين البرامج وتسجيل الحصص."/>}
     <div className="jz-stats-band"><div className="jz-metric"><strong>{number(metrics.active_programs)}</strong><span>برامج نشطة</span></div><div className="jz-metric"><strong>{number(metrics.completed_programs)}</strong><span>برامج مكتملة</span></div></div>
     <a className="jz-text-link" href="#sessions" onClick={e=>{if(!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&!e.altKey){e.preventDefault();onNavigate('sessions')}}}>تفاصيل الحصص والأداء<ArrowUpLeft size={16}/></a>
    </>}
   </Surface>
   {admin&&data?<Surface title="توزيع الإشراف" className="jz-span-8" action={<a className="jz-text-link" href="#supervisors" onClick={e=>{if(!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&!e.altKey){e.preventDefault();onNavigate('supervisors')}}}>إدارة المشرفين<ArrowUpLeft size={16}/></a>}>
    {data.capacity.length?<div className="jz-table-wrap"><table className="jz-table"><thead><tr><th>المشرف</th><th>الحجاج المعيّنون</th><th>الأماكن المتاحة</th><th>الحالة</th></tr></thead><tbody>{data.capacity.slice(0,5).map(row=><tr key={row.id}><td><strong><bdi>{row.name}</bdi></strong><small><bdi>{row.email}</bdi></small></td><td><div className="jz-load-cell"><bdi dir="ltr">{number(row.assigned)} / {number(row.capacity)}</bdi><progress value={row.assigned} max={row.capacity} aria-label={`سعة ${row.name}`}/></div></td><td>{number(row.available)}</td><td><Status value={row.active?'active':'inactive'}/></td></tr>)}</tbody></table></div>:<EmptyState title="لا يوجد مشرفون بعد" description="أضف حساب مشرف لبدء توزيع الحجاج."/>}
   </Surface>:null}
   {metrics?<Surface className={admin?'jz-span-4 jz-platform-summary':'jz-span-12 jz-platform-summary'} title={admin?'المنصة في أرقام':'نظرة على ملفاتك'}><div className="jz-summary-total"><strong>{number(metrics.total_pilgrims)}</strong><span>{admin?'حاج مسجّل':'حاج ضمن نطاق متابعتك'}</span></div><div className="jz-summary-details">{admin?<p><span>المشرفون</span><strong>{number(metrics.total_supervisors)}</strong></p>:null}<p><span>بانتظار التقييم</span><strong>{number(metrics.pending_initial)}</strong></p><p><span>بانتظار البرنامج</span><strong>{number(metrics.pending_program)}</strong></p><p><span>التنبيهات المفتوحة</span><strong>{number(metrics.open_alerts)}</strong></p></div><a className="jz-text-link" href="#reports" onClick={e=>{if(!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&!e.altKey){e.preventDefault();onNavigate('reports')}}}>عرض التقارير<ArrowUpLeft size={16}/></a></Surface>:null}
  </div>
 </div>;
}
