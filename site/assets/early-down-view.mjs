import {summarize} from './early-down-core.mjs';
const $=id=>document.getElementById(id);
const percent=x=>x===null?'—':`${(100*x).toFixed(1)}%`;
const fixed=(x,n=2)=>x===null?'—':x.toFixed(n);
try{
 const response=await fetch('assets/data/nfl-early-downs.json'+new URL(import.meta.url).search);
 if(!response.ok)throw new Error('Could not load the comparison.');
 const data=await response.json();
 function render(){
  const filters=Object.fromEntries(Object.keys(data.labels).map(k=>[k,$(`early-${k}`).value]));
  const r=summarize(data.cells,filters);
  $('early-status').textContent=r.matched?`${r.matched} of ${r.eligible} Baltimore plays matched; ${r.unmatched} outside support. ${r.rest_plays.toLocaleString()} comparator plays in the same cells. ${r.small_sample?'Small sample: fewer than 50 Baltimore plays.':'These are observed tendencies, not an optimal policy.'}`:'No supported Baltimore plays match these filters. No rate is estimated.';
  $('early-bars').replaceChildren();
  for(const [key,label,color] of [['run_rate','Baltimore','go'],['expected_run_rate','Rest, reweighted','punt']]){
   const row=document.createElement('div');row.className='early-row';
   const name=document.createElement('span');name.textContent=label;
   const track=document.createElement('div');track.className='bar-track';
   const bar=document.createElement('div');bar.className=`bar ${color}`;bar.style.width=`${r[key]===null?0:100*r[key]}%`;track.append(bar);
   const value=document.createElement('strong');value.textContent=percent(r[key]);
   row.append(name,track,value);$('early-bars').append(row);
  }
  $('early-complement').textContent=r.matched?`Dropback shares: Baltimore ${percent(1-r.run_rate)}; comparator ${percent(1-r.expected_run_rate)}. Designed-run gap: ${(100*r.gap).toFixed(1)} percentage points.`:'';
  $('early-outcomes').replaceChildren();
  for(const v of r.outcomes){
   const row=document.createElement('tr');
   for(const text of [v.kind==='run'?'Designed run':'Dropback',`${v.n}${v.small_sample?' *':''}`,v.excluded,fixed(v.yards),fixed(v.rest_yards),fixed(v.epa,3),fixed(v.rest_epa,3),percent(v.success),percent(v.rest_success)]){
    const td=document.createElement('td');td.textContent=text;row.append(td);
   }
   $('early-outcomes').append(row);
  }
 }
 for(const k of Object.keys(data.labels))$(`early-${k}`).addEventListener('change',render);
 $('early-reset').addEventListener('click',()=>{for(const k of Object.keys(data.labels))$(`early-${k}`).value='all';render();});
 render();
}catch(error){$('early-status').textContent=error.message+' Please reload to try again. The season overview above remains available.';}
