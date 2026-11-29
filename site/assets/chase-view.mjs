const $=id=>document.getElementById(id), ns='http://www.w3.org/2000/svg';
function el(tag,attrs={},text=''){const node=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>node.setAttribute(k,v));node.textContent=text;return node;}
try{
 const response=await fetch('assets/data/chase.json'+new URL(import.meta.url).search);if(!response.ok)throw new Error('Could not load the local chase results.');
 const data=await response.json();
 data.matches.sort((a,b)=>a.date.localeCompare(b.date)||a.id.localeCompare(b.id));
 $('chase-match').replaceChildren(...data.matches.map((m,i)=>{const o=document.createElement('option');o.value=i;o.textContent=`${m.date} · ${m.batting_team} v ${m.bowling_team}`;return o;}));
 function render(){
  const match=data.matches[Number($('chase-match').value)||0],index=Math.min(Number($('chase-over').value),match.states.length-1),state=match.states[index];
  $('chase-over').max=match.states.length-1;$('chase-over').value=index;
  $('chase-teams').textContent=match.batting_team;
  $('chase-score').textContent=`${state.runs}/${state.wickets} · ${state.overs_display} overs`;
  $('chase-state').textContent=`Target ${match.target} · ${state.runs_needed} needed · ${state.balls_remaining} legal balls left · ${state.wickets_in_hand} wickets in hand`;
  $('chase-prob').textContent=`${(100*state.probability).toFixed(1)}%`;
  $('chase-outcome').textContent=`Match ${match.id} · ${match.date} · Actual outcome: ${match.won?'chase won':'chase lost'} · Held out from training`;
  $('chase-live').textContent=state.terminal?'Final recorded state: result known; excluded from evaluation.':`Snapshot ${index+1} of ${match.states.length} · baseline ${(100*data.summary.baseline_probability).toFixed(1)}%`;
  $('chase-prev').disabled=index===0;$('chase-next').disabled=index===match.states.length-1;
  const svg=el('svg',{viewBox:'0 0 400 300',role:'img','aria-label':`Win probability for ${match.batting_team}; selected state ${state.overs_display} overs, ${(state.probability*100).toFixed(1)} percent`});
  for(const p of [0,.25,.5,.75,1]){const y=250-p*210;svg.append(el('line',{x1:50,y1:y,x2:380,y2:y,stroke:'#d9e4e7'}),el('text',{x:42,y:y+5,'text-anchor':'end','font-size':20,fill:'#536875'},`${p*100}%`));}
  for(const over of [0,5,10,15,20])svg.append(el('text',{x:50+over/20*330,y:280,'text-anchor':over===20?'end':'middle','font-size':20,fill:'#536875'},`${over} ov`));
  const baseline=250-data.summary.baseline_probability*210;svg.append(el('line',{x1:50,y1:baseline,x2:380,y2:baseline,stroke:'#8d6a49','stroke-dasharray':'6 5'}));
  const points=match.states.map(s=>`${50+s.balls_bowled/120*330},${250-s.probability*210}`).join(' ');
  svg.append(el('polyline',{points,fill:'none',stroke:'#08766c','stroke-width':3}));
  match.states.forEach(s=>{const point=el('circle',{cx:50+s.balls_bowled/120*330,cy:250-s.probability*210,r:3,fill:'#08766c'});point.append(el('title',{},`${s.overs_display} overs: ${s.runs}/${s.wickets}, ${(s.probability*100).toFixed(1)}%`));svg.append(point);});
  const x=50+state.balls_bowled/120*330,y=250-state.probability*210;
  svg.append(el('line',{x1:x,y1:40,x2:x,y2:250,stroke:'#ad4723','stroke-dasharray':'4 4'}),el('circle',{cx:x,cy:y,r:7,fill:'#ad4723',stroke:'#fff','stroke-width':2}));
  $('chase-plot').replaceChildren(svg);
 }
 $('chase-match').onchange=()=>{$('chase-over').value=0;render();};$('chase-over').oninput=render;
 $('chase-prev').onclick=()=>{$('chase-over').value=Number($('chase-over').value)-1;render();};$('chase-next').onclick=()=>{$('chase-over').value=Number($('chase-over').value)+1;render();};render();
}catch(error){$('chase-live').textContent=error.message+' Start python preview.py; interactive pages require a local HTTP preview.';}
