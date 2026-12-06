import type {Row} from '../platform';
export function ReportChart({rows}:{rows:Row[]}){
 const reports=[...rows].filter(r=>r.created_at).sort((a,b)=>new Date(a.created_at).getTime()-new Date(b.created_at).getTime());
 if(reports.length<2)return null;
 const x=(i:number)=>20+i*560/(reports.length-1),y=(v:number)=>110-v*10;
 return <figure className="jz-report-chart"><figcaption>تغيّر الجهد والألم حسب ترتيب التقارير <span>الجهد ● <b>الألم ●</b></span></figcaption><svg viewBox="0 0 600 140" role="img" aria-label="الجهد والألم من صفر إلى عشرة، من أقدم تقرير يساراً إلى أحدث تقرير يميناً"><text x="2" y="15">10</text><text x="6" y="114">0</text>{[0,5,10].map(v=><line key={v} x1="20" x2="580" y1={y(v)} y2={y(v)} stroke="#dfe5dc"/>)}{(['rpe','pain'] as const).map(key=><g key={key} stroke={key==='pain'?'#bd5149':'#126747'} fill="none">{reports.map((r,i)=>{const value=r[key],previous=reports[i-1]?.[key];return typeof value==='number'&&value>=0&&value<=10?<g key={i}>{i>0&&typeof previous==='number'&&previous>=0&&previous<=10&&<line x1={x(i-1)} y1={y(previous)} x2={x(i)} y2={y(value)} strokeWidth="2"/>}<circle cx={x(i)} cy={y(value)} r="3"><title>{new Date(r.created_at).toLocaleDateString('ar-MA')}: {key==='pain'?'الألم':'الجهد'} {value}/10</title></circle></g>:null})}</g>)}<text x="20" y="135">الأقدم</text><text x="545" y="135">الأحدث</text></svg></figure>;
}
