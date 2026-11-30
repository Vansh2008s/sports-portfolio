import {selectPlays,summarize} from './nfl-core.mjs';
import {$, announce, getParams, setParams, copyLink} from './chart-kit.mjs';
const PAGE=30,percent=v=>v===null?'—':`${(v*100).toFixed(1)}%`;
const LABELS={go:'Go for it',punt:'Punt',field_goal:'Field goal'};
let selected=[],decision=null,page=1;
try{
 const response=await fetch('assets/data/nfl.json'+new URL(import.meta.url).search);if(!response.ok)throw new Error('Could not load local NFL results.');const data=await response.json();
 function syncUrl(){
  const season=$('nfl-season').value,dist=$('nfl-distance').value,terr=$('nfl-territory').value;
  setParams({season:season==='all'?null:season,dist:dist==='1,99'?null:dist,terr:terr==='all'?null:terr,dec:decision,page:page>1?page:null});
 }
 function render({focusDecision=null}={}){
  const [low,high]=$('nfl-distance').value.split(',').map(Number);
  selected=selectPlays(data.plays,low,high,$('nfl-territory').value,$('nfl-season').value);const result=summarize(selected);
  $('nfl-go').textContent=percent(result.go_rate);$('nfl-go-n').textContent=`${result.attempts.toLocaleString()} attempts / ${result.decisions.toLocaleString()} decisions`;
  $('nfl-convert').textContent=percent(result.conversion_rate);$('nfl-convert-n').textContent=`${result.conversions.toLocaleString()} conversions / ${result.attempts.toLocaleString()} attempts`;
  $('nfl-total').textContent=result.decisions.toLocaleString();$('nfl-status').textContent=result.decisions?'Rates describe the selected eligible situations; they are not recommendations.':'No eligible plays match this filter. No rate is estimated.';
  const active=focusDecision||document.activeElement?.dataset?.decision;
  $('nfl-chart').replaceChildren();
  for(const [type,label] of Object.entries(LABELS)){
   const count=selected.filter(r=>r.decision===type).length,share=result.decisions?(100*count/result.decisions).toFixed(1):'—';
   const row=document.createElement('button');row.type='button';row.className=`decision-row${decision===type?' is-selected':''}`;row.dataset.decision=type;
   row.setAttribute('aria-pressed',String(decision===type));
   row.title=`${label}: ${count.toLocaleString()} of ${result.decisions.toLocaleString()} classified decisions${result.decisions?` (${share}%)`:''}. Select to list these plays.`;
   row.setAttribute('aria-label',row.title);
   const name=document.createElement('span');name.textContent=label;
   const track=document.createElement('div');track.className='bar-track';const bar=document.createElement('div');bar.className=`bar ${type}`;bar.style.width=`${result.decisions?100*count/result.decisions:0}%`;track.append(bar);
   const number=document.createElement('strong');number.textContent=`${count.toLocaleString()} (${share}${result.decisions?'%':''})`;
   row.append(name,track,number);
   row.addEventListener('click',()=>{
    decision=decision===type?null:type;page=1;if(decision)$('nfl-drill').open=true;render({focusDecision:type});
    announce(decision?`${LABELS[decision]} selected: ${selected.filter(r=>r.decision===decision).length} plays listed below. Headline rates still use all ${result.decisions} classified decisions.`:'Decision selection cleared.');
   });
   $('nfl-chart').append(row);if(active===type)row.focus({preventScroll:true});
  }
  // The drill-down is a separate population from the headline rates above.
  const list=decision?selected.filter(r=>r.decision===decision):selected;
  const pages=Math.max(1,Math.ceil(list.length/PAGE));page=Math.min(Math.max(1,page),pages);
  const start=(page-1)*PAGE,shown=list.slice(start,start+PAGE);
  $('nfl-plays').replaceChildren();
  shown.forEach(r=>{const row=document.createElement('tr');for(const text of [`${r.game_id} / ${r.play_id}`,`${r.yards_to_go} to go · ${r.yardline_100} from goal`,r.decision.replace('_',' '),r.decision==='go'?(r.converted?'Converted':'Failed'):'Kick decision',r.description]){const td=document.createElement('td');td.textContent=text;row.append(td);}$('nfl-plays').append(row);});
  $('nfl-drill-note').textContent=list.length
   ?`Showing ${start+1}–${start+shown.length} of ${list.length.toLocaleString()} matching plays${decision?` (${LABELS[decision]} only)`:''}. Headline rates above use all ${result.decisions.toLocaleString()} classified decisions in these filters${decision?', not just the selected decision':''}.`
   :`No ${decision?LABELS[decision].toLowerCase()+' ':''}plays match these filters.`;
  $('nfl-prev').setAttribute('aria-disabled',String(page<=1));$('nfl-next').setAttribute('aria-disabled',String(page>=pages));
  $('nfl-clear').setAttribute('aria-disabled',String(!decision));
  syncUrl();
 }
 for(const id of ['nfl-distance','nfl-territory','nfl-season'])$(id).onchange=()=>{page=1;render();};
 $('nfl-prev').onclick=()=>{if($('nfl-prev').getAttribute('aria-disabled')!=='true'){page-=1;render();}};
 $('nfl-next').onclick=()=>{if($('nfl-next').getAttribute('aria-disabled')!=='true'){page+=1;render();}};
 $('nfl-clear').onclick=()=>{if(decision){decision=null;page=1;render();announce('Decision selection cleared.');}};
 $('nfl-reset').onclick=()=>{$('nfl-season').value='all';$('nfl-distance').value='1,99';$('nfl-territory').value='all';decision=null;page=1;render();announce('Filters and selection reset.');};
 $('nfl-share').onclick=()=>copyLink($('nfl-share'));
 function fromUrl(){
  const q=getParams(),pick=(id,key,fallback)=>{const v=q.get(key);$(id).value=v&&[...$(id).options].some(o=>o.value===v)?v:fallback;};
  pick('nfl-season','season','all');pick('nfl-distance','dist','1,99');pick('nfl-territory','terr','all');
  decision=Object.hasOwn(LABELS,q.get('dec'))?q.get('dec'):null;const n=parseInt(q.get('page'),10);page=Number.isInteger(n)&&n>0?n:1;
  if(decision)$('nfl-drill').open=true;
 }
 addEventListener('popstate',()=>{fromUrl();render();});
 fromUrl();render();
}catch(error){$('nfl-status').textContent=error.message+' Please reload the page to try again.';}
