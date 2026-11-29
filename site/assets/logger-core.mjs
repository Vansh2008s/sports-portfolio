// Pure helpers shared by the browser and Node verification.
export const SAMPLE_ENTRIES = [
  {id:'sample-1',seconds:42.5,tag:'Shot',note:'Fictional sample: wide shot from the left channel.',source:'sample',video:''},
  {id:'sample-2',seconds:88,tag:'Save',note:'Fictional sample: goalkeeper parries the effort.',source:'sample',video:''},
  {id:'sample-3',seconds:142.25,tag:'Chance',note:'Fictional sample: cut-back into the penalty area.',source:'sample',video:''}
];
export function timecode(seconds) {
  const ms = Math.round(seconds * 1000);
  const hours = Math.floor(ms / 3600000);
  const minutes = Math.floor(ms / 60000) % 60;
  const secs = Math.floor(ms / 1000) % 60;
  return `${String(hours).padStart(2,'0')}:${String(minutes).padStart(2,'0')}:${String(secs).padStart(2,'0')}.${String(ms%1000).padStart(3,'0')}`;
}
export function parseTimecode(value) {
  if (/^\d+(\.\d+)?$/.test(value.trim())) return Number(value);
  const match = value.trim().match(/^(?:(\d+):)?([0-5]?\d):([0-5]\d)(?:\.(\d{1,3}))?$/);
  if (!match) throw new Error('Use seconds, MM:SS, or HH:MM:SS.mmm.');
  return Number(match[1]||0)*3600 + Number(match[2])*60 + Number(match[3]) + Number((match[4]||'0').padEnd(3,'0'))/1000;
}
export function csv(entries) {
  const protect = value => {
    let text = String(value ?? '');
    if (/^[=+@-]/.test(text)) text = "'" + text;
    return '"' + text.replaceAll('"','""') + '"';
  };
  const rows = [['time_seconds','timecode','tag','note','source','video_name'], ...[...entries].sort((a,b)=>a.seconds-b.seconds).map(e=>[e.seconds,timecode(e.seconds),e.tag,e.note,e.source,e.video])];
  return rows.map(row=>row.map(protect).join(',')).join('\r\n') + '\r\n';
}
