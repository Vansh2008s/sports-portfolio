const buttons=[...document.querySelectorAll('[data-filter]')],cards=[...document.querySelectorAll('.all-work .work-card')];
buttons.forEach(button=>button.onclick=()=>{
  const category=button.dataset.filter;
  buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  cards.forEach(card=>card.hidden=category!=='all'&&card.dataset.category!==category);
  document.getElementById('project-count').textContent=category==='all'?`${cards.length-1} projects and 1 published work sample`:`${cards.filter(c=>!c.hidden).length} ${category.toLowerCase()} projects / work samples`;
});
