import {$, esc, enhanceFigure, enhanceTables, getParams, setParams, copyLink, makeExpandable} from './chart-kit.mjs';
const fmt=x=>x===null?'—':Number(x).toFixed(2);
const PANELS=[['open','Open play'],['set','Set piece']];
const SLUG={'Open play':'open','Set piece':'set','Penalty':'penalty','Other':'other'};
let requestId=0;
try{
 const response=await fetch('assets/data/soccer.json'+new URL(import.meta.url).search);if(!response.ok)throw new Error('Could not load local soccer results.');const data=await response.json();
 $('soccer-team').replaceChildren(...data.teams.map(team=>{const option=document.createElement('option');option.value=team.team;option.textContent=team.team.replace(" Women's",'');return option;}));
 const fallback="Spain Women's";
 const known=name=>data.teams.some(t=>t.team===name);
 $('soccer-team').value=known(getParams().get('team'))?getParams().get('team'):fallback;

 async function loadSvg(url,variant,uid){
  const res=await fetch(url);if(!res.ok)throw new Error('map');
  let text=await res.text();text=text.slice(text.indexOf('<svg'));
  text=text.replace('id="title"',`id="${uid}-${variant}-t"`).replace('id="desc"',`id="${uid}-${variant}-d"`).replace('aria-labelledby="title desc"',`aria-labelledby="${uid}-${variant}-t ${uid}-${variant}-d"`).replace('<svg ','<svg class="chart-svg" focusable="false" ');
  return text;
 }
 function markData(team,desktopSvg){
  const doc=new DOMParser().parseFromString(desktopSvg,'image/svg+xml');
  const count=(id,goal)=>doc.querySelectorAll(`[data-mark="${id}"]${goal?'[data-goal="1"]':''}`).length;
  const splits=Object.fromEntries(data.splits.filter(s=>s.team===team.team).map(s=>[s.category,s]));
  const marks={};
  for(const [key,name] of PANELS){
   const s=splits[name];if(!s)continue;
   const base=`soc-${key}`;
   const grid=[['Team',esc(team.team.replace(" Women's",''))],['Category',name],['Shots',`${s.shots} (${s.goals_from_shots} goals recorded as shots)`],['Provider xG',`${fmt(s.xg)} total · ${s.xg_per_shot===null?'—':s.xg_per_shot.toFixed(3)} per shot`],['Inside the penalty area',`${s.inside_box_shots} of ${s.shots}`],['Linked key passes',`${s.linked_key_pass_shots} of ${s.shots} (crosses ${s.cross_shots} · cut-backs ${s.cut_back_shots} · other ${s.other_linked_pass_shots})`]];
   const dl=g=>`<dl class="detail-grid">${g.map(([k,v])=>`<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl>`;
   marks[base]={label:`${name} panel`,tip:`${name}: ${s.shots} shots · ${fmt(s.xg)} xG · ${s.inside_box_shots} inside the box`,html:`<h3>${name} · category summary</h3>${dl(grid)}<p class="fine">Attacking direction is to the right. Dark outlines mark goals. Penalties and “Other” shots are excluded from these maps and reported separately. Individual shot values are not published; select the inside/outside groups for location counts.</p>`,rows:[base]};
   for(const [g,gname] of [['in','inside the penalty area'],['out','outside the penalty area']]){
    const id=`${base}-${g}`,n=count(id),goals=count(id,true);
    marks[id]={label:`${name}, ${gname}`,tip:`${name}, ${gname}: ${n} shots, ${goals} goals`,html:`<h3>${name} · shots ${gname}</h3>${dl([['Shots',`${n} of ${s.shots}`],['Goals (dark outline)',goals],['Category xG',`${fmt(s.xg)} across all ${s.shots} shots (not split by location)`]])}<p class="fine">A location group of plotted shots, derived from the map geometry; not a list of individual shots, players or match times. Penalty area = x ≥ 102 and y 18–62 on the 120×80 provider pitch.</p>`,rows:[base]};
   }
  }
  return marks;
 }
 function figureHtml(team,name,marks,mobileSvg,desktopSvg){
  const payload=JSON.stringify({marks,empty:'Nothing selected. Choose a pitch panel or a group of shots to see its summary here.'}).replace(/</g,'\\u003c');
  return `<figure class="ichart" data-ichart="soc" data-custom><p class="ichart-help"><strong>How to use:</strong> click or tap a pitch to see that category’s summary, or a shot marker to inspect its location group (inside or outside the penalty area). Attack direction is to the right; a dark outline marks a goal; penalties are excluded from the maps. Hover or focus previews.</p><div class="ichart-toolbar" role="toolbar" aria-label="Figure tools"><span class="spacer"></span><button type="button" data-act="clear">Clear selection</button><button type="button" data-act="expand" aria-expanded="false">Larger view</button><button type="button" data-act="share">Copy link to this view</button></div><div class="ichart-stage" tabindex="0" role="group" aria-label="${esc(name)}: annotated open-play and set-piece shot maps. Arrow keys move between marks, Enter selects, Escape clears."><div class="v-desktop">${desktopSvg}</div><div class="v-mobile">${mobileSvg}</div></div><div class="ichart-detail"></div><figcaption>StatsBomb coordinates, full pitch; attack right. Circle area increases with provider xG and dark outlines mark goals. Maps show non-penalty passages. Set pieces here include possession passages originating in corners, free kicks and throw-ins, not just immediate restart shots.</figcaption><script type="application/json" class="ichart-data">${payload}</script></figure>`;
 }
 async function render({restore=false}={}){
  const team=data.teams.find(t=>t.team===$('soccer-team').value),name=team.team.replace(" Women's",''),mine=++requestId;
  $('soccer-team-summary').textContent=`${name}: ${team.shots} shots · ${team.matches} matches · ${team.nominal_minutes} nominal minutes · ${fmt(team.shots_per_90)} shots per 90 · ${fmt(team.xg)} provider xG`;
  $('soccer-caption').textContent=`${name}: where and how shots were created`;
  $('soccer-splits').replaceChildren();
  data.splits.filter(s=>s.team===team.team).forEach(s=>{const tr=document.createElement('tr');tr.dataset.row=`soc-${SLUG[s.category]}`;for(const value of [s.category,s.shots,fmt(s.xg),s.xg_per_shot===null?'—':s.xg_per_shot.toFixed(3),`${s.inside_box_shots}/${s.shots}`,`${s.linked_key_pass_shots}/${s.shots}`,`${s.cross_shots} / ${s.cut_back_shots}`]){const td=document.createElement('td');td.textContent=value;tr.append(td);}$('soccer-splits').append(tr);});
  setParams({team:team.team===fallback?null:team.team,...(restore?{}:{sel_soc:null})});   // a team change never keeps a stale selection
  try{
   const [desktop,mobile]=await Promise.all([loadSvg(`assets/soccer-${team.map_slug}.svg?v=${team.map_version}`,'desktop','soc'),loadSvg(`assets/soccer-${team.map_slug}-mobile.svg?v=${team.mobile_map_version}`,'mobile','soc')]);
   if(mine!==requestId)return;   // a newer team was chosen while loading
   const holder=$('soccer-figure');holder.innerHTML=figureHtml(team,name,markData(team,desktop),mobile,desktop);
   const fig=holder.querySelector('figure');
   enhanceFigure(fig);
  }catch(error){
   // keep the static image figure if the interactive layer cannot load
   const img=$('soccer-map');if(img){img.src=`assets/soccer-${team.map_slug}.svg?v=${team.map_version}`;$('soccer-mobile').srcset=`assets/soccer-${team.map_slug}-mobile.svg?v=${team.mobile_map_version}`;img.alt=`${name}: annotated open-play and set-piece shot maps, attacking right`;}
  }
 }
 const wrap=document.createElement('div');wrap.className='table-scroll';wrap.tabIndex=0;
 const table=document.createElement('table'),caption=document.createElement('caption');caption.textContent='All 32 teams · nominal-minute adjusted exposure';table.append(caption);
 const head=document.createElement('thead'),hr=document.createElement('tr');for(const label of ['Team','Matches','Shots','Shots / 90','xG / 90','Inside box']){const th=document.createElement('th');th.scope='col';th.textContent=label;hr.append(th);}head.append(hr);table.append(head);
 const tbody=document.createElement('tbody');data.teams.forEach(t=>{const row=document.createElement('tr');for(const text of [t.team.replace(" Women's",''),t.matches,t.shots,fmt(t.shots_per_90),fmt(t.xg_per_90),`${t.inside_box_shots}/${t.shots}`]){const td=document.createElement('td');td.textContent=text;row.append(td);}tbody.append(row);});table.append(tbody);wrap.append(table);$('soccer-all-table').append(wrap);
 enhanceTables($('soccer-all-table'));
 $('soccer-team').onchange=()=>render();
 addEventListener('popstate',()=>{const t=getParams().get('team');$('soccer-team').value=known(t)?t:fallback;render({restore:true});});
 render({restore:true});
}catch(error){$('soccer-team-summary').textContent=error.message+' Please reload the page to try again.';}
