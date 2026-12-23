"""Observed galaxy records, conservative macro classification and offer aggregation.
No network, no game writes. Sector atlas is categorical, not geographical.
"""
from collections import Counter, defaultdict

COMBAT={'fighter','heavyfighter','corvette','gunboat','frigate','bomber','destroyer','carrier','battleship','battlecruiser'}
SUPPORT={'scout','auxiliary','resupplier','supply','tugboat','scavenger','builder','miner','trans','transport','courier'}
def role(macro):
    parts=macro.lower().split('_')
    if len(parts)<5 or parts[0]!='ship' or parts[2] not in ('s','m','l','xl'):return 'unknown'
    r=parts[3]
    if r in COMBAT:return r
    if r in SUPPORT:return r
    return 'unknown'

def known(a):return a.get('owner')=='player' or a.get('known')=='1' or 'player' in a.get('knownto','').split()

class Collector:
    def __init__(self):
        self.sectors={};self.components=[];self.sector_stack=[];self.fleet=Counter();self.offers=Counter();self.blueprints=set();self.blueprint_sources=Counter();self.blueprints_seen=False;self.offer_ids=set();self.station_counts=Counter();self.station_ids=set();self.gate_links={};self.current_gate_connection={}
    def start(self,tag,a,stack):
        depth=len(stack)
        if tag=='component':
            cls=a.get('class'); owner=a.get('owner'); sector=self.sector_stack[-1][1] if self.sector_stack else ''
            # Only retain component context relevant to blueprint ownership and direct offer paths.
            self.components.append((depth,a))
            if cls=='sector' and a.get('macro'):
                sector=a['macro'];self.sector_stack.append((depth,sector));self.sectors[sector]={k:a.get(k,'') for k in ('macro','code','owner','contested','name')};self.sectors[sector]['known']=known(a)
            if cls in ('ship_s','ship_m','ship_l','ship_xl') and owner:
                self.fleet[(owner,sector,role(a.get('macro','')),cls,known(a))]+=1
            if cls=='station' and owner and sector:
                self.station_counts[(sector,owner,known(a))]+=1
            return
        if not self.components:return
        d,c=self.components[-1]
        if c.get('class')=='gate':
            if stack[d:]==['connections','connection'] and a.get('id'):
                self.current_gate_connection[c.get('id')]=a['id']
            elif stack[d:]==['connections','connection','connected'] and a.get('connection') and c.get('id') in self.current_gate_connection and self.sector_stack:
                link=self.current_gate_connection[c['id']]
                self.gate_links[link]=(self.sector_stack[-1][1],a['connection'],known(c),c.get('code',''))
        if tag=='blueprints' and depth==d+1 and c.get('class')=='player' and c.get('owner')=='player':
            self.blueprints_seen=True;self.blueprint_sources[c.get('class','')]+=1
        if tag=='blueprint' and depth==d+2 and stack[-2]=='blueprints' and c.get('class')=='player' and c.get('owner')=='player' and a.get('ware'):
            self.blueprints.add(a['ware'])
        if tag=='trade' and c.get('class')=='station' and c.get('owner') and stack[d:]==['trade','offers','production','trade']:
            sector=self.sector_stack[-1][1] if self.sector_stack else ''
            if not sector or c['owner']=='player':return
            flags=a.get('flags','').split('|')
            if any('virtual' in f or f in ('supplies','shady') for f in flags):return
            side='buy' if a.get('buyer')==c.get('id') and c.get('id') else 'sell' if a.get('seller')==c.get('id') and c.get('id') else None
            if not side or not a.get('ware') or not a.get('id') or a['id'] in self.offer_ids:return
            try:amount=int(a.get('amount','0'))
            except ValueError:return
            if amount<=0:return
            self.offer_ids.add(a['id']);self.offers[(sector,c['owner'],a['ware'],side,known(c))]+=amount
    def end(self,depth):
        if self.components and self.components[-1][0]==depth:self.components.pop()
        if self.sector_stack and self.sector_stack[-1][0]==depth:self.sector_stack.pop()
    def result(self):
        links=[]
        for key,(sector,target,visible,code) in self.gate_links.items():
            other=self.gate_links.get(target)
            if other and other[1]==key and key<target and other[0]!=sector:
                links.append(dict(a=sector,b=other[0],known=visible and other[2],gate_a=code,gate_b=other[3]))
        return {'schema':1,'sectors':sorted(self.sectors.values(),key=lambda x:x['macro']),
                'fleet':[dict(zip(('owner','sector','role','class','known','count'),(*k,v))) for k,v in sorted(self.fleet.items())],
                'station_counts':[dict(zip(('sector','owner','known','count'),(*k,v))) for k,v in sorted(self.station_counts.items())],
                'offers':[dict(zip(('sector','owner','ware','side','known','amount'),(*k,v))) for k,v in sorted(self.offers.items())],
                'gate_links':sorted(links,key=lambda r:(r['a'],r['b'],r['gate_a'])),'blueprints':sorted(self.blueprints),'blueprints_seen':self.blueprints_seen,'blueprint_sources':dict(self.blueprint_sources)}

def military(data,full=False):
    totals=defaultdict(Counter)
    sectors={r['macro'] for r in data['sectors'] if r['known']}
    for r in data['fleet']:
        if not full and r['owner']!='player' and not (r['known'] and r['sector'] in sectors):continue
        c=totals[r['owner']];n=r['count'];c['total']+=n;c[r['role']]+=n
        c['combat' if r['role'] in COMBAT else 'support' if r['role'] in SUPPORT else 'unclassified']+=n
    return totals

def market(data,full=False,sector='',owner=''):
    totals=defaultdict(Counter);sectors={r['macro'] for r in data['sectors'] if r['known']}
    for r in data['offers']:
        if (sector and r['sector']!=sector) or (owner and r['owner']!=owner):continue
        if not full and not (r['known'] and r['sector'] in sectors):continue
        totals[r['ware']][r['side']]+=r['amount']
    return totals

def blueprint_category(w):
    if w.startswith('module_'):
        if '_prod_' in w:return 'Production'
        if '_build_' in w or '_fab_' in w:return 'Construction / fabrication'
        if '_maint_' in w:return 'Maintenance'
        return 'Station module'
    if w.startswith('ship_'):return 'Ship'
    if w.startswith(('shield_','turret_','engine_','weapon_')):return 'Equipment'
    if w.startswith(('paintmod_','clothingmod_')):return 'Cosmetic'
    if w.startswith('mod_'):return 'Modification'
    return 'Other'

def validate_strategic(d):
    if not isinstance(d,dict) or d.get('schema')!=1:raise ValueError('Invalid strategic schema')
    for key,strings,count in [('sectors',('macro','code','owner','contested','name'),None),('fleet',('owner','sector','role','class'),'count'),('station_counts',('sector','owner'),'count'),('offers',('sector','owner','ware','side'),'amount')]:
        if not isinstance(d.get(key),list):raise ValueError('Invalid strategic '+key)
        for r in d[key]:
            if not isinstance(r,dict) or any(not isinstance(r.get(k),str) for k in strings) or type(r.get('known')) is not bool or (count and (type(r.get(count)) is not int or r[count]<0)):raise ValueError('Invalid strategic '+key+' record')
            if key=='offers' and r['side'] not in ('buy','sell'):raise ValueError('Invalid market side')
    if 'gate_links' in d:
        if not isinstance(d['gate_links'],list) or any(not isinstance(r,dict) or any(not isinstance(r.get(k),str) for k in ('a','b','gate_a','gate_b')) or type(r.get('known')) is not bool for r in d['gate_links']):raise ValueError('Invalid gate links')
    if not isinstance(d.get('blueprints'),list) or any(not isinstance(w,str) for w in d['blueprints']) or type(d.get('blueprints_seen')) is not bool:raise ValueError('Invalid blueprint data')
