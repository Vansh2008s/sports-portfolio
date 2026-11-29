const $=id=>document.getElementById(id),fmt=x=>x===null?'—':Number(x).toFixed(2);
try{
 const response=await fetch('assets/data/soccer.json'+new URL(import.meta.url).search);if(!response.ok)throw new Error('Could not load local soccer results.');const data=await response.json();
 $('soccer-team').replaceChildren(...data.teams.map(team=>{const option=document.createElement('option');option.value=team.team;option.textContent=team.team.replace(" Women's",'');return option;}));$('soccer-team').value="Spain Women's";
 function render(){const team=data.teams.find(t=>t.team===$('soccer-team').value),name=team.team.replace(" Women's",'');
  $('soccer-map').src=`assets/soccer-${team.map_slug}.svg?v=${team.map_version}`;$('soccer-mobile').srcset=`assets/soccer-${team.map_slug}-mobile.svg?v=${team.mobile_map_version}`;$('soccer-map').alt=`${name}: annotated open-play and set-piece shot maps, attacking right`;
  $('soccer-team-summary').textContent=`${name}: ${team.shots} shots · ${team.matches} matches · ${team.nominal_minutes} nominal minutes · ${fmt(team.shots_per_90)} shots per 90 · ${fmt(team.xg)} provider xG`;
  $('soccer-caption').textContent=`${name}: where and how shots were created`;
  $('soccer-splits').replaceChildren();
  data.splits.filter(s=>s.team===team.team).forEach(s=>{const tr=document.createElement('tr');for(const value of [s.category,s.shots,fmt(s.xg),s.xg_per_shot===null?'—':s.xg_per_shot.toFixed(3),`${s.inside_box_shots}/${s.shots}`,`${s.linked_key_pass_shots}/${s.shots}`,`${s.cross_shots} / ${s.cut_back_shots}`]){const td=document.createElement('td');td.textContent=value;tr.append(td);}$('soccer-splits').append(tr);});
 }
 const wrap=document.createElement('div');wrap.className='table-scroll';wrap.tabIndex=0;
 const table=document.createElement('table'),caption=document.createElement('caption');caption.textContent='All 32 teams · nominal-minute adjusted exposure';table.append(caption);
 const head=document.createElement('thead'),hr=document.createElement('tr');for(const label of ['Team','Matches','Shots','Shots / 90','xG / 90','Inside box']){const th=document.createElement('th');th.scope='col';th.textContent=label;hr.append(th);}head.append(hr);table.append(head);
 const tbody=document.createElement('tbody');data.teams.forEach(t=>{const row=document.createElement('tr');for(const text of [t.team.replace(" Women's",''),t.matches,t.shots,fmt(t.shots_per_90),fmt(t.xg_per_90),`${t.inside_box_shots}/${t.shots}`]){const td=document.createElement('td');td.textContent=text;row.append(td);}tbody.append(row);});table.append(tbody);wrap.append(table);$('soccer-all-table').append(wrap);
 $('soccer-team').onchange=render;render();
}catch(error){$('soccer-team-summary').textContent=error.message+' Start python preview.py to use the local team selector.';}
