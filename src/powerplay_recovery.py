"""First-innings overs 7–10 after powerplay wickets: Women's T20 WC 2024."""
from collections import Counter
import json
import statistics
import zipfile
from html import escape
from .cricket import deliveries, totals
from .project_sources import ROOT, verify
from .pipeline import write_csv, write_json
from .sports_common import read_json
from .charts import SVG, INK, MUTED, TEAL, ORANGE, slug


def matches():
    with zipfile.ZipFile(verify('data/expansion/raw/icc_womens_t20_world_cup_json.zip')) as archive:
        for name in sorted(archive.namelist()):
            if not name.endswith('.json'): continue
            match=json.loads(archive.read(name))
            if (match['info']['event']['name']=="ICC Women's T20 World Cup"
                    and '2024-10-03'<=str(match['info']['dates'][0])<='2024-10-20'):
                yield name[:-5],match


def innings_row(mid,match):
    info=match['info'];innings=match['innings'][0]
    assert info['balls_per_over']==6 and info['overs']==20 and info['team_type']=='international'
    assert info['gender']=='female' and not innings.get('super_over')
    rows=deliveries(mid,{'info':info,'innings':[innings]})
    pp=totals([r for r in rows if r['over_zero_based']<6])
    recovery=totals([r for r in rows if 6<=r['over_zero_based']<10])
    later=totals([r for r in rows if r['over_zero_based']>=10]);full=totals(rows)
    for key in ('team_runs','team_wickets','legal_balls'):
        assert pp[key]+recovery[key]+later[key]==full[key]
    assert sum(d['runs']['total'] for o in innings['overs'] for d in o['deliveries'])==full['team_runs']
    reason='' if pp['legal_balls']==36 and recovery['legal_balls']==24 else 'incomplete six-over powerplay or four-over recovery window'
    return {'match_id':mid,'date':str(info['dates'][0]),'batting_team':innings['team'],
            'opponent':next(t for t in info['teams'] if t!=innings['team']),
            'venue':info['city'],'stage':info['event'].get('stage','Group'),
            'match_number':info['event'].get('match_number',''),
            'powerplay_runs':pp['team_runs'],'powerplay_wickets':pp['team_wickets'],'powerplay_balls':pp['legal_balls'],
            'recovery_runs':recovery['team_runs'],'recovery_wickets':recovery['team_wickets'],'recovery_balls':recovery['legal_balls'],
            'innings_runs':full['team_runs'],'innings_wickets':full['team_wickets'],
            'bucket':str(min(pp['team_wickets'],3)),'eligible':not reason,'exclusion':reason}


def analyze():
    records=list(matches());assert len(records)==23
    info=[m['info'] for mid,m in records]
    assert len({mid for mid,m in records})==23
    assert set(i['event'].get('match_number') for i in info if 'match_number' in i['event'])==set(range(1,21))
    appearances=Counter(t for i in info if 'match_number' in i['event'] for t in i['teams'])
    assert len(appearances)==10 and set(appearances.values())=={4}
    assert Counter(i['event'].get('stage') for i in info if 'stage' in i['event'])=={'Semi Final':2,'Final':1}
    rows=[innings_row(mid,m) for mid,m in records]
    expected=read_json(ROOT/'data/expansion/reference/powerplay-expected.json')['final']
    final=next(r for r in rows if r['match_id']==expected['match_id'])
    for key in ('date','batting_team','powerplay_runs','powerplay_wickets','innings_runs','innings_wickets'):
        assert final[key]==expected[key],key
    assert final['powerplay_runs']+final['recovery_runs']==expected['ten_over_runs']
    assert final['powerplay_wickets']+final['recovery_wickets']==expected['ten_over_wickets']
    groups=[]
    for bucket in ('0','1','2','3'):
        sample=[r for r in rows if r['eligible'] and r['bucket']==bucket]
        if not sample:continue
        runs=[r['recovery_runs'] for r in sample]
        groups.append({'bucket':bucket,'label':'3+' if bucket=='3' else bucket,'innings':len(sample),
                       'teams':len({r['batting_team'] for r in sample}),'mean_runs':statistics.mean(runs),
                       'median_runs':statistics.median(runs),'min_runs':min(runs),'max_runs':max(runs),
                       'mean_wickets':statistics.mean(r['recovery_wickets'] for r in sample),
                       'legal_balls':sum(r['recovery_balls'] for r in sample),'small_sample':len(sample)<5})
    return {'status':'verified','tournament':"ICC Women's T20 World Cup 2024",'expected_matches':23,
            'available_matches':len(rows),'teams':10,'eligible_innings':sum(r['eligible'] for r in rows),
            'exclusions':[r for r in rows if not r['eligible']],'groups':groups,'matches':rows,'verified_final':final}


def chart(data,path,mobile=False):
    width,height=(400,620) if mobile else (940,540)
    s=SVG(width,height,'Overs 7–10 after powerplay wickets: every first innings',
          'Each dot is one innings from the fully covered 2024 Women’s T20 World Cup. Orange bars show group means and gray lines show observed ranges. The three-plus group contains one innings.')
    left,right,top,bottom=50,width-30,105,425 if mobile else 385
    for runs in (0,10,20,30,40):
        y=bottom-runs/40*(bottom-top)
        s.line(left,y,right,y);s.text(left-10,y+5,runs,16,MUTED,anchor='end')
    s.text(left,85,'Runs scored in overs 7–10 (24 legal balls)',15,MUTED)
    for i,g in enumerate(data['groups']):
        x=left+(i+.5)*(right-left)/4
        def y(value):return bottom-value/40*(bottom-top)
        s.line(x,y(g['min_runs']),x,y(g['max_runs']),'#7c8791')
        records=[r for r in data['matches'] if r['eligible'] and r['bucket']==g['bucket']]
        for j,r in enumerate(records):
            jitter=0 if len(records)==1 else (j/(len(records)-1)-.5)*(32 if mobile else 70)
            s.begin(slug('pp',r['match_id']),'pt');s.circle(x+jitter,y(r['recovery_runs']),5,TEAL)
            title=escape(f'{r["batting_team"]} v {r["opponent"]}, {r["date"]}: PP {r["powerplay_runs"]}/{r["powerplay_wickets"]}; overs 7–10 {r["recovery_runs"]} runs, {r["recovery_wickets"]} wickets')
            s.parts[-1]=s.parts[-1].replace('/>',f'><title>{title}</title></circle>');s.end()
        s.begin(slug('ppg',g['bucket']),'bar')
        s.parts.append(f'<rect x="{x-26}" y="{y(g["mean_runs"])-9}" width="52" height="18" fill="#000" fill-opacity="0"/><rect x="{x-40}" y="{bottom+12}" width="80" height="52" fill="#000" fill-opacity="0"/>')
        s.line(x-15,y(g['mean_runs']),x+15,y(g['mean_runs']),ORANGE)
        s.text(x,bottom+31,g['label']+(' *' if g['small_sample'] else ''),18,weight=700,anchor='middle')
        s.text(x,bottom+56,f'n={g["innings"]}',16,MUTED,anchor='middle')
        s.end()
    s.text(width/2,bottom+87,'Wickets lost in overs 1–6',17,weight=700,anchor='middle')
    s.text(18,height-43,'Dots = innings · orange bar = mean · line = range',14,MUTED)
    s.text(18,height-17,'* One innings: no stable three-plus-wicket estimate.',14,MUTED)
    s.shift(48)
    s.save(path)


def run():
    data=analyze()
    write_json(ROOT/'results/sports/powerplay-recovery.json',data)
    write_csv(ROOT/'results/sports/powerplay-recovery-matches.csv',data['matches'])
    write_csv(ROOT/'results/sports/powerplay-recovery-groups.csv',data['groups'])
    for mobile in (False,True):chart(data,ROOT/f'site/assets/powerplay-recovery{"-mobile" if mobile else ""}.svg',mobile)
    print('VERIFIED powerplay recovery:',data['available_matches'],'matches;',[(g['label'],g['innings'],round(g['mean_runs'],1)) for g in data['groups']])
    return data


if __name__=='__main__':run()
