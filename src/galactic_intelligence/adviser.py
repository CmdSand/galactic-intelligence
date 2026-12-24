"""Deterministic briefing and local action log; no AI/network dependencies."""
from .history import metrics,compare,asset_key
from .diagnostics import analyze
from .strategic import market,military
from datetime import datetime,timezone
from collections import Counter
import sqlite3, json

def previous_checkpoint(history,s):
    if not history:return None
    rows=[r for r in history.list(s['campaign_guid']) if r['game_time']<s['game_seconds']]
    if not rows:return None
    last=rows[-1]
    return history.get(last['id']) if sum(r['game_time']==last['game_time'] for r in rows)==1 else None

def briefing(s,previous=None,full=False):
    if previous and (previous['campaign_guid']!=s['campaign_guid'] or previous['game_seconds']>=s['game_seconds']):raise ValueError('Invalid comparison')
    d=analyze(s,previous);m=metrics(s);changes=compare(previous,s) if previous else None;data=s.get('strategic');op=[]
    if data:
        for w,c in market(data,full).items():
            b,a=c['buy'],c['sell']
            if b>a:op.append(dict(ware=w,buy=b,sell=a,excess=b-a,blueprint_match=any('_prod_'+w+'_' in x for x in data['blueprints']) if data['blueprints_seen'] else None))
        op.sort(key=lambda r:(not r['blueprint_match'],-r['excess'],r['ware']))
    return dict(schema=1,save_name=s['save_name'],campaign_guid=s['campaign_guid'],game_seconds=s['game_seconds'],game_version=s['game_version'],source_name=s['source_name'],metrics=m,comparison=changes,diagnostics=d,market_scope='full save' if full else 'discovery markers',market_candidates=op[:20],military_counts=dict(military(data,full)) if data else {},blueprint_ids=data['blueprints'] if data else None,strategic_available=data is not None,limitations=['Cash movement is not profit. Reloads may branch history.','Reference consumption rates are scenario estimates; reservations are not deliveries.','Outstanding market units are not accessible demand or ROI. Candidate order groups owned IDs first then buy excess; different wares are not economically comparable.','No AI or automatic game changes.'])

def markdown(b):
    from .app import ware,duration
    m=b['metrics'];lines=[f"# Galactic Intelligence — {b['save_name']}",f"Checkpoint: {duration(b['game_seconds'])} | X4 {b['game_version']} | {b['source_name']}",'',f"Personal treasury: {m['cash']:,} Cr | Station funds: {m['accounts']:,} Cr | Combined: {m['combined']:,} Cr",f"Stations: {m['stations']} | Ship components: {m['ships']} | Failed flags: {m['failed']}"]
    c=b['comparison']
    if c:lines += [f"Combined cash movement: {c['delta']['combined']:+,} Cr over {c['hours']:.3f} game hours (not profit)."]
    else:lines+=['No unambiguous earlier checkpoint available.']
    counts=Counter(r['severity'] for r in b['diagnostics']['findings']);lines+=['',f"Findings: {counts['High']} high priority · {counts['Review']} review · {counts['Monitor']} monitor · {counts['Improved']} improved",'','## Prioritised station findings']
    for r in b['diagnostics']['findings']:
        lines += [f"- {r['severity']} | {r['station']} {r['station_name']} | {r['title']}",f"  Evidence: {r['evidence']}",f"  Action: {r['action']}"]
    if not b['diagnostics']['findings']:lines+=['No findings under implemented rules (not proof of health).']
    lines+=['','## Market investigation candidates — '+b['market_scope']]
    if not b['strategic_available']:lines+=['Unavailable: import a v0.4+ XML/JSON snapshot.']
    for r in b['market_candidates'][:10]:lines += [f"- {ware(r['ware'])}: {r['buy']:,} buys / {r['sell']:,} sells; owned production ID match: {r['blueprint_match']}. Investigate regional buyers, price, costs and route before committing funds."]
    lines+=['','## Military snapshot — '+b['market_scope']]
    for owner,c in sorted(b.get('military_counts',{}).items(),key=lambda x:-x[1]['combat'])[:12]:lines += [f"- {owner}: {c['combat']} recognised combat hulls; {c['total']} all components (not operational strength)."]
    if b.get('blueprint_ids') is not None:lines += [f"\nRecorded blueprint identifiers: {len(b['blueprint_ids'])}. Not a fabrication-readiness assessment."]
    if b.get('incidents'):
        lines+=['','## Recent ship disappearances — cause unverified']
        for r in b['incidents']:lines+=[f"- {r['code']} {r['name'] or r['macro']} · last sector {r['sector'] or 'unknown'} · commander {r['commander'] or 'none recorded'}"]
    if b.get('recommendations'):
        lines+=['','## Strategic recommendations — '+b.get('adviser_objective','Balanced development')]
        for r in b['recommendations']:lines += [f"- {r['priority']} | {r['title']} | {r['asset']}",f"  Meaning: {r['meaning']}",f"  Action: {r['action']}",f"  Evidence ({r['basis']}): {r['evidence']}"]
    if b.get('actions'):
        lines+=['','## Recorded actions']
        for a in b['actions']:lines += [f"- #{a['id']} {a['title']} ({a['status']}; baseline #{a['baseline']}; station {a['station'] or 'all'}): {a['assessment']}"]
    lines+=['','## Limitations']+['- '+x for x in b['limitations']];return '\n'.join(lines)+'\n'

class Actions:
    def __init__(self,history):
        self.h=history;self.db=history.db
        with self.db:self.db.execute('CREATE TABLE IF NOT EXISTS strategic_actions(id INTEGER PRIMARY KEY,campaign TEXT NOT NULL,baseline INTEGER NOT NULL,title TEXT NOT NULL,station TEXT NOT NULL,ware TEXT NOT NULL,created TEXT NOT NULL,status TEXT NOT NULL)')
        with self.db:self.db.execute('CREATE TABLE IF NOT EXISTS adviser_action_links(action_id INTEGER PRIMARY KEY, recommendation_key TEXT NOT NULL, payload TEXT NOT NULL)')
    def add(self,baseline,title,station='',ware='',recommendation=None):
        s=self.h.get(baseline);title=title.strip()
        if not title:raise ValueError('Enter an action title')
        if station and not any(r['code']==station for r in s['player_stations']):raise ValueError('Station not in baseline')
        if ware and not station:raise ValueError('Ware requires a station')
        with self.db:
            if recommendation:
                existing=self.db.execute('SELECT a.id FROM strategic_actions a JOIN adviser_action_links l ON l.action_id=a.id WHERE a.campaign=? AND a.status=? AND l.recommendation_key=?',(s['campaign_guid'],'Open',recommendation['key'])).fetchone()
                if existing:return existing[0]
            i=self.db.execute('INSERT INTO strategic_actions(campaign,baseline,title,station,ware,created,status) VALUES(?,?,?,?,?,?,?)',(s['campaign_guid'],baseline,title,station,ware,datetime.now(timezone.utc).isoformat(),'Open')).lastrowid
            if recommendation:self.db.execute('INSERT INTO adviser_action_links VALUES(?,?,?)',(i,recommendation['key'],json.dumps(recommendation,ensure_ascii=False)))
            return i
    def list(self,campaign):
        rows=[dict(r) for r in self.db.execute('SELECT a.*,l.payload FROM strategic_actions a LEFT JOIN adviser_action_links l ON l.action_id=a.id WHERE a.campaign=? ORDER BY a.id DESC',(campaign,))]
        for r in rows:r['recommendation']=json.loads(r.pop('payload') or 'null')
        return rows
    def status(self,i,campaign,status):
        if status not in ('Open','Closed'):raise ValueError('Invalid status')
        with self.db:self.db.execute('UPDATE strategic_actions SET status=? WHERE id=? AND campaign=?',(status,i,campaign))
    def assess(self,a,s):
        old=self.h.get(a['baseline'])
        if old['campaign_guid']!=s['campaign_guid'] or old['game_seconds']>=s['game_seconds']:return 'Select a later checkpoint from the same campaign.'
        rec=a.get('recommendation') or {};route=rec.get('route');target=rec.get('target');key=rec.get('key','')
        if route=='market':
            if old.get('strategic') is None or s.get('strategic') is None:return 'Market records unavailable in one checkpoint.'
            x=market(old['strategic'],False).get(target);y=market(s['strategic'],False).get(target)
            if x is None or y is None:return 'No comparable visible offer records for this ware.'
            p=x['buy']-x['sell'];q=y['buy']-y['sell'];return f'Outstanding buy excess {p:,} → {q:,} units. Offers and discovery may change; not sales or causal proof.'
        if route=='blueprints':
            x=old.get('strategic') or {};y=s.get('strategic') or {}
            if not x.get('blueprints_seen') or not y.get('blueprints_seen'):return 'Blueprint list unavailable in one checkpoint.'
            p={w for w in x['blueprints'] if w.startswith('module_') and ('_build_' in w or '_fab_' in w)};q={w for w in y['blueprints'] if w.startswith('module_') and ('_build_' in w or '_fab_' in w)};return f'Recorded fabrication IDs {len(p)} → {len(q)}; {len(q-p)} newly recorded. Not proof of shipyard readiness.'
        if route=='ship':
            x=next((r for r in old['player_ships'] if r['code']==target),None);y=next((r for r in s['player_ships'] if x and asset_key(r)==asset_key(x)),None)
            if not x or not y:return 'Ship not matched in both snapshots.'
            flag=lambda r:'present' if any(o.get('failed')=='1' for o in r['orders']) else 'absent'
            return f'Failed order flag {flag(x)} → {flag(y)}. Not continuous failure or causal proof.'
        if route=='sector':
            def visible(st):return next((r for r in (st.get('strategic') or {}).get('sectors',[]) if r['macro']==target and r.get('known')),None)
            x,y=visible(old),visible(s)
            if not x or not y:return 'Sector records unavailable in one checkpoint.'
            return f"Recorded owner {x['owner'] or 'ownerless'} → {y['owner'] or 'ownerless'}; contested flag {x.get('contested') or 'not recorded'} → {y.get('contested') or 'not recorded'}. Not live security."
        if route=='incidents':return 'Check the X4 logbook; snapshots cannot confirm why an asset is absent.'
        if route=='logistics':return f"Ships with failed flags {metrics(old)['failed']} → {metrics(s)['failed']}. Not continuous failure or causal proof."
        if a['station']:

            x=next((r for r in old['player_stations'] if r['code']==a['station']),None);y=next((r for r in s['player_stations'] if x and asset_key(r)==asset_key(x)),None)
            if not x or not y:return 'Baseline station not matched in current checkpoint.'
            w=a['ware']
            if w:
                p=x['cargo'].get(w,0);q=y['cargo'].get(w,0);return f'{w}: {p:,} → {q:,} units ({q-p:+,}). Snapshot change, not causal proof.'
            if key.startswith('FLEET_FLAGS:'):
                def count(st,ss):return sum(any(o.get('failed')=='1' for o in sh['orders']) for sh in ss['player_ships'] if sh.get('commander_id')==st['id'])
                return f'Assigned ships with failed flags {count(x,old)} → {count(y,s)}. Not continuous failure or causal proof.'
            if key.startswith('ACCOUNT_LOW:'):return f"Station cash {int((x.get('account') or {}).get('amount',0)):,} → {int((y.get('account') or {}).get('amount',0)):,} Cr. Not profit."
            if key.startswith(('DOCK_ACCESS:','DOCK_CONSTRUCTION:','DOCK_PROGRESS:')):
                from .diagnostics import dock_status
                kind='dockarea' if 'S/M' in key else 'pier';p=dock_status(x,kind);q=dock_status(y,kind);return f"Components without state flag {p['unflagged']} → {q['unflagged']}; construction {p['construction']} → {q['construction']}. Verify access in game."
            p=sum(z.get('state')=='producing' for z in x['production']);q=sum(z.get('state')=='producing' for z in y['production']);return f'Producing records {p} → {q}. Snapshot change, not causal proof.'
        p,q=metrics(old)['combined'],metrics(s)['combined'];return f'Combined cash {p:,} → {q:,} Cr ({q-p:+,}). Not profit or causal proof.'
