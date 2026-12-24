"""Offline advice: explicit rules, observed facts, no purchases or causal claims.
Ranks are a UI policy, not a prediction of financial return or military risk.
"""
from .command import incidents
from .industry import readiness
from .reference import sector_name
from .strategic import COMBAT
import re

OBJECTIVES=('Balanced development','Economic growth','Independent shipbuilding','Military dominance','Territorial expansion')
QUESTIONS={'What needs my attention?':'attention','How can I grow my economy?':'economy','Am I ready to build ships?':'shipbuilding','What is happening near my territory?':'territory','What has changed since my previous save?':'history','Which fleet issues should I review?':'military','Which resources may be running low?':'resources','Should I buy more mining or trading ships?':'capacity'}

RULES={
 'LOW_COVERAGE':('Check the supply of {ware}','The recorded stock may not last long at the reference consumption rate.','Open the station logistics view in X4; check input storage, incoming deliveries and current production. Only add miners or traders if the shortage persists.','economy'),
 'DOCK_ACCESS':('Check docking access','Assigned ships may not have a suitable completed dock.','Check the station build plan and dock availability in X4. Finish construction or add the correct dock only if needed.','attention'),
 'DOCK_CONSTRUCTION':('Allow dock construction to finish','A dock is recorded as under construction.','Check build storage and builder progress in X4; verify docking after completion.','attention'),
 'PRODUCTION_SNAPSHOT':('Check factory production','Some production records are not currently marked as producing. This can be normal when storage is full.','Open the station logical overview; inspect input stock, output space and workforce. Recheck after another save.','economy'),
 'HUB_BUY_UNCLEAR':('Review the {ware} buy setting','The station has two-way trading configured but no manual buy target or positive recorded buy offer.','In the logical overview, check automatic buy amount, storage allocation and trade rules. Change only if the station should be replenishing this ware.','economy'),
 'HUB_NO_OFFER':('Check why {ware} is not being replenished','Recorded stock is below its manual target, even allowing for reserved deliveries.','Check available storage, pending transfers, purchase budget and restrictions in the logical overview.','economy'),
 'ACCOUNT_LOW':('Review station operating funds','The recorded account is below half its recorded minimum.','Check whether the station actually needs external purchases before transferring funds.','economy'),
 'FLEET_FLAGS':('Review station ship orders','Some assigned ships have recorded failed orders. They may simply be waiting for work.','Inspect the flagged ships in Diagnostics → Logistics; check cargo, trade offers and docking before reassigning anything.','attention'),
 'OTHER_FLAGS':('Review other fleet orders','Some flagged ships have no resolved station commander.','Open Diagnostics → Logistics and inspect their current orders and cargo.','military'),
 'DOCK_PROGRESS':('Verify completed docking work','The earlier construction flag is now absent.','Confirm assigned ships can dock in X4.','history'),
 'HUB_TARGET_RESTORED':('Monitor the {ware} replenishment setting','A manual buy override is now recorded and stock has increased.','Compare stock at a later checkpoint; the change does not prove the setting caused the improvement.','history'),
 'COVERAGE_RECOVERED':('Monitor recovered {ware} stock','Reference stock coverage is now at least one hour.','Observe subsequent checkpoints before expanding the fleet.','history'),
}

def recommendations(s,b,previous=None,refs=None):
    refs=refs or {}; rows=[]; d=b['diagnostics']; data=s.get('strategic')
    def name(w):return refs.get('wares',{}).get(w) or {'energycells':'Energy Cells','metallicmicrolattice':'Metallic Microlattice','computronicsubstrate':'Computronic Substrate','siliconcarbide':'Silicon Carbide','microchips':'Microchips','smartchips':'Smart Chips','quantumtubes':'Quantum Tubes','scanningarrays':'Scanning Arrays'}.get(w,w.replace('_',' ').title())
    def ship_label(r):
        label=r.get('name') or ''
        return label if label and not re.fullmatch(r'\{\d+,\d+\}',label) else refs.get('ships',{}).get(r['macro']) or r['macro']
    def add(key,title,meaning,action,evidence,basis,priority,category,route,station='',ware='',target='',asset=''):
        rows.append(dict(key=key,title=title,meaning=meaning,action=action,evidence=evidence,basis=basis,priority=priority,category=category,route=route,station=station,ware=ware,target=target,asset=asset))
    for f in d['findings']:
        if f['rule'] not in RULES or f['rule']=='OTHER_FLAGS':continue
        title,meaning,action,category=RULES[f['rule']];w=f['ware'];st=f['station'];label=f['station_name'];title=title.format(ware=name(w));asset=f'{label} · {st}' if st else 'Fleet'
        add(':'.join((f['rule'],st,w,f['title'] if f['rule'].startswith('DOCK_') else '')),title,meaning,action,f['evidence'],f['confidence'],{'High':'Check first','Review':'Review','Monitor':'Monitor','Improved':'Improved'}.get(f['severity'],'Monitor'),category,'station' if st else 'logistics',st,w,asset=asset)
    # Exact ship-level navigation for flagged ships with no directly resolved station.
    station_ids={r['code'] for r in s['player_stations']};ships={r['code']:r for r in s['player_ships']}
    for f in d['logistics']:
        if f['commander'] in station_ids or f['status']!='Failed order needs review':continue
        sh=ships.get(f['ship'])
        if not sh:continue
        label=ship_label(sh)
        add('ship-order:'+f['ship'],'Check this ship’s current orders','A failed order flag is recorded. A ship may simply be waiting for work.','Inspect orders and cargo in X4 before changing its assignment.',f['evidence'],'Observed flag / cause unverified','Review','military','ship',target=f['ship'],asset=label+' · '+f['ship'])
    # One card per newly absent ship; absence is not a kill or a verified loss.
    for r in incidents(previous,s):
        label=ship_label(r)
        add('absent:'+r['code'],'Investigate a missing ship',f'{label} is absent from the later snapshot.','Check your X4 logbook and fleet list; confirm whether the ship was destroyed, sold or otherwise removed.',f"{r['code']} · last sector {sector_name({'macro':r['sector']},refs) if r['sector'] else 'unknown'} · commander {r['commander'] or 'not recorded'}",'Observed change','Review','military','incidents',target=r['code'],asset=f"{label} · {r['code']}")
    if data is not None:
        # Restrict to discovered sectors and recorded known offers, and existing owned blueprint matches.
        # Relative imbalance heuristic, not a cross-ware economic ranking.
        candidates=[r for r in b['market_candidates'] if r['blueprint_match'] and r['buy']>r['sell']]
        candidates.sort(key=lambda r:(-(r['buy']-r['sell'])/r['buy'],r['ware']))
        for r in candidates[:5]:
            w=r['ware'];add('market:'+w,'Investigate demand for '+name(w),'Recorded buy offers exceed sell offers, and a matching production blueprint ID is owned.','Open regional opportunities; check specific buyers, trade access, transport and input costs before expanding.',f"{r['buy']:,} buy units / {r['sell']:,} sell units; excess {r['excess']:,}. Discovery-marker scope; outstanding offers, not sales or accessible demand.",'Observed offers / candidate inference','Opportunity','economy','market',target=w,asset=name(w))
        cat=refs.get('catalogue',{});rdy=readiness(s,cat)
        fab=[r for r in rdy if r['category']=='Construction / fabrication' and r['reference']]
        if fab and data.get('blueprints_seen'):
            owned=[r for r in fab if r['owned']=='Recorded'];missing=[r for r in fab if r['owned']=='Not recorded']
            if missing:
                add('fabrication','Review ship fabrication blueprints','Some fabrication candidates are not recorded as owned.','Open Shipyard readiness; choose the desired ship class, then confirm purchase eligibility and complete build requirements in X4.',f'{len(owned)} of {len(fab)} reference fabrication candidates recorded owned. Not a requirement to buy all variants.','Observed IDs / reference candidates','Opportunity','shipbuilding','blueprints',asset='Shipyard readiness')
        elif not fab or not data.get('blueprints_seen'):
            add('fabrication-data','Check shipbuilding reference coverage','A complete fabrication blueprint comparison is unavailable.','Import local game reference and a current save, then open Shipyard readiness.','No reference fabrication candidates or no recorded player blueprint list.','Data limitation','Monitor','shipbuilding','blueprints')
        known={r['macro']:r for r in data.get('sectors',[]) if r.get('known')}
        own={r.get('sector_macro') for r in s['player_stations']}
        for k in sorted(own & known.keys()):
            r=known[k]
            xen=sum(f['count'] for f in data.get('fleet',[]) if f['sector']==k and f['owner']=='xenon' and f['known'] and f['role'] in COMBAT)
            if xen:
                add('xenon:'+k,'Review recorded Xenon presence near your stations','Known Xenon combat hull records occur in a sector containing your station. This is not a live threat assessment.','Inspect the sector and check actual hostile positions in X4; confirm local defence coverage before deploying reinforcements.',f"{sector_name(r,refs)} [{k}] · {xen} recognised Xenon combat hull records in discovery-marker scope (may include docked or inactive hulls).",'Observed snapshot / macro classification','Review','military','sector',target=k,asset=sector_name(r,refs))
            if r.get('contested')=='1':
                add('contested:'+k,'Review a contested sector with your assets','A sector containing your station has a recorded contested flag.','Inspect ownership and defence coverage on the map; verify current conditions in X4 before deploying ships.',f"{sector_name(r,refs)} [{k}] · {sum(x.get('sector_macro')==k for x in s['player_stations'])} owned stations · contested flag 1.",'Observed snapshot','Review','territory','sector',target=k,asset=sector_name(r,refs))
    c=b['comparison']
    if c:
        delta=c['delta'];add('cash','Review changes in your cash reserves','Combined cash is the sum of personal and station accounts; moving money between them is not income.','Compare a longer interval in History and check the X4 transaction log before interpreting performance.',f"Combined cash {delta['combined']:+,} Cr over {c['hours']:.3f} game hours; ship records {delta['ships']:+d}; stations {delta['stations']:+d}. Reload lineage unverified.",'Observed change','Monitor','history','history')
    return rows

PRIORITY={'Check first':0,'Review':1,'Opportunity':2,'Monitor':3,'Improved':4}
FOCUS={'Economic growth':{'economy','history'},'Independent shipbuilding':{'shipbuilding','economy'},'Military dominance':{'military','territory'},'Territorial expansion':{'territory','military'},'Balanced development':set()}
def ranked(rows,objective):
    focus=FOCUS.get(objective,set());primary={'Economic growth':'economy','Independent shipbuilding':'shipbuilding','Military dominance':'military','Territorial expansion':'territory'}.get(objective)
    # High priority always first. Then selected objective, related objectives, and review severity.
    return sorted(rows,key=lambda r:(0 if r['priority']=='Check first' else 1,0 if r['category']==primary else 1 if r['category'] in focus else 2,PRIORITY[r['priority']],r['key']))

def shortlist(rows,objective,n=3):
    ordered=ranked(rows,objective);high=[r for r in ordered if r['priority']=='Check first'][:n];out=list(high)
    # Diversify non-urgent landing-page cards by rule, keeping the selected objective ordering.
    kinds={r['key'].split(':')[0] for r in out}
    for r in ordered:
        k=r['key'].split(':')[0]
        if len(out)>=n:break
        if k not in kinds:out.append(r);kinds.add(k)
    for r in ordered:
        if len(out)>=n:break
        if r not in out:out.append(r)
    return out

def answer(rows,question,objective):
    category=QUESTIONS[question];r=ranked(rows,objective)
    if category=='attention':return [x for x in r if x['priority'] in ('Check first','Review')]
    if category=='resources':return [x for x in r if x['key'].startswith(('LOW_COVERAGE:','HUB_NO_OFFER:','HUB_BUY_UNCLEAR:'))]
    if category=='capacity':return [x for x in r if x['key'].startswith(('LOW_COVERAGE:','FLEET_FLAGS:','HUB_NO_OFFER:','DOCK_ACCESS:','ship-order:'))]
    if category=='military':return [x for x in r if x['category']=='military' or x['key'].startswith('FLEET_FLAGS:')]
    return [x for x in r if x['category']==category]
