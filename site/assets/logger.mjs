import {SAMPLE_ENTRIES,timecode,parseTimecode,csv} from './logger-core.mjs';
const $ = id => document.getElementById(id);
const KEY = 'shreyansh-sports-logger-v1';
let entries=[], editing=null, undone=null, objectURL=null, source='sample', filename='';
let exportURL=null;
try { const saved=JSON.parse(localStorage.getItem(KEY)||'null'); if(saved?.version===1 && Array.isArray(saved.entries)) entries=saved.entries.filter(e=>Number.isFinite(e.seconds)&&e.seconds>=0&&typeof e.note==='string'&&typeof e.tag==='string'); } catch { $('logger-status').textContent='Saved data could not be read. Your browser may block local storage.'; }
function say(message){ $('logger-status').textContent=message; }
function persist(){
  if(exportURL){URL.revokeObjectURL(exportURL);exportURL=null;$('csv-preview-panel').hidden=true;}
  try {localStorage.setItem(KEY,JSON.stringify({version:1,entries}));return true;}
  catch {say('Entries are available now, but this browser blocked persistence. Export before leaving.');return false;}
}
function current(){ return objectURL ? $('local-video').currentTime : Number($('sample-clock').value); }
function render(){
  $('entry-body').replaceChildren();
  [...entries].sort((a,b)=>a.seconds-b.seconds).forEach(entry=>{
    const row=document.createElement('tr');
    for(const value of [timecode(entry.seconds),entry.tag,entry.note,entry.source==='sample'?'Fictional sample':entry.video||'Manual']){
      const cell=document.createElement('td');cell.textContent=value;row.append(cell);
    }
    const actions=document.createElement('td');
    const edit=document.createElement('button');edit.type='button';edit.textContent='Edit';edit.setAttribute('aria-label',`Edit ${entry.tag} at ${timecode(entry.seconds)}`);
    edit.onclick=()=>{ editing=entry.id;$('log-time').value=timecode(entry.seconds);$('log-tag').value=entry.tag;$('log-note').value=entry.note;$('save-entry').textContent='Update entry';$('cancel-edit').hidden=false;$('log-time').focus(); };
    const remove=document.createElement('button');remove.type='button';remove.textContent='Remove';remove.setAttribute('aria-label',`Remove ${entry.tag} at ${timecode(entry.seconds)}`);
    remove.onclick=()=>{undone=entry;entries=entries.filter(e=>e.id!==entry.id);$('undo-remove').hidden=false;persist();render();say('Entry removed. Undo is available.');};
    actions.append(edit,remove);row.append(actions);$('entry-body').append(row);
  });
  $('entry-count').textContent=`${entries.length} ${entries.length===1?'entry':'entries'} saved on this device`;
  $('empty-log').hidden=entries.length>0;
  $('export-log').disabled=entries.length===0;
}
function cancel(){editing=null;$('save-entry').textContent='Add entry';$('cancel-edit').hidden=true;$('log-note').value='';}
function add(event){
  event?.preventDefault();
  try {
    const seconds=parseTimecode($('log-time').value);
    if(!Number.isFinite(seconds)||seconds<0) throw new Error('Timestamp must be zero or greater.');
    const prior=entries.find(e=>e.id===editing);
    const belongsToVideo=objectURL&&(!prior||(prior.source==='local video'&&prior.video===filename));
    if(belongsToVideo&&Number.isFinite($('local-video').duration)&&seconds>$('local-video').duration) throw new Error('Timestamp is beyond this video’s duration.');
    const entry={id:editing||crypto.randomUUID(),seconds,tag:$('log-tag').value,note:$('log-note').value.trim(),source:prior?.source||source,video:prior?.video||filename};
    if(editing) entries=entries.map(e=>e.id===editing?entry:e);else entries.push(entry);
    const saved=persist();render();cancel();if(saved)say('Saved locally. No video or entries were uploaded.');
  } catch(error){say(error.message);}
}
$('log-form').addEventListener('submit',add);
$('cancel-edit').onclick=cancel;
$('capture-time').onclick=()=>{$('log-time').value=timecode(current());say('Current playback time captured.');};
$('sample-clock').oninput=()=>{$('sample-time').textContent=timecode(current());if(!editing)$('log-time').value=timecode(current());};
$('sample-session').onclick=()=>{
  const missing=SAMPLE_ENTRIES.filter(s=>!entries.some(e=>e.id===s.id));entries.push(...missing.map(e=>({...e})));persist();render();say(`Loaded ${missing.length} fictional sample entries. Existing entries were kept.`);
};
$('undo-remove').onclick=()=>{if(undone){entries.push(undone);undone=null;$('undo-remove').hidden=true;persist();render();say('Entry restored.');}};
$('video-file').onchange=()=>{
  const file=$('video-file').files?.[0];if(!file)return;
  if(objectURL)URL.revokeObjectURL(objectURL);
  objectURL=URL.createObjectURL(file);filename=file.name;source='local video';
  $('local-video').src=objectURL;$('local-video').hidden=false;$('sample-player').hidden=true;
  $('video-name').textContent=`Local file: ${filename} · stays on this device`;
  say('Local video ready. Re-select it after a reload; the browser does not retain the file.');
};
$('export-log').onclick=()=>{
  const text=csv(entries);
  if(exportURL)URL.revokeObjectURL(exportURL);
  exportURL=URL.createObjectURL(new Blob(['\uFEFF'+text],{type:'text/csv;charset=utf-8'}));
  $('csv-preview').value=text;$('csv-download').href=exportURL;
  $('csv-preview-panel').hidden=false;$('csv-preview-panel').open=true;
  say('CSV ready. Review the export below, then download the file. Sample rows remain labeled sample.');
};
document.addEventListener('keydown',event=>{
  if(event.ctrlKey||event.metaKey||event.altKey||event.target.closest('input,textarea,select,button'))return;
  const tag={s:'Shot',g:'Goal',c:'Chance',k:'Save',b:'Bookmark'}[event.key.toLowerCase()];
  if(tag){event.preventDefault();$('log-tag').value=tag;$('log-time').value=timecode(current());add();}
  if(event.code==='Space'&&objectURL){event.preventDefault();const v=$('local-video');v.paused?v.play():v.pause();}
});
$('log-time').value=timecode(0);render();
