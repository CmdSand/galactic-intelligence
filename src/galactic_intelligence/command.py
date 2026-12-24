"""Local reference geometry, nominal production recipes and observed incidents.
No save writes, no network, no inferred destruction attribution.
"""
from collections import defaultdict,Counter
import math,re,xml.etree.ElementTree as ET
from .history import asset_key
from .strategic import COMBAT

def map_member(name):
    return bool(re.fullmatch(r'maps/xu_ep2_universe/(?:[a-z0-9_-]*?(?:galaxy|clusters)[a-z0-9_-]*)\.xml',name.lower()))

def point(node):
    p=node.find('offset/position')
    try:
        a=tuple(float(p.get(k,'0')) for k in ('x','z')) if p is not None else (0.,0.)
        return a if all(math.isfinite(x) and abs(x)<1e12 for x in a) else None
    except ValueError:return None

def reference_extras(sources):
    anchors={}; members={}; recipes={}; bad=set(); warnings=[]
    def put(d,k,v):
        if k in d and d[k]!=v:bad.add(k)
        else:d[k]=v
    def cluster(c):
        name=c.get('name','').lower()
        if c.get('class')!='cluster' or not name:return
        for n in c.findall('connections/connection'):
            sector(n,name)
    def sector(n,name):
        m=n.find('macro');p=point(n)
        if n.get('ref')=='sectors' and m is not None and m.get('ref') and p is not None:
            put(members,m.get('ref').lower(),(name,*p,n.get('name','')))
    def anchor(n):
        m=n.find('macro');p=point(n)
        if n.get('ref')=='clusters' and m is not None and m.get('ref') and p is not None:put(anchors,m.get('ref').lower(),p)
    for folder,assets in sources:
        for path,xml in sorted(assets.items()):
            if map_member(path):
                tree=ET.fromstring(xml)
                for m in tree.findall('macro'):
                    if m.get('class')=='galaxy':
                        for n in m.findall('connections/connection'):anchor(n)
                    elif m.get('class')=='cluster':cluster(m)
                if tree.tag=='diff':
                    for a in tree:
                        sel=a.get('sel',''); match=re.fullmatch(r'/macros/macro\[@name=[\'\"]([^\'\"]+)[\'\"]\]/connections',sel)
                        if a.tag=='add' and match and match[1].lower()=='xu_ep2_universe_macro':
                            for n in a.findall('connection'):anchor(n)
                        elif a.tag=='add' and match and match[1].lower().startswith('cluster_'):
                            for n in a.findall('connection'):sector(n,match[1].lower())
                        elif a.tag=='add' and sel=='/macros':
                            for m in a.findall('macro'):cluster(m)
                        else:warnings.append(f'{folder.name}/{path}: unsupported map patch {a.tag}')
            elif path=='libraries/wares.xml':
                tree=ET.fromstring(xml);nodes=tree.findall('ware')
                if tree.tag=='diff':
                    nodes=[n for a in tree.findall('add') if a.get('sel')=='/wares' for n in a.findall('ware')]
                    if any(a.tag!='add' or a.get('sel')!='/wares' for a in tree):warnings.append(f'{folder.name}/wares.xml: unsupported recipe patches omitted')
                for w in nodes:
                    wid=w.get('id','')
                    if not wid or wid.startswith(('module_','ship_','weapon_','shield_','engine_','turret_','paintmod_','clothingmod_','mod_')):continue
                    for p in w.findall('production'):
                        try:
                            t=int(p.get('time','0'));amt=int(p.get('amount','0'));method=p.get('method','default');ins={}
                            for i in p.findall('primary/ware'):
                                k=i.attrib['ware'];v=int(i.attrib['amount']);assert v>0;ins[k]=ins.get(k,0)+v
                            if t<=0 or amt<=0:continue
                        except (ValueError,KeyError,AssertionError):continue
                        put(recipes,(wid,method),dict(ware=wid,method=method,seconds=t,amount=amt,inputs=ins,source=f'{folder.name}/{path}'))
    # Ambiguous duplicate positions/methods deliberately excluded.
    geometry={k:dict(cluster=c,x=anchors[c][0],z=anchors[c][1],local_x=x,local_z=z,connection=n) for k,(c,x,z,n) in members.items() if k not in bad and c in anchors and c not in bad}
    return dict(geometry=geometry,recipes=[v for k,v in sorted(recipes.items()) if k not in bad],reference_warnings=warnings)

def layout(geometry):
    """Actual cluster anchors in metres; small sector hexes arranged schematically within cluster.
    Never invent missing coordinates. Intra-cluster distances are NOT map-scale distances.
    """
    groups=defaultdict(list)
    for k,r in geometry.items():groups[r['cluster']].append((k,r))
    out={}
    for c,rows in groups.items():
        rows.sort(key=lambda p:(p[1]['local_z'],p[1]['local_x'],p[1]['connection'],p[0]));n=len(rows)
        # Two/three-sector placement follows documented relative-offset rules;
        # larger clusters use a visibly schematic ring instead of claiming exact UI geometry.
        rows.sort(key=lambda p:(p[1]['connection'],p[0]))
        angles={}
        if n==2:
            (a,ra),(b,rb)=rows;right=ra['local_x']>rb['local_x'];up=ra['local_z']>rb['local_z'];ang=math.pi/3 if right and up else -math.pi/3 if right else 2*math.pi/3 if up else -2*math.pi/3
            angles={a:ang,b:ang+math.pi}
        elif n==3:
            low,mid,high=sorted(rows,key=lambda p:p[1]['local_z']);left=mid[1]['local_x']<sum(r['local_x'] for _,r in rows)/3
            angles={low[0]:-math.pi/3 if left else -2*math.pi/3,mid[0]:math.pi if left else 0,high[0]:math.pi/3 if left else 2*math.pi/3}
        for i,(k,r) in enumerate(rows):
            angle=angles.get(k,math.pi/2+2*math.pi*i/n)
            radius=0 if n==1 else 4.6e6
            out[k]=(r['x']+radius*math.cos(angle),r['z']+radius*math.sin(angle),8.9e6 if n==1 else min(4.1e6,4.6e6*math.sin(math.pi/n)*.88))
    return out

def overlay(data,full=False,ware=''):
    visible={r['macro']:r for r in data['sectors'] if full or r['known']};counts=defaultdict(Counter)
    for r in data['station_counts']:
        if r['sector'] in visible and (full or r['known'] or r['owner']=='player'):
            counts[r['sector']]['stations']+=r['count'];counts[r['sector']]['player_stations']+=r['count'] if r['owner']=='player' else 0
    for r in data['fleet']:
        if r['sector'] in visible and (full or r['known'] or r['owner']=='player') and r['role'] in COMBAT:
            counts[r['sector']]['combat']+=r['count'];counts[r['sector']]['xenon']+=r['count'] if r['owner']=='xenon' else 0
    if ware:
        for r in data['offers']:
            if r['sector'] in visible and r['ware']==ware and (full or r['known']):counts[r['sector']][r['side']]+=r['amount']
    return visible,counts

def incidents(before,after):
    if not before or before['campaign_guid']!=after['campaign_guid'] or before['game_seconds']>=after['game_seconds']:return []
    present={asset_key(r) for r in after['player_ships']};counts=Counter(asset_key(r) for r in before['player_ships'])
    return [dict(code=r['code'],name=r.get('name') or '',macro=r['macro'],sector=r.get('sector_macro',''),commander=r.get('commander_code',''),orders=[o.get('order','') for o in r.get('orders',[])],state='Absent from later snapshot — cause unverified') for r in before['player_ships'] if counts[asset_key(r)]==1 and asset_key(r) not in present]

def rates(recipe,modules=1):
    if type(modules) is not int or not 1<=modules<=10000:raise ValueError('Enter 1–10,000 modules')
    scale=3600/recipe['seconds']*modules
    return recipe['amount']*scale,{k:v*scale for k,v in recipe['inputs'].items()}
