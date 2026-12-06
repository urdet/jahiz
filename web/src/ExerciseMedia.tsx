import {useEffect,useState} from 'react';
import {ExternalLink,ImageOff,Play,RefreshCw} from 'lucide-react';
import {safeMediaUrl,youtubeId,isYouTubeHost} from './media';
import type {ExerciseMediaValue} from './media';

export function ExerciseMediaThumbnail({media,label}:{media?:ExerciseMediaValue;label:string}){
 const url=media?.url||media?.urls?.[0]||'',id=youtubeId(url);
 const [failed,setFailed]=useState(false);
 useEffect(()=>{setFailed(false)},[url,media?.type]);
 if(!media||!safeMediaUrl(url)||failed)return <span className="jz-library-thumbnail is-empty" aria-label={media?'تعذر عرض أول وسيط':'لا توجد وسائط'}><ImageOff size={19}/><small>{media?'غير متاح':'لا وسائط'}</small></span>;
 const video=media.type==='video';
 return <span className="jz-library-thumbnail" aria-label={`أول وسيط للتمرين ${label}`}>
  {video&&!id?<video src={url} muted playsInline preload="metadata" aria-hidden="true" onError={()=>setFailed(true)}/>:<img src={id?`https://i.ytimg.com/vi/${id}/hqdefault.jpg`:url} loading="lazy" alt={media.caption||`أول وسيط للتمرين ${label}`} onError={()=>setFailed(true)}/>}
  {video&&<Play className="jz-library-thumbnail-play" size={15} fill="currentColor" aria-hidden="true"/>}
 </span>;
}

function MediaResource({url,video,caption}:{url:string;video?:boolean;caption:string}){
 const [status,setStatus]=useState<'loading'|'ready'|'error'>('loading'),[attempt,setAttempt]=useState(0);
 useEffect(()=>{setStatus('loading')},[url]);
 useEffect(()=>{if(status!=='loading')return;const timer=window.setTimeout(()=>setStatus('error'),15000);return()=>window.clearTimeout(timer)},[status,url,attempt]);
 if(!safeMediaUrl(url))return <div className="jz-media-feedback is-error" role="status"><ImageOff size={23}/><p>الرابط غير صالح. استخدم رابط HTTPS أو ارفع ملفًا من جهازك.</p></div>;
 return <div className={`jz-media-resource is-${status}`}>
  {status==='loading'&&<span className="jz-media-loading" role="status">جارٍ تحميل {video?'الفيديو':'الصورة'}…</span>}
  {status!=='error'&&(video?<video key={`${url}-${attempt}`} controls playsInline preload="metadata" src={url} aria-label={caption} onLoadedMetadata={()=>setStatus('ready')} onError={()=>setStatus('error')}/>:<img key={`${url}-${attempt}`} src={url} alt={caption} loading="lazy" onLoad={()=>setStatus('ready')} onError={()=>setStatus('error')}/>)}
  {status==='error'&&<div className="jz-media-feedback is-error" role="status"><ImageOff size={23}/><p>تعذر عرض {video?'الفيديو':'الصورة'}. تحقق من الرابط وتنسيق الملف أو أعد رفعه.</p><button type="button" className="jz-media-retry" onClick={()=>{setAttempt(n=>n+1);setStatus('loading')}}><RefreshCw size={15}/>إعادة المحاولة</button></div>}
 </div>;
}

function YouTubeVideo({id,caption,compact}:{id:string;caption:string;compact?:boolean}){
 const [playing,setPlaying]=useState(false),[failed,setFailed]=useState(false),[loaded,setLoaded]=useState(false),[thumbnailFailed,setThumbnailFailed]=useState(false);
 useEffect(()=>{if(!playing||loaded)return;const timer=window.setTimeout(()=>setFailed(true),12000);return()=>window.clearTimeout(timer)},[playing,loaded]);
 useEffect(()=>{if(loaded)setFailed(false)},[loaded]);
 return <div className={`jz-youtube ${compact?'is-compact':''}`}>
  {!playing?<button type="button" className="jz-youtube-poster" onClick={()=>setPlaying(true)} aria-label={`تشغيل ${caption}`}>
   {!thumbnailFailed&&<img src={`https://i.ytimg.com/vi/${id}/hqdefault.jpg`} alt="" loading="lazy" onError={()=>setThumbnailFailed(true)}/>}
   <span className="jz-youtube-play"><Play size={24} fill="currentColor"/></span><span className="jz-youtube-label">YouTube</span>
  </button>:<div className="jz-youtube-frame"><iframe title={caption} src={`https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0`} allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowFullScreen referrerPolicy="strict-origin-when-cross-origin" onLoad={()=>setLoaded(true)}/>{failed&&!loaded&&<p className="jz-media-feedback is-error">تعذر تحميل مشغل YouTube. افتح الفيديو من الرابط أدناه.</p>}</div>}
  <a className="jz-media-external" href={`https://www.youtube.com/watch?v=${id}`} target="_blank" rel="noopener noreferrer">فتح على YouTube<ExternalLink size={13}/></a>
  {playing&&<p className="jz-media-hint">إذا كان الفيديو خاصًا أو يمنع التضمين، افتحه على YouTube أو استخدم ملف فيديو.</p>}
 </div>;
}

export function ExerciseMedia({media,compact=false}:{media:ExerciseMediaValue;compact?:boolean}){
 const caption=media.caption||'شرح التمرين';
 const urls=media.type==='slides'?Array.from(new Set([media.url,...media.urls||[]].filter(Boolean))):[media.url];
 if(media.type==='video'){
  const id=youtubeId(media.url);
  if(id)return <YouTubeVideo key={id} id={id} caption={caption} compact={compact}/>;
  if(isYouTubeHost(media.url))return <div className="jz-media-feedback is-error" role="status">رابط YouTube غير مكتمل. الصق رابط الفيديو أو Shorts، وليس رابط القناة أو قائمة التشغيل.</div>;
 }
 return <div className={`jz-exercise-media ${media.type==='slides'?'is-slides':''}`}>{urls.length?urls.map((url,index)=><MediaResource key={`${url}-${index}`} url={url} video={media.type==='video'} caption={media.type==='slides'?`${caption} — الشريحة ${index+1}`:caption}/>):<div className="jz-media-feedback">أضف صورة أو فيديو لمعاينة الشرح هنا.</div>}</div>;
}
