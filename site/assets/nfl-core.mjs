export function selectPlays(rows,low=1,high=99,territory='all',season='all'){
  return rows.filter(r=>r.yards_to_go>=low&&r.yards_to_go<=high&&(season==='all'||String(r.season)===season)&&
    (territory==='all'||territory==='own'&&r.yardline_100>50||territory==='opponent'&&r.yardline_100>20&&r.yardline_100<=50||territory==='redzone'&&r.yardline_100<=20));
}
export function summarize(rows){
  const attempts=rows.filter(r=>r.decision==='go'),conversions=attempts.reduce((n,r)=>n+r.converted,0);
  return {decisions:rows.length,attempts:attempts.length,conversions,go_rate:rows.length?attempts.length/rows.length:null,conversion_rate:attempts.length?conversions/attempts.length:null};
}
