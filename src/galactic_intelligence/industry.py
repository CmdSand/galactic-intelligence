"""Nominal planning from local references, not measured production or profit."""
from collections import defaultdict
from fractions import Fraction as F
from math import ceil
import re, xml.etree.ElementTree as ET
from .strategic import blueprint_category
from .command import incidents
RAW={'ore','silicon','ice','nividium','hydrogen','helium','methane'}

def catalogue(sources):
    entries={}; conflicts=set()
    for folder,assets in sources:
        if 'libraries/wares.xml' not in assets:continue
        tree=ET.fromstring(assets['libraries/wares.xml']);nodes=tree.findall('ware') if tree.tag=='wares' else [w for a in tree.findall('add') if a.get('sel')=='/wares' for w in a.findall('ware')]
        for w in nodes:
            k=w.get('id','');p=w.find('price');price=None
            if not k:continue
            if p is not None:
                try:
                    vals=[int(p.attrib[x]) for x in ('min','average','max')]
                    if 0<=vals[0]<=vals[1]<=vals[2]:price=vals
                except (ValueError,KeyError):pass
            builds=[]
            if k.startswith(('module_','ship_')):
                for b in w.findall('production'):
                    try:
                        a=int(b.get('amount','0'));ins=defaultdict(int)
                        for n in b.findall('primary/ware'):
                            v=int(n.attrib['amount']);assert v>0;ins[n.attrib['ware']]+=v
                        if a>0 and ins:builds.append(dict(method=b.get('method','default'),amount=a,inputs=dict(ins)))
                    except (ValueError,KeyError,AssertionError):pass
            r=dict(price=price,builds=builds,components=sorted({c.get('ref').lower() for c in w.findall('component') if c.get('ref')}),source=f'{folder.name}/libraries/wares.xml')
            if k in entries and {x:v for x,v in entries[k].items() if x!='source'}!={x:v for x,v in r.items() if x!='source'}:conflicts.add(k)
            else:entries[k]=r
    return {k:v for k,v in entries.items() if k not in conflicts}

def recipe_index(recipes):
    idx=defaultdict(dict);bad=set()
    for r in recipes:
        k=(r['ware'],r['method'])
        if k in bad:continue
        if k[1] in idx[k[0]] and idx[k[0]][k[1]]!=r:
            del idx[k[0]][k[1]];bad.add(k)
        else:idx[k[0]][k[1]]=r
    return idx

def hourly(r):
    f=F(3600,r['seconds']);return r['amount']*f,{k:v*f for k,v in r['inputs'].items()}

def chain(recipes,root,modules,policy):
    """Aggregate shared requirements before rounding. Root method explicit; upstream requested method then default."""
    if type(modules) is not int or not 1<=modules<=10000:raise ValueError('Modules must be 1–10,000')
    idx=recipe_index(recipes);chosen={root['ware']:root};order=[];visiting=set();done=set()
    def visit(w):
        if w in visiting:raise ValueError('Recipe cycle detected at '+w+'; choose another method')
        if w in done:return
        visiting.add(w)
        if w not in chosen:
            options=idx.get(w,{});chosen[w]=None if w in RAW else options.get(policy) or options.get('default')
        r=chosen[w]
        if r:
            for child in sorted(r['inputs']):visit(child)
        visiting.remove(w);done.add(w);order.append(w)
    visit(root['ware']);demand=defaultdict(F);demand[root['ware']]=hourly(root)[0]*modules;rows=[]
    for w in reversed(order):
        r=chosen[w];d=demand[w]
        if not r:
            rows.append(dict(ware=w,method='',required=d,modules=None,output=None,surplus=None,status='Mine / buy' if w in RAW else 'External / unresolved recipe'));continue
        out,ins=hourly(r);n=ceil(d/out)
        if n>1000000:raise ValueError('Plan exceeds one million modules; reduce target')
        rows.append(dict(ware=w,method=r['method'],required=d,modules=n,output=out*n,surplus=out*n-d,status='Target' if w==root['ware'] else 'Planned production'))
        for k,v in ins.items():demand[k]+=v*n
    return rows

def match_method(record,idx):
    w=record.get('ware');m=record.get('module') or '';opts=idx.get(w,{})
    # Normal Terran factories for these wares use the default catalogue recipe
    # on the user's X4 9.00 installation. Recycling is a distinct operation.
    # Restrict this inference to the exact known standard module and output pair.
    if (w,m) in {('computronicsubstrate','prod_ter_computronicsubstrate_macro'),
                 ('siliconcarbide','prod_ter_siliconcarbide_macro')}:
        for k in ('default','terran'):
            if k in opts:return opts[k], 'Standard Terran module inference'
        return None,'Unresolved standard Terran recipe (recycling excluded)'
    match=re.match(r'prod_([a-z]+)_',m);family=match.group(1) if match else ''
    candidates={'gen':('default',),'arg':('argon','default'),'ter':('terran',),'tel':('teladi',),'bor':('boron',),'spl':('split',),'par':('paranid',)}.get(family,())
    for k in candidates:
        if k in opts:return opts[k], 'Macro-family inference'
    if len(opts)==1 and candidates:return next(iter(opts.values())),'Sole recipe candidate (inferred)'
    return None,'Unresolved method / ware'

def balance(snapshot,recipes,station=''):
    idx=recipe_index(recipes);out=defaultdict(F);ins=defaultdict(F);detail=[];unknown=[]
    for s in snapshot.get('player_stations',[]):
        if station and s['code']!=station:continue
        for r in s.get('production',[]):
            recipe,basis=match_method(r,idx);row=dict(station=s['code'],module=r.get('module'),ware=r.get('ware'),basis=basis,state=r.get('state'))
            if not recipe:unknown.append(row);continue
            o,i=hourly(recipe);out[recipe['ware']]+=o
            for k,v in i.items():ins[k]+=v
            detail.append(dict(row,method=recipe['method']))
    return dict(rows=[dict(ware=w,output=out[w],inputs=ins[w],net=out[w]-ins[w]) for w in sorted(out.keys()|ins.keys())],matched=detail,unknown=unknown)

def price_total(quantities,cat):
    vals=[F(0),F(0),F(0)];missing=[]
    for w,n in quantities.items():
        p=cat.get(w,{}).get('price')
        if not p:missing.append(w);continue
        for i,v in enumerate(p):vals[i]+=n*v
    return vals,missing

def economics(r,n,cat):
    if type(n) is not int or not 1<=n<=10000:raise ValueError('Modules must be 1–10,000')
    o,i=hourly(r);revenue,missing_out=price_total({r['ware']:o*n},cat);cost,missing_in=price_total({w:v*n for w,v in i.items()},cat)
    return dict(revenue=revenue,cost=cost,missing=missing_out+missing_in,margin=None if missing_out or missing_in else [revenue[0]-cost[2],revenue[1]-cost[1],revenue[2]-cost[0]])

def module_cost(ware,method,n,cat):
    if type(n) is not int or not 1<=n<=10000:raise ValueError('Modules must be 1–10,000')
    options=[r for r in cat.get(ware,{}).get('builds',[]) if r['method']==method]
    if len(options)!=1:raise ValueError('No unique local construction recipe for this method')
    r=options[0];q={k:F(v*ceil(F(n,r['amount']))) for k,v in r['inputs'].items()};total,missing=price_total(q,cat);return q,total,missing

def readiness(snapshot,cat):
    d=snapshot.get('strategic') or {};owned=set(d.get('blueprints',[]));seen=d.get('blueprints_seen',False);rows=[]
    for k in sorted(set(cat)|owned):
        category=blueprint_category(k)
        if category not in ('Production','Construction / fabrication','Maintenance','Ship','Equipment'):continue
        if category=='Equipment' and k not in owned:continue
        components=cat.get(k,{}).get('components',[])
        installed=[s['code'] for s in snapshot.get('player_stations',[]) if any((m.get('macro') or '').lower() in components for m in s.get('modules',[]))] if components else []
        rows.append(dict(ware=k,category=category,owned='Recorded' if k in owned else 'Not recorded' if seen else 'Unknown',installed=installed,reference=k in cat))
    return rows

def incident_history(history,s):
    if not history:return [],0
    rows=[r for r in history.list(s['campaign_guid']) if r['game_time']<=s['game_seconds']];groups=defaultdict(list)
    for r in rows:groups[r['game_time']].append(r)
    times=sorted(groups);out=[];skipped=0;previous=None
    for t,u in zip(times,times[1:]):
        if len(groups[t])!=1 or len(groups[u])!=1:skipped+=1;previous=None;continue
        b,a=groups[t][0],groups[u][0];before=previous if previous is not None else history.get(b['id']);after=history.get(a['id']);previous=after
        for event in incidents(before,after):out.append(dict(event,before=b['id'],after=a['id'],time=u))
    return list(reversed(out)),skipped
