export function RemoteState({loading,error,retry}:{loading:boolean;error:string;retry:()=>void}){
 return <>{loading&&<p role="status" className="jz-muted">جارٍ تحميل البيانات…</p>}{error&&<div className="jz-error" role="alert">{error} <button className="jz-btn jz-btn-secondary" onClick={retry}>إعادة المحاولة</button></div>}</>;
}
