"""Deterministic, read-only diagnostic rules. Findings are evidence + interpretation,
not confirmed causes. No external dependencies or network calls."""
from collections import Counter, defaultdict
from .history import asset_key

# Reference consumption rates from Culture's station-overview review, per module/h.
# Not extracted from XML or a complete game recipe database. Scenario estimates only.
REFERENCE_RATES = {
    'prod_ter_computronicsubstrate_macro': {'energycells':24000,'hydrogen':12000,'ore':18000,'silicon':18000},
    'prod_ter_metallicmicrolattice_macro': {'energycells':1000,'helium':2600,'ore':1000},
    'prod_ter_siliconcarbide_macro': {'energycells':2400,'metallicmicrolattice':24,'methane':4800,'silicon':3600},
    'prod_gen_turretcomponents_macro': {'energycells':120,'microchips':40,'quantumtubes':40,'scanningarrays':20},
}
SEVERITIES = ('High','Review','Monitor','Improved','Info')

def num(v, default=0):
    try: return int(v)
    except (TypeError,ValueError): return default

def qty(st,w,side):
    key='buyer' if side=='buy' else 'seller'
    rows=[o for o in st.get('offers',[]) if o.get('ware')==w and o.get(key)==st['id'] and 'supplies' not in o.get('flags','').split('|')]
    return sum(num(o.get('amount')) for o in rows) if rows else None

def incoming(st,w):
    # Only explicitly addressed buy reservations; exclude virtual direction-only rows
    # to avoid double counting. Reserved quantities are not received stock.
    rows=[r for r in st.get('reservations',[]) if r.get('ware')==w and r.get('buyer')==st['id'] and r.get('id')]
    return sum(max(0,num(r.get('amount'))) for r in {r['id']:r for r in rows}.values())

def dock_status(st,kind):
    rows=[m for m in st.get('modules',[]) if m.get('class')==kind]
    unflagged=sum(not m.get('state') for m in rows)
    building=sum(m.get('state')=='construction' for m in rows)
    return {'present':len(rows),'unflagged':unflagged,'construction':building,'other':len(rows)-unflagged-building}

def active_failed(ship): return any(o.get('failed')=='1' for o in ship.get('orders',[]))

def analyze(s,previous=None):
    findings=[]; coverage=[]; logistics=[]; stations=[]
    if previous and (previous.get('campaign_guid')!=s.get('campaign_guid') or previous.get('game_seconds',0)>=s.get('game_seconds',0)): previous=None
    oldstations={asset_key(r):r for r in previous['player_stations']} if previous else {}
    oldships={asset_key(r):r for r in previous['player_ships']} if previous else {}
    by_id={r['id']:r for r in s['player_stations']}
    assigned=defaultdict(list)
    for r in s['player_ships']:
        if r.get('commander_id') in by_id: assigned[r['commander_id']].append(r)
    def add(level,rule,st,title,evidence,action,confidence='Inference',ship=None,ware=None):
        findings.append(dict(severity=level,rule=rule,station=st['code'] if st else '',station_name=(st.get('name') or st['macro']).strip() if st else '',asset=ship['code'] if ship else st['code'] if st else '',asset_type='ship' if ship else 'station',title=title,evidence=evidence,action=action,confidence=confidence,ware=ware or ''))
    for st in s['player_stations']:
        old=oldstations.get(asset_key(st)); cargo=st['cargo']; modules=st['modules']; prod=st['production']; crew=assigned[st['id']]
        dock,pier=dock_status(st,'dockarea'),dock_status(st,'pier')
        if prod and any(p.get('state')!='producing' for p in prod):
            states=Counter(p.get('state','unknown') for p in prod)
            add('Monitor','PRODUCTION_SNAPSHOT',st,'Some production records not producing',', '.join(f'{n} {k}' for k,n in sorted(states.items())), 'Inspect input and output stock and repeat at a later checkpoint. Choosing an item is not proof of a fault.','Observed snapshot')
        for kind,ds,classes,label in [('dockarea',dock,{'ship_s','ship_m'},'S/M dock'),('pier',pier,{'ship_l','ship_xl'},'L/XL pier')]:
            needed=[r for r in crew if r['class'] in classes]
            if needed and ds['unflagged']==0:
                add('High' if ds['other']==0 else 'Review','DOCK_ACCESS',st,f'{label}: no unflagged component',f"{len(needed)} directly assigned ships of relevant classes; {ds['present']} components, {ds['construction']} under construction, {ds['other']} other state.", 'Confirm docking access in game. Complete construction or add a suitable dock if missing. Component presence alone does not prove operational access.')
            elif ds['construction']:
                add('Monitor','DOCK_CONSTRUCTION',st,f'{label} under construction',f"{ds['construction']} construction-state component(s); {ds['unflagged']} without a state flag.",'Allow construction to finish; verify docking in game.','Observed snapshot')
            if old and dock_status(old,kind)['construction'] and not ds['construction'] and ds['unflagged']:
                add('Improved','DOCK_PROGRESS',st,f'{label} construction flag cleared',f"Earlier: {dock_status(old,kind)['construction']} under construction; now {ds['unflagged']} without a state flag.",'Check ships can dock; not proof of operational access.','Observed change')
        # Supply hub ambiguity: only explicit two-way trade wares at non-producing stations.
        both=set(st['trade_settings'].get('buy',[]))&set(st['trade_settings'].get('sell',[]))
        for w in sorted(both if not prod else []):
            target=st['buy_overrides'].get(w); buy=qty(st,w,'buy'); stock=cargo.get(w,0); inc=incoming(st,w)
            if target is None and buy in (0,None):
                add('Review','HUB_BUY_UNCLEAR',st,f'{w}: buy target not recorded',f'Two-way trade configured; stock {stock:,}; explicit inbound reserved {inc:,}; no manual buy override; buy offer {buy if buy is not None else "absent"}.','Inspect automatic/manual buy amount and storage allocation. May be intentional or fully allocated; do not change blindly.',ware=w)
            elif target is not None and target>0 and buy in (0,None) and stock+inc<target and stock<target*0.5:
                add('Review','HUB_NO_OFFER',st,f'{w}: below manual target with no buy offer',f'Stock {stock:,}; target {target:,}; explicit inbound reserved {inc:,}.','Check storage allocation, trade restrictions, account and pending transfers. No offer alone does not prove a bug.',ware=w)
            if old and target is not None and target>0 and old['buy_overrides'].get(w) is None and cargo.get(w,0)>old['cargo'].get(w,0):
                add('Improved','HUB_TARGET_RESTORED',st,f'{w}: buy override now recorded',f"Override absent → {target:,}; stock {old['cargo'].get(w,0):,} → {stock:,}.",'Monitor subsequent stock and deliveries. Association, not proven causation.','Observed change',ware=w)
        # Estimate coverage only if every recorded production recipe is recognised, and
        # the module list confirms a non-construction component per recorded cycle.
        recipes=Counter(p.get('module') for p in prod)
        physical=Counter(m.get('macro') for m in modules if m.get('class')=='production' and not m.get('state'))
        rates=defaultdict(int)
        supported=bool(prod) and s.get('game_version')=='900' and all(k in REFERENCE_RATES and physical[k]==n for k,n in recipes.items()) and all(k in recipes for k in physical)
        if supported:
            for k,n in recipes.items():
                for w,rate in REFERENCE_RATES[k].items(): rates[w]+=n*rate
            for w,rate in sorted(rates.items()):
                stock=cargo.get(w,0); h=stock/rate; inc=incoming(st,w); oldh=old['cargo'].get(w,0)/rate if old and Counter(p.get('module') for p in old['production'])==recipes else None
                coverage.append(dict(station=st['code'],name=(st.get('name') or st['macro']).strip(),ware=w,stock=stock,rate=rate,hours=h,incoming=inc,after_reserved=(stock+inc)/rate,previous_hours=oldh))
                if h<1:
                    add('High' if h<0.5 else 'Review','LOW_COVERAGE',st,f'{w}: low reference coverage',f'{stock:,} stock / {rate:,} units per reference hour = {h:.2f} h; explicit inbound reservations {inc:,} (not received).','Check real production consumption, delivery timing and assigned suppliers. Add capacity only if shortages persist.','Scenario estimate',ware=w)
                elif oldh is not None and oldh<1 and h>=1:
                    add('Improved','COVERAGE_RECOVERED',st,f'{w}: reference coverage recovered',f'{oldh:.2f} h → {h:.2f} h using same reference rate {rate:,}/h.','Observe additional checkpoints before expanding the fleet.','Scenario estimate',ware=w)
        # Account minimum is raw; absent is unknown, never interpreted as zero target.
        a=st.get('account') or {}
        if 'min' in a and num(a['min'])>0 and num(a.get('amount'))<num(a['min'])*0.5:
            add('Review','ACCOUNT_LOW',st,'Account below recorded minimum',f"Account {num(a.get('amount')):,} Cr; minimum {num(a['min']):,} Cr.",'Check external purchase requirements and operating budget before adding funds.','Observed snapshot')
        stations.append(dict(station=st['code'],name=(st.get('name') or st['macro']).strip(),cycles=len(prod),producing=sum(p.get('state')=='producing' for p in prod),assigned=len(crew),failed=sum(active_failed(r) for r in crew),dock=dock,pier=pier,coverage_supported=supported))
    for ship in s['player_ships']:
        if not active_failed(ship): continue
        st=by_id.get(ship.get('commander_id')); old=oldships.get(asset_key(ship)); repeat=bool(old and active_failed(old)); active=[o for o in ship['orders'] if o.get('failed')=='1']; refs={o.get('id') for o in active if o.get('id')}
        messages=[o.get('message','') for o in ship['failed_orders'] if o.get('ref') in refs]; msg=' | '.join(dict.fromkeys(messages)) or 'No matching stored message for active flag'
        carried={w:n for w,n in ship['cargo'].items() if n>0}; mining=any(o.get('order')=='MiningRoutine' for o in active); offerfacts=[]; wait=False
        if st and carried and mining:
            for w,n in carried.items():
                b=qty(st,w,'buy'); t=st['buy_overrides'].get(w); stock=st['cargo'].get(w,0); inc=incoming(st,w)
                offerfacts.append(f'{w}: cargo {n:,}, station stock {stock:,}, buy offer {b if b is not None else "absent"}, target {t if t is not None else "auto/unknown"}, inbound {inc:,}')
            # Only infer likely legitimate waiting when every carried ware has an
            # explicit positive target met by stock or addressed reservations, no offer.
            wait=all(qty(st,w,'buy') in (0,None) and (st['buy_overrides'].get(w) or 0)>0 and st['cargo'].get(w,0)+incoming(st,w)>=st['buy_overrides'][w] for w in carried) and ('no matching trade offer' in msg.lower() or 'no buyers' in msg.lower())
        level='Monitor' if wait else 'Review'; title='Likely waiting: commander target covered' if wait else 'Failed order needs review'
        action='Wait for stock to be consumed; inspect again later.' if wait else 'Check current order, cargo, commander demand, trade restrictions and docking access. Avoid automatic reassignment.'
        ev=msg+('; '+'; '.join(offerfacts) if offerfacts else '')+('; flag also present at earlier checkpoint (not continuous duration)' if repeat else '')
        logistics.append(dict(ship=ship['code'],name=ship.get('name') or ship['macro'],commander=ship.get('commander_code',''),status=title,evidence=ev,action=action,repeat=repeat))
        # Individual fleet details are in Logistics; only aggregate review in findings.
    for st in stations:
        ls=[r for r in logistics if r['commander']==st['station']]; review=[r for r in ls if r['status']=='Failed order needs review']
        if review:
            obj=next(r for r in s['player_stations'] if r['code']==st['station'])
            add('Review','FLEET_FLAGS',obj,f'{len(review)} subordinate failed flag(s) to review',', '.join(r['ship'] for r in review)+f'; {len(ls)-len(review)} likely waiting based on targets.','Open Logistics for individual evidence. Flags are not proof of continuous failure.')
    if any(not r['commander'] or r['commander'] not in {st['station'] for st in stations} for r in logistics):
        add('Review','OTHER_FLAGS',None,'Other fleet failed flags','Some flagged ships have no directly resolved station commander.','Inspect Logistics for exact ship IDs and current orders.')
    findings.sort(key=lambda r:(SEVERITIES.index(r['severity']),r['station'],r['rule'],r['ware']))
    return dict(findings=findings,coverage=coverage,logistics=logistics,stations=stations,previous_seconds=previous['game_seconds'] if previous else None)
