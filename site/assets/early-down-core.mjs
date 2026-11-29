// State-standardized, descriptive summaries of preaggregated cells only.
export function summarize(cells,filters={}){
 const chosen=cells.filter(c=>Object.entries(filters).every(([k,v])=>v==='all'||c[k]===v));
 const eligible=chosen.reduce((n,c)=>n+c.team.n,0),matched=chosen.filter(c=>c.rest.n>=20);
 const total=(fn)=>matched.reduce((n,c)=>n+fn(c),0);
 const n=total(c=>c.team.n),runs=total(c=>c.team.run),expected=total(c=>c.team.n*c.rest.run/c.rest.n);
 const result={eligible,matched:n,unmatched:eligible-n,runs,rest_plays:total(c=>c.team.n?c.rest.n:0),run_rate:n?runs/n:null,expected_run_rate:n?expected/n:null,gap:n?(runs-expected)/n:null,small_sample:n<50,outcomes:[]};
 for(const kind of ['run','dropback']){
  const supported=matched.filter(c=>c.rest[`${kind}_result_n`]>=10);
  const count=supported.reduce((v,c)=>v+c.team[`${kind}_result_n`],0);
  const row={kind,n:count,excluded:total(c=>c.team[kind])-count};
  for(const metric of ['yards','epa','success']){
   row[metric]=count?supported.reduce((v,c)=>v+c.team[`${kind}_${metric}`],0)/count:null;
   row[`rest_${metric}`]=count?supported.reduce((v,c)=>v+c.team[`${kind}_result_n`]*c.rest[`${kind}_${metric}`]/c.rest[`${kind}_result_n`],0)/count:null;
  }
  row.small_sample=count<50;result.outcomes.push(row);
 }
 return result;
}
