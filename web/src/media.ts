/** Media values stay compatible with the versioned exercise API. */
export type ExerciseMediaValue={type:'video'|'gif'|'image'|'slides';url:string;urls?:string[];caption?:string};

export function safeMediaUrl(value:string):boolean{
 const url=value.trim();
 if(!url||url!==value||/[\u0000-\u0020\\]/.test(url))return false;
 if(url.startsWith('/')&&!url.startsWith('//'))return true;
 try{const parsed=new URL(url);return parsed.protocol==='https:'&&!!parsed.hostname&&!parsed.username&&!parsed.password}catch{return false}
}

export function youtubeId(value:string):string|null{
 if(!safeMediaUrl(value)||value.startsWith('/'))return null;
 const url=new URL(value),host=url.hostname.toLowerCase();let id:string|null=null;
 if(host==='youtu.be')id=url.pathname.split('/')[1];
 else if(['youtube.com','www.youtube.com','m.youtube.com','youtube-nocookie.com','www.youtube-nocookie.com'].includes(host)){
  const parts=url.pathname.split('/').filter(Boolean);
  if(parts[0]==='watch')id=url.searchParams.get('v');
  else if(['embed','shorts','live'].includes(parts[0]))id=parts[1];
 }
 return id&&/^[A-Za-z0-9_-]{11}$/.test(id)?id:null;
}

export function isYouTubeHost(value:string):boolean{
 try{return /(^|\.)youtube\.com$|(^|\.)youtube-nocookie\.com$|^youtu\.be$/i.test(new URL(value).hostname)}catch{return false}
}

export function mediaUrlKind(value:string):'youtube'|'video'|'image'|'gif'|'invalid'|'unknown'{
 if(!safeMediaUrl(value))return 'invalid';
 if(youtubeId(value))return 'youtube';
 if(isYouTubeHost(value))return 'invalid';
 const path=new URL(value,'https://jahiz.invalid').pathname.toLowerCase();
 if(/\.gif$/.test(path))return 'gif';
 if(/\.(png|jpe?g|webp)$/.test(path))return 'image';
 if(/\.(mp4|webm|mov|m4v)$/.test(path))return 'video';
 return 'unknown';
}
