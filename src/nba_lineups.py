"""Boston five-player rotations: published ratings, independently checked timing."""
from collections import Counter, defaultdict
import csv
import gzip
import io
import tarfile
from .nba_shots import shots
from .project_sources import ROOT, verify
from .pipeline import write_csv, write_json
from .charts import SVG, INK, MUTED, TEAL, BLUE, slug


def group_key(ids):
    ids = tuple(sorted(ids, key=int))
    assert len(ids) == len(set(ids)) == 5 and all(int(p) > 0 for p in ids)
    return ids


def clock(value):
    minutes, seconds = value.split(':')
    return int(minutes)*60 + float(seconds)


def analyze():
    mapping={r['GAME_ID'].zfill(10):('home' if r['HTM']=='BOS' else 'away')
             for r in shots() if r['TEAM_NAME']=='Boston Celtics'}
    assert len(mapping)==82
    with verify('data/expansion/raw/lineups_2024.csv').open(newline='',encoding='utf-8') as f:
        published=[r for r in csv.DictReader(f) if r['team_abbreviation']=='BOS'
                   and r['season_type']=='regular-season' and r['per_mode']=='totals'
                   and r['measure_type']=='advanced']
    assert len(published)==75
    published.sort(key=lambda r:-float(r['min']))
    keys=[group_key(r['group_id'].strip('-').split('-')) for r in published]
    assert len(set(keys))==len(keys)
    lineup_events={}; signatures={}; duplicate_events=0
    observed=defaultdict(set); quarters=defaultdict(lambda:defaultdict(set)); event_games=set()
    with gzip.open(verify('data/expansion/raw/nba_lineups_2024.csv.gz'),'rt',newline='',encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['game_id'] not in mapping: continue
            assert r['season']=='2024'
            group=group_key([r[f'{mapping[r["game_id"]]}_player_{i}'] for i in range(1,6)])
            opponent=group_key([r[f'{"away" if mapping[r["game_id"]]=="home" else "home"}_player_{i}'] for i in range(1,6)])
            assert not set(group)&set(opponent)
            key=(r['game_id'],r['action_number'])
            signature=(r['period'],group,opponent)
            if key in signatures:
                assert signatures[key]==signature, f'Conflicting lineup event: {key}'
                duplicate_events+=1
                continue
            signatures[key]=signature
            lineup_events[key]=group;event_games.add(r['game_id'])
            observed[group].add(r['game_id']);quarters[group][int(r['period'])].add(r['game_id'])
    assert event_games==set(mapping)
    periods=defaultdict(list)
    with tarfile.open(verify('data/expansion/raw/nbastats_2023.tar.xz')) as archive:
        member=next(m for m in archive.getmembers() if m.isfile())
        for r in csv.DictReader(io.TextIOWrapper(archive.extractfile(member),encoding='utf-8')):
            game=r['GAME_ID'].zfill(10)
            if game in mapping: periods[(game,int(r['PERIOD']))].append(r)
    seconds=Counter(); by_quarter=defaultdict(Counter); intervals=[]; unresolved=[]; total=0
    for (game,period),events in periods.items():
        expected=720 if period<=4 else 300
        assert clock(events[0]['PCTIMESTRING'])==expected and clock(events[-1]['PCTIMESTRING'])==0
        total+=expected
        for prev,nxt in zip(events,events[1:]):
            duration=clock(prev['PCTIMESTRING'])-clock(nxt['PCTIMESTRING'])
            assert duration>=0, (game,period,prev['EVENTNUM'])
            if not duration: continue
            key=(game,prev['EVENTNUM'])
            if key not in lineup_events:
                unresolved.append({'game_id':game,'period':period,'event':prev['EVENTNUM'],'seconds':duration})
                continue
            group=lineup_events[key];seconds[group]+=duration;by_quarter[group][min(period,5)]+=duration
            intervals.append({'game_id':game,'period':period,'start_clock':prev['PCTIMESTRING'],
                              'end_clock':nxt['PCTIMESTRING'],'seconds':duration,'group_id':'-'.join(group)})
    assert total==3966*60 and sum(seconds.values())+sum(r['seconds'] for r in unresolved)==total
    top_keys=keys[:5]
    assert [k for k,_ in seconds.most_common(5)]==top_keys, 'Most-used order must agree with reconstructed timing'
    top=[]
    for rank,(r,key) in enumerate(zip(published[:5],top_keys),1):
        assert len(observed[key])==int(r['gp'])
        assert abs(float(r['net_rating'])-(float(r['off_rating'])-float(r['def_rating'])))<=.15
        top.append({'rank':rank,'group_id':'-'.join(key),'players':r['group_name'],
                    'games':int(r['gp']),'minutes':float(r['min']),'reconstructed_minutes':seconds[key]/60,
                    'minute_difference':seconds[key]/60-float(r['min']),'possessions':int(r['poss']),
                    'off_rating':float(r['off_rating']),'def_rating':float(r['def_rating']),
                    'net_rating':float(r['net_rating']),'small_sample':float(r['min'])<100 or int(r['poss'])<200,
                    'quarter_minutes':{str(q):by_quarter[key][q]/60 for q in range(1,6)},
                    'quarter_games':{str(q):len(quarters[key][q]) for q in range(1,6)}})
    return {'status':'verified','team':'Boston Celtics','season':'2023-24','games':82,'periods':len(periods),
            'team_minutes':3966,'allocated_minutes':sum(seconds.values())/60,'unresolved':unresolved,
            'lineup_event_rows':len(lineup_events),'identical_event_duplicates':duplicate_events,
            'observed_groups':len(observed),'published_groups':len(published),
            'published_group_minutes':sum(float(r['min']) for r in published),'top_lineups':top},intervals


def chart(data,path,mobile=False):
    width,height=(400,1050) if mobile else (940,680)
    s=SVG(width,height,'Boston’s five most-used lineups and quarter usage',
          'Bars split independently reconstructed playing time by quarter. The page table contains published minutes, possessions and observed ratings. This is not a causal lineup ranking.')
    colors=[TEAL,BLUE,'#b26726','#81709c','#9babb0']
    for q,color in enumerate(colors,1):
        x=18+(q-1)*(72 if mobile else 105)
        s.rect(x,80,12,12,color);s.text(x+18,92,'OT' if q==5 else f'Q{q}',16,MUTED)
    max_minutes=max(r['reconstructed_minutes'] for r in data['top_lineups'])
    for i,r in enumerate(data['top_lineups']):
        y=140+i*(166 if mobile else 92)
        names=r['players'].split(' - ')
        s.begin(slug('lu',r['group_id']),'bar')
        s.parts.append(f'<rect x="0" y="{y-22}" width="{width if mobile else 450}" height="{58 if mobile else 52}" fill="#000" fill-opacity="0"/>')
        s.text(18,y,' · '.join(names[:3]),15 if mobile else 17,weight=700)
        s.text(18,y+24,' · '.join(names[3:]),15 if mobile else 17,weight=700)
        s.end()
        start=18 if mobile else 460;bar_y=y+42 if mobile else y-15
        scale=(350 if mobile else 430)/max_minutes
        x=start
        for q,color in enumerate(colors,1):
            segment=r['quarter_minutes'][str(q)]*scale
            s.begin(slug('lu',r['group_id'],f'q{q}'),'bar');s.rect(x,bar_y,segment,24,color)
            if segment<14:s.parts.append(f'<rect x="{x+segment/2-7}" y="{bar_y}" width="14" height="24" fill="#000" fill-opacity="0"/>')
            s.end();x+=segment
        s.text(start,bar_y+49,f'{r["reconstructed_minutes"]:.1f} reconstructed min · {r["games"]} games',15,MUTED)
    s.text(18,height-65,'Timing = clock differences between recorded events.',16,MUTED)
    s.text(18,height-39,'12 seconds are unassigned; no lineup was guessed.',16,MUTED)
    s.text(18,height-13,'Published minutes and ratings are shown separately.',16,MUTED)
    s.shift(52)
    s.save(path)


def run():
    data,intervals=analyze()
    write_json(ROOT/'results/sports/nba-lineups.json',data)
    write_csv(ROOT/'results/sports/nba-lineup-intervals.csv',intervals)
    write_csv(ROOT/'results/sports/nba-lineup-summary.csv',[{k:v for k,v in r.items() if not isinstance(v,dict)} for r in data['top_lineups']])
    for mobile in (False,True):chart(data,ROOT/f'site/assets/nba-lineups{"-mobile" if mobile else ""}.svg',mobile)
    print('VERIFIED NBA lineups:',data['games'],'games;',data['allocated_minutes'],'minutes; unassigned:',data['unresolved'])
    return data


if __name__=='__main__':run()
