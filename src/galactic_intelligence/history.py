"""Local snapshot history. No network or save writes; SQLite stores extracted data only."""
import hashlib
import json
import math
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from .parser import SHIP_CLASSES
from .import_checks import check_input, reject_constant, MAX_JSON_BYTES

SCHEMA=1

def default_path():
    base=Path(os.environ.get('LOCALAPPDATA') or os.environ.get('XDG_DATA_HOME') or Path.home()/'.local'/'share')
    return base/'GalacticIntelligence'/'history.sqlite3'

def validate(s):
    if not isinstance(s,dict) or s.get('parser_version') not in ('0.1.0','0.2.0','0.3.0','0.4.0','0.5.0'):
        raise ValueError('Expected a Galactic Intelligence v0.1–v0.5 snapshot.')
    if not isinstance(s.get('campaign_guid'),str) or not s['campaign_guid'].strip():
        raise ValueError('Missing campaign identifier; cannot safely archive this snapshot.')
    t=s.get('game_seconds')
    if isinstance(t,bool) or not isinstance(t,(float,int)) or not math.isfinite(t) or t<0: raise ValueError('Invalid game time')
    for k in ('source_name','save_name','player_name','game_version'):
        if not isinstance(s.get(k),str): raise ValueError('Invalid metadata: '+k)
    for k in ('player_credits','player_station_count','player_ship_component_count'):
        if type(s.get(k)) is not int or s[k]<0: raise ValueError('Invalid count: '+k)
    ids=set()
    for key,count in [('player_stations','player_station_count'),('player_ships','player_ship_component_count')]:
        rows=s.get(key)
        if not isinstance(rows,list) or len(rows)!=s[count]: raise ValueError('Invalid '+key+' count')
        for r in rows:
            if not isinstance(r,dict): raise ValueError('Invalid asset')
            for k in ('id','code','macro','class'):
                if not isinstance(r.get(k),str): raise ValueError('Missing asset field '+k)
            if not r['id'] or not r['code'] or not r['macro'] or r['class'] not in ({'station'} if key=='player_stations' else SHIP_CLASSES):raise ValueError('Invalid asset identity/class')
            for k in ('commander_id','commander_code','commander_name','group','spawntime','sector_macro'):
                if r.get(k) is not None and not isinstance(r[k],str):raise ValueError('Invalid '+k)
            if r['id'] in ids: raise ValueError('Duplicate asset ID')
            ids.add(r['id'])
            if 'name' in r and not isinstance(r['name'],str): raise ValueError('Invalid name')
            for k in ('cargo','drones_available','drones_unavailable'):
                if not isinstance(r.get(k),dict) or any(type(v) is not int or v<0 for v in r[k].values()): raise ValueError('Invalid '+k)
            if not isinstance(r.get('account'),(dict,type(None))): raise ValueError('Invalid account')
            if r.get('account'):
                for k in ('amount','min','max'):
                    if k in r['account']: int(r['account'][k])
            lists=['orders','failed_orders']
            if key=='player_stations':
                lists+=['production','modules','planned_modules','offers','reservations']
                for k in ('buy_overrides','sell_overrides','trade_rules','trade_settings'):
                    if not isinstance(r.get(k),dict): raise ValueError('Invalid '+k)
                for k in ('buy_overrides','sell_overrides'):
                    if any(type(v) is not int or v<0 for v in r[k].values()): raise ValueError('Invalid override')
                if any(not isinstance(v,dict) for v in r['trade_rules'].values()): raise ValueError('Invalid trade rule')
                if any(not isinstance(v,list) or any(not isinstance(w,str) for w in v) for v in r['trade_settings'].values()): raise ValueError('Invalid trade settings')
            for k in lists:
                if not isinstance(r.get(k),list) or any(not isinstance(v,dict) for v in r[k]): raise ValueError('Invalid '+k)
            for k in lists:
                for row in r[k]:
                    if any(not isinstance(v,(str,int,float,type(None))) or isinstance(v,bool) or (isinstance(v,float) and not math.isfinite(v)) for v in row.values()):raise ValueError('Invalid nested '+k+' field')
            for o in r['orders']+r['failed_orders']:
                for field in ('order','state','id','ref','message','failed'):
                    if field in o and not isinstance(o[field],str):raise ValueError('Invalid order field')
            if key=='player_stations':
                for p in r['production']:
                    for field in ('ware','module','state'):
                        if p.get(field) is not None and not isinstance(p[field],str):raise ValueError('Invalid production field')
                for o in r['offers']+r['reservations']:
                    for field in ('ware','buyer','seller','id','flags'):
                        if field in o and not isinstance(o[field],str):raise ValueError('Invalid trade field')
                    if 'amount' in o: int(o['amount'])
                for m in r['modules']:
                    if not isinstance(m.get('class'),str): raise ValueError('Invalid module class')
                for o in r['offers']:
                    if 'amount' in o: int(o['amount'])
    if not isinstance(s.get('faction_component_counts'),dict): raise ValueError('Invalid faction counts')
    for c in s['faction_component_counts'].values():
        if not isinstance(c,dict) or any(type(v) is not int or v<0 for v in c.values()): raise ValueError('Invalid faction counts')
    if "strategic" in s:
        from .strategic import validate_strategic
        validate_strategic(s["strategic"])
    return s

def load_json(path):
    check_input(path)
    with Path(path).open('rb') as f:
        raw=f.read(MAX_JSON_BYTES+1)
    if len(raw)>MAX_JSON_BYTES:raise ValueError('Selected file exceeds current JSON import size limit.')
    return validate(json.loads(raw.decode('utf-8-sig'),parse_constant=reject_constant))

def fingerprint(s):
    # A renamed/re-exported save with identical extracted contents is the same checkpoint.
    body={k:v for k,v in s.items() if k not in ('source_name','parser_version','limitations','strategic')}
    return hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def metrics(s):
    accounts=sum(int((r.get('account') or {}).get('amount',0)) for r in s['player_stations'])
    return {'cash':s['player_credits'],'accounts':accounts,'combined':s['player_credits']+accounts,'stations':s['player_station_count'],'ships':s['player_ship_component_count'],'failed':sum(any(o.get('failed')=='1' for o in r['orders']) for r in s['player_ships'])}

class History:
    def __init__(self,path=None):
        self.path=Path(path or default_path()); self.path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.path,timeout=5); self.db.row_factory=sqlite3.Row
        version=self.db.execute('PRAGMA user_version').fetchone()[0]
        if version not in (0,SCHEMA): self.db.close(); raise ValueError('Unsupported history database version')
        with self.db:
            self.db.execute('''CREATE TABLE IF NOT EXISTS snapshots(id INTEGER PRIMARY KEY, campaign TEXT NOT NULL, game_time REAL NOT NULL, fingerprint TEXT UNIQUE NOT NULL, name TEXT NOT NULL, source TEXT NOT NULL, imported TEXT NOT NULL, data TEXT NOT NULL)''')
            self.db.execute('CREATE INDEX IF NOT EXISTS campaign_time ON snapshots(campaign, game_time)')
            self.db.execute('PRAGMA user_version=1')
    def add(self,s):
        validate(s); h=fingerprint(s)
        with self.db:
            existing=self.db.execute('SELECT id,data FROM snapshots WHERE fingerprint=?',(h,)).fetchone()
            if existing and 'strategic' in s:
                old=json.loads(existing['data'])
                if 'strategic' not in old:
                    self.db.execute('UPDATE snapshots SET data=? WHERE id=?',(json.dumps(s,ensure_ascii=False,separators=(',',':')),existing['id']))
                    return existing['id'],False
                if old['strategic']!=s['strategic']:
                    h=hashlib.sha256((h+json.dumps(s['strategic'],sort_keys=True,separators=(',',':'))).encode()).hexdigest()
            cur=self.db.execute('INSERT OR IGNORE INTO snapshots(campaign,game_time,fingerprint,name,source,imported,data) VALUES(?,?,?,?,?,?,?)',(s['campaign_guid'],s['game_seconds'],h,s['save_name'],s['source_name'],datetime.now(timezone.utc).isoformat(),json.dumps(s,ensure_ascii=False,separators=(',',':'))))
            row=self.db.execute('SELECT id FROM snapshots WHERE fingerprint=?',(h,)).fetchone()
        return row['id'],cur.rowcount==1
    def list(self,campaign=None):
        sql='SELECT id,campaign,game_time,name,source,imported FROM snapshots'; args=()
        if campaign is not None: sql+=' WHERE campaign=?';args=(campaign,)
        return [dict(r) for r in self.db.execute(sql+' ORDER BY game_time,id',args)]
    def get(self,i):
        row=self.db.execute('SELECT data FROM snapshots WHERE id=?',(i,)).fetchone()
        if not row: raise KeyError(i)
        return json.loads(row['data'])
    def close(self): self.db.close()

def asset_key(r):
    # Internal IDs change across saves. Use visible code, macro and spawn time.
    return (r['code'],r['macro'],r.get('spawntime',''))

def compare(b,a):
    if b['campaign_guid']!=a['campaign_guid']: raise ValueError('Select two checkpoints from the same campaign.')
    dt=a['game_seconds']-b['game_seconds']
    if dt<=0: raise ValueError('After must be strictly later in game time. Same-time variants cannot be compared as trends.')
    bm,am=metrics(b),metrics(a)
    out={'hours':dt/3600,'before':bm,'after':am,'delta':{k:am[k]-bm[k] for k in bm},'stations':[],'wares':[],'fleet':[],'factions':[]}
    out['cash_per_hour']=out['delta']['combined']/out['hours']
    def indexed(s,key): return {asset_key(r):r for r in s[key]}
    bs,aas=indexed(b,'player_stations'),indexed(a,'player_stations')
    for k in sorted(bs.keys()|aas.keys()):
        x,y=bs.get(k),aas.get(k); r=y or x
        label=r.get('name',r['macro']).strip()
        v=lambda z:int((z.get('account') or {}).get('amount',0)) if z is not None else None
        before,after=v(x),v(y)
        out['stations'].append((r['code'],label,'Present both' if x and y else 'Added' if y else 'Absent now',before,after,after-before if x and y else None))
        if not (x and y): continue
        for w in sorted(x['cargo'].keys()|y['cargo'].keys()|x['buy_overrides'].keys()|y['buy_overrides'].keys()|x['sell_overrides'].keys()|y['sell_overrides'].keys()):
            p,q=x['cargo'].get(w,0),y['cargo'].get(w,0)
            bu,au=x['buy_overrides'].get(w),y['buy_overrides'].get(w)
            se,ae=x['sell_overrides'].get(w),y['sell_overrides'].get(w)
            if (p,bu,se)!=(q,au,ae):out['wares'].append((r['code'],w,p,q,q-p,bu,au,se,ae))
    bs,aas=indexed(b,'player_ships'),indexed(a,'player_ships')
    for k in sorted(bs.keys()|aas.keys()):
        x,y=bs.get(k),aas.get(k); r=y or x
        before=x.get('commander_code','') if x else None; after=y.get('commander_code','') if y else None
        if not x or not y or before!=after or x.get('group')!=y.get('group'):
            out['fleet'].append((r['code'],r.get('name') or r['macro'],'Added' if not x else 'Absent now' if not y else 'Assignment changed',before,after,x.get('group') if x else None,y.get('group') if y else None))
    for f in sorted(b['faction_component_counts'].keys()|a['faction_component_counts'].keys()):
        x,y=b['faction_component_counts'].get(f,{}),a['faction_component_counts'].get(f,{})
        p,q=sum(x.get(k,0) for k in SHIP_CLASSES),sum(y.get(k,0) for k in SHIP_CLASSES)
        st,at=x.get('station',0),y.get('station',0)
        out['factions'].append((f,p,q,q-p,st,at,at-st))
    return out

def signature(path):
    s=Path(path).stat(); return (s.st_size,s.st_mtime_ns,getattr(s,'st_ino',0))

def read_stable(path):
    from .parser import parse_save
    check_input(path)
    before=signature(path)
    s=load_json(path) if Path(path).suffix.lower()=='.json' else parse_save(path)
    if signature(path)!=before: raise ValueError('File changed during import; try again after X4 finishes saving.')
    return validate(s),before
