"""Read-only streaming X4 snapshot parser, v0.5.0. Python 3.10+, standard library."""
import argparse
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
from xml.parsers import expat

VERSION = '0.5.0'
from .strategic import Collector
from .import_checks import MAX_XML_BYTES
SHIP_CLASSES = {'ship_s', 'ship_m', 'ship_l', 'ship_xl'}
ASSETS = SHIP_CLASSES | {'station'}

def parse_save(path):
    path = Path(path)
    opener = gzip.open if path.suffix.lower() == '.gz' else open
    metadata, counts = {}, defaultdict(Counter)
    stations, ships, stack, assets, sectors = [], [], [], [], []
    link_owner = {}
    parser = expat.ParserCreate()
    strategic = Collector()

    def start(tag, a):
        if stack == ['savegame', 'info'] and tag in {'save', 'game', 'player'}:
            metadata[tag] = dict(a)
        stack.append(tag)
        depth = len(stack)
        strategic.start(tag,a,stack)
        if tag == 'component':
            cls, owner = a.get('class'), a.get('owner')
            if cls == 'sector':
                sectors.append((depth, a.get('macro', '')))
            if cls in ASSETS:
                if owner:
                    counts[owner][cls] += 1
                row = None
                if owner == 'player':
                    row = dict(a)
                    row.update(sector_macro=sectors[-1][1] if sectors else '', cargo={}, drones_available={}, drones_unavailable={}, account=None, orders=[], failed_orders=[], group=None, links=[], modules=[], planned_modules=[], production=[], buy_overrides={}, sell_overrides={}, price_overrides={}, trade_rules={}, trade_settings={}, offers=[], reservations=[])
                    (stations if cls == 'station' else ships).append(row)
                # Nested ships (even NPC ships) must never contaminate station inventories.
                assets.append((depth, row))
                return
        if not assets or assets[-1][1] is None:
            return
        base, r = assets[-1]
        rel = '/'.join(stack[base:])
        station = r['class'] == 'station'
        if rel == 'account':
            r['account'] = dict(a)
        elif rel == 'subordinate':
            r['group'] = a.get('group')
        elif rel in ('ammunition/available/item', 'ammunition/unavailable/item'):
            k = 'drones_available' if '/available/' in rel else 'drones_unavailable'
            macro = a.get('macro', '')
            if 'drone' in macro:
                r[k][macro] = r[k].get(macro, 0) + int(a.get('amount', '0'))
        elif rel == 'orders/order':
            r['orders'].append(dict(a))
        elif rel == 'orders/failed':
            r['failed_orders'].append(dict(a))
        elif rel == 'connections/connection':
            r['_connection'] = dict(a)
            if a.get('id'):
                link_owner[a['id']] = r['id']
        elif rel == 'connections/connection/connected':
            r['links'].append({'type': r.get('_connection', {}).get('connection'), 'target': a.get('connection')})
        elif rel == 'connections/connection/component':
            r['_child'] = dict(a)
            if station and r.get('_connection', {}).get('connection') == 'modules':
                r['modules'].append(dict(a))
        elif rel == 'connections/connection/component/cargo/ware' and r.get('_child', {}).get('class') == 'storage':
            w = a.get('ware')
            if w:
                r['cargo'][w] = r['cargo'].get(w, 0) + int(a.get('amount', '0'))
        elif station and rel == 'connections/connection/component/production':
            r['production'].append({'module': r.get('_child', {}).get('macro'), **a})
        elif station and rel == 'connections/connection/component/production/queue' and r['production']:
            r['production'][-1]['ware'] = a.get('ware')
        elif station and rel == 'construction/sequence/entry':
            r['planned_modules'].append(dict(a))
        elif station and rel in ('overrides/buy/ware', 'overrides/sell/ware'):
            r['buy_overrides' if '/buy/' in rel else 'sell_overrides'][a['ware']] = int(a.get('amount', '0'))
        elif station and rel == 'trade/prices/override/ware':
            r['price_overrides'][a['ware']] = dict(a)
        elif station and rel == 'traderules/wares/ware':
            r['trade_rules'][a['ware']] = dict(a)
        elif station and rel == 'trade/settings/setting':
            r['trade_settings'][a.get('name', '')] = a.get('wares', '').split()
        elif station and rel == 'trade/offers/production/trade':
            r['offers'].append(dict(a))
        elif station and rel == 'trade/reservations/reservation':
            r['reservations'].append(dict(a))

    def end(tag):
        depth = len(stack)
        strategic.end(depth)
        if assets and assets[-1][0] == depth:
            assets.pop()
        if sectors and sectors[-1][0] == depth:
            sectors.pop()
        stack.pop()

    def reject_doctype(*args):
        raise ValueError('DTD declarations are not supported in X4 saves')
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.StartDoctypeDeclHandler = reject_doctype
    parser.ExternalEntityRefHandler = lambda *args: 0
    with opener(path, 'rb') as source:
        total=0
        while chunk := source.read(1024 * 1024):
            total+=len(chunk)
            if total>MAX_XML_BYTES:raise ValueError('Decompressed save exceeds current import size limit.')
            parser.Parse(chunk, False)
        parser.Parse(b'', True)
    if not all(k in metadata for k in ('game', 'save', 'player')) or metadata['game'].get('id') != 'X4':
        raise ValueError('Not a recognised X4 save: expected X4 game, save and player metadata')
    by_id = {r['id']: r for r in stations + ships}
    for s in stations + ships:
        for link in s['links']:
            if link['type'] == 'subordinates':
                target = by_id.get(link_owner.get(link['target']))
                if target and target is not s:
                    target['commander_id'] = s['id']
                    target['commander_code'] = s.get('code', '')
                    target['commander_name'] = s.get('name', s.get('code', ''))
        s.pop('_child', None)
        s.pop('_connection', None)
    return dict(strategic=strategic.result(), parser_version=VERSION, source_name=path.name,
        save_name=metadata['save'].get('name'), game_version=metadata['game'].get('version'),
        campaign_guid=metadata['game'].get('guid'), game_seconds=float(metadata['game']['time']),
        player_name=metadata['player'].get('name'), player_credits=int(metadata['player']['money']),
        player_station_count=len(stations), player_ship_component_count=len(ships),
        faction_component_counts={owner: dict(c) for owner,c in sorted(counts.items())},
        player_stations=sorted(stations, key=lambda x: x.get('code','')),
        player_ships=sorted(ships, key=lambda x: x.get('code','')),
        limitations=['Raw owned component counts, not combat strength.', 'Direct station storage only; build storage not included.', 'Station account amount only; no profit or transaction calculation.', 'Production states are point-in-time records. Dock component presence does not establish operational status.', 'Trade overrides and current offers are distinct. Missing values are not inferred.'])

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('save'); cli.add_argument('-o','--output')
    args=cli.parse_args(); result=json.dumps(parse_save(args.save),indent=2,ensure_ascii=False)
    if args.output:
        with Path(args.output).open('x', encoding='utf-8') as f: f.write(result+'\n')
    else: print(result)
