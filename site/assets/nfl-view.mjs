import {selectPlays,summarize} from './nfl-core.mjs';
const $=id=>document.getElementById(id);let selected=[];
const percent=v=>v===null?'—':`${(v*100).toFixed(1)}%`;
try{
 const response=await fetch('assets/data/nfl.json'+new URL(import.meta.url).search);if(!response.ok)throw new Error('Could not load local NFL results.');const data=await response.json();
 function render(){
  const [low,high]=$('nfl-distance').value.split(',').map(Number);
  selected=selectPlays(data.plays,low,high,$('nfl-territory').value,$('nfl-season').value);const result=summarize(selected);
  $('nfl-go').textContent=percent(result.go_rate);$('nfl-go-n').textContent=`${result.attempts.toLocaleString()} attempts / ${result.decisions.toLocaleString()} decisions`;
  $('nfl-convert').textContent=percent(result.conversion_rate);$('nfl-convert-n').textContent=`${result.conversions.toLocaleString()} conversions / ${result.attempts.toLocaleString()} attempts`;
  $('nfl-total').textContent=result.decisions.toLocaleString();$('nfl-status').textContent=result.decisions?'Rates describe the selected eligible situations; they are not recommendations.':'No eligible plays match this filter. No rate is estimated.';
  $('nfl-chart').replaceChildren();
  for(const [type,label] of [['go','Go for it'],['punt','Punt'],['field_goal','Field goal']]){
   const count=selected.filter(r=>r.decision===type).length,row=document.createElement('div');row.className='decision-row';
   const name=document.createElement('span');name.textContent=label;
   const track=document.createElement('div');track.className='bar-track';const bar=document.createElement('div');bar.className=`bar ${type}`;bar.style.width=`${result.decisions?100*count/result.decisions:0}%`;track.append(bar);
   const number=document.createElement('strong');number.textContent=`${count.toLocaleString()} (${result.decisions?(100*count/result.decisions).toFixed(1):'—'}${result.decisions?'%':''})`;row.append(name,track,number);$('nfl-chart').append(row);
  }
  $('nfl-plays').replaceChildren();selected.slice(0,30).forEach(r=>{const row=document.createElement('tr');for(const text of [`${r.game_id} / ${r.play_id}`,`${r.yards_to_go} to go · ${r.yardline_100} from goal`,r.decision.replace('_',' '),r.decision==='go'?(r.converted?'Converted':'Failed'):'Kick decision',r.description]){const td=document.createElement('td');td.textContent=text;row.append(td);}$('nfl-plays').append(row);});$('nfl-export').disabled=!selected.length;
 }
 for(const id of ['nfl-distance','nfl-territory','nfl-season'])$(id).onchange=render;
 $('nfl-reset').onclick=()=>{$('nfl-season').value='all';$('nfl-distance').value='1,99';$('nfl-territory').value='all';render();};
 $('nfl-export').onclick=()=>{const keys=['season','game_id','play_id','yards_to_go','yardline_100','decision','converted','description'];const quote=x=>'"'+String(x).replaceAll('"','""')+'"';const text=[keys,...selected.map(r=>keys.map(k=>r[k]))].map(r=>r.map(quote).join(',')).join('\r\n');const url=URL.createObjectURL(new Blob([text],{type:'text/csv'})),a=document.createElement('a');a.href=url;a.download='nfl-fourth-down-filter.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};render();
}catch(error){$('nfl-status').textContent=error.message+' Start python preview.py to use the local demo.';}
