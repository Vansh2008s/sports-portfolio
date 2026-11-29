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
  const X0=56,X1=620,Y0=24,Y1=272,fx=balls=>X0+balls/120*(X1-X0),fy=p=>Y1-p*(Y1-Y0),font='font-family';
  const svg=el('svg',{viewBox:'0 0 640 320',role:'img','aria-label':`Win probability for ${match.batting_team}; selected state ${state.overs_display} overs, ${(state.probability*100).toFixed(1)} percent`});
  svg.style.fontFamily='"Segoe UI",system-ui,-apple-system,Arial,sans-serif';
  for(const p of [0,.25,.5,.75,1]){const y=fy(p);svg.append(el('line',{x1:X0,y1:y,x2:X1,y2:y,stroke:'#e6e8ea'}),el('text',{x:X0-8,y:y+4,'text-anchor':'end','font-size':12,fill:'#57606a'},`${p*100}%`));}
  for(const over of [0,5,10,15,20])svg.append(el('text',{x:fx(over*6),y:Y1+20,'text-anchor':over===20?'end':over===0?'start':'middle','font-size':12,fill:'#57606a'},`${over} ov`));
  svg.append(el('text',{x:X0,y:Y1+42,'font-size':12,fill:'#57606a'},'Overs bowled'),el('text',{x:X0,y:12,'font-size':12,fill:'#57606a'},'Estimated chase-win probability'));
  const baseline=fy(data.summary.baseline_probability);svg.append(el('line',{x1:X0,y1:baseline,x2:X1,y2:baseline,stroke:'#3f5f9e','stroke-dasharray':'6 5'}),el('text',{x:X1,y:baseline-6,'text-anchor':'end','font-size':12,fill:'#3f5f9e'},`Constant baseline ${(100*data.summary.baseline_probability).toFixed(1)}%`));
  const points=match.states.map(s=>`${fx(s.balls_bowled)},${fy(s.probability)}`).join(' ');
  svg.append(el('polyline',{points,fill:'none',stroke:'#0f766e','stroke-width':2.5}));
  match.states.forEach(s=>{const point=el('circle',{cx:fx(s.balls_bowled),cy:fy(s.probability),r:3,fill:'#0f766e'});point.append(el('title',{},`${s.overs_display} overs: ${s.runs}/${s.wickets}, ${(s.probability*100).toFixed(1)}%`));svg.append(point);});
  const x=fx(state.balls_bowled),y=fy(state.probability);
  svg.append(el('line',{x1:x,y1:Y0,x2:x,y2:Y1,stroke:'#b4541f','stroke-dasharray':'4 4'}),el('circle',{cx:x,cy:y,r:6,fill:'#b4541f',stroke:'#fff','stroke-width':2}));
  $('chase-plot').replaceChildren(svg);
 }
 $('chase-match').onchange=()=>{$('chase-over').value=0;render();};$('chase-over').oninput=render;
 $('chase-prev').onclick=()=>{$('chase-over').value=Number($('chase-over').value)-1;render();};$('chase-next').onclick=()=>{$('chase-over').value=Number($('chase-over').value)+1;render();};render();
}catch(error){$('chase-live').textContent=error.message+' Please reload the page to try again.';}
