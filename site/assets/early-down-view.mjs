import {summarize} from './early-down-core.mjs';
import {$, announce, getParams, setParams, copyLink, controllers} from './chart-kit.mjs';
const percent=x=>x===null?'—':`${(100*x).toFixed(1)}%`;
const fixed=(x,n=2)=>x===null?'—':x.toFixed(n);
let barChoice=null;   // 'baltimore' | 'rest' | null: inspected bar in the explorer
try{
 const response=await fetch('assets/data/nfl-early-downs.json'+new URL(import.meta.url).search);
 if(!response.ok)throw new Error('Could not load the comparison.');
 const data=await response.json();
 const keys=Object.keys(data.labels);
 const current=()=>Object.fromEntries(keys.map(k=>[k,$(`early-${k}`).value]));
 function describe(filters){
  const parts=keys.map(k=>filters[k]==='all'?null:data.labels[k][filters[k]]).filter(Boolean);
  return parts.length?parts.join(' · '):'All early-down situations';
 }
 function detail(r,filters){
  const box=$('early-detail');
  if(!barChoice){box.innerHTML='<p class="detail-empty">Select a bar to see its sample and the weighted comparison for the current filters.</p>';return;}
  const situation=describe(filters);
  if(!r.matched){box.textContent='No supported Baltimore plays match these filters. No rate is estimated.';return;}
  const small=r.small_sample?' <strong class="warn">Small sample: fewer than 50 Baltimore plays.</strong>':'';
  box.innerHTML=barChoice==='baltimore'
   ?`<div class="detail-body"><h3>Baltimore</h3><dl class="detail-grid"><div><dt>Situation</dt><dd>${situation}</dd></div><div><dt>Designed runs</dt><dd>${r.runs} of ${r.matched} supported plays (${percent(r.run_rate)})</dd></div><div><dt>Excluded</dt><dd>${r.unmatched} of ${r.eligible} eligible plays lack comparator support</dd></div></dl>${small}</div>`
   :`<div class="detail-body"><h3>Rest of league, reweighted</h3><dl class="detail-grid"><div><dt>Situation</dt><dd>${situation}</dd></div><div><dt>Expected designed-run share</dt><dd>${percent(r.expected_run_rate)} at Baltimore’s situation mix</dd></div><div><dt>Comparator plays</dt><dd>${r.rest_plays.toLocaleString()} in the same cells (cells need at least 20)</dd></div><div><dt>Gap</dt><dd>${(100*r.gap).toFixed(1)} percentage points vs Baltimore</dd></div></dl>${small}</div>`;
 }
 function render({focusBar=null}={}){
  const filters=current();
  const r=summarize(data.cells,filters);
  $('early-status').textContent=r.matched?`${r.matched} of ${r.eligible} Baltimore plays matched; ${r.unmatched} outside support. ${r.rest_plays.toLocaleString()} comparator plays in the same cells. ${r.small_sample?'Small sample: fewer than 50 Baltimore plays.':'These are observed tendencies, not an optimal policy.'}`:'No supported Baltimore plays match these filters. No rate is estimated.';
  const active=focusBar||document.activeElement?.dataset?.bar;
  $('early-bars').replaceChildren();
  for(const [key,label,color,id] of [['run_rate','Baltimore','go','baltimore'],['expected_run_rate','Rest, reweighted','punt','rest']]){
   const row=document.createElement('button');row.type='button';row.className=`early-row${barChoice===id?' is-selected':''}`;row.dataset.bar=id;row.setAttribute('aria-pressed',String(barChoice===id));
   row.title=`${label}: ${percent(r[key])} designed-run share. Select to inspect.`;
   const name=document.createElement('span');name.textContent=label;
   const track=document.createElement('div');track.className='bar-track';
   const bar=document.createElement('div');bar.className=`bar ${color}`;bar.style.width=`${r[key]===null?0:100*r[key]}%`;track.append(bar);
   const value=document.createElement('strong');value.textContent=percent(r[key]);
   row.append(name,track,value);
   row.addEventListener('click',()=>{barChoice=barChoice===id?null:id;render({focusBar:id});announce(barChoice?`${label} selected: ${percent(r[key])}.`:'Bar selection cleared.');});
   $('early-bars').append(row);if(active===id)row.focus({preventScroll:true});
  }
  detail(r,filters);
  $('early-complement').textContent=r.matched?`Dropback shares: Baltimore ${percent(1-r.run_rate)}; comparator ${percent(1-r.expected_run_rate)}. Designed-run gap: ${(100*r.gap).toFixed(1)} percentage points.`:'';
  $('early-outcomes').replaceChildren();
  for(const v of r.outcomes){
   const row=document.createElement('tr');
   for(const text of [v.kind==='run'?'Designed run':'Dropback',`${v.n}${v.small_sample?' *':''}`,v.excluded,fixed(v.yards),fixed(v.rest_yards),fixed(v.epa,3),fixed(v.rest_epa,3),percent(v.success),percent(v.rest_success)]){
    const td=document.createElement('td');td.textContent=text;row.append(td);
   }
   $('early-outcomes').append(row);
  }
  // keep the overview figure's selection consistent with the explorer's down filter
  const onlyDown=filters.down!=='all'&&keys.every(k=>k==='down'||filters[k]==='all');
  controllers.ed?.sync(onlyDown?`ed-${filters.down}`:null);
  setParams(Object.fromEntries(keys.map(k=>[`e_${k}`,filters[k]==='all'?null:filters[k]]).concat([['e_bar',barChoice]])));
 }
 for(const k of keys)$(`early-${k}`).addEventListener('change',()=>render());
 $('early-reset').addEventListener('click',()=>{for(const k of keys)$(`early-${k}`).value='all';barChoice=null;render();announce('Filters and selection reset.');});
 $('early-share')?.addEventListener('click',()=>copyLink($('early-share')));
 // a selection in the overview figure sets the matching explorer filter (reusing the same calculation)
 document.addEventListener('ichart:select',event=>{
  if(event.detail.chart!=='ed')return;
  const down=event.detail.sync?.down;
  if(down&&$('early-down').value!==down){for(const k of keys)$(`early-${k}`).value=k==='down'?down:'all';render();}
  else if(!event.detail.id&&$('early-down').value!=='all'&&!event.detail.fromExplorer){$('early-down').value='all';render();}
 });
 function fromUrl(){
  const q=getParams();
  for(const k of keys){const v=q.get(`e_${k}`);$(`early-${k}`).value=v&&[...$(`early-${k}`).options].some(o=>o.value===v)?v:'all';}
  const bar=q.get('e_bar');barChoice=bar==='baltimore'||bar==='rest'?bar:null;
 }
 addEventListener('popstate',()=>{fromUrl();render();});
 fromUrl();render();
}catch(error){$('early-status').textContent=error.message+' Please reload to try again. The season overview above remains available.';}
