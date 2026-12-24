import copy
import json
import tempfile
import unittest
from pathlib import Path
from galactic_intelligence.history import History, compare, validate, fingerprint, read_stable

# Synthetic snapshots only; actual Culture checks in test_history_campaign.py.
def sample(t=3600):
    def asset(code,macro,cls):
        return dict(id='ref-'+code,code=code,macro=macro,**{'class':cls},spawntime='100',cargo={},drones_available={},drones_unavailable={},account=None,orders=[],failed_orders=[])
    station=asset('A','factory','station');station.update(account={'amount':'500'},cargo={'ore':10},buy_overrides={},sell_overrides={'ore':0},trade_rules={},trade_settings={},production=[],modules=[],planned_modules=[],offers=[],reservations=[])
    ship=asset('B','miner','ship_l');ship.update(commander_code='A',group='2')
    return dict(parser_version='0.1.0',source_name='save.gz',save_name='Test',player_name='Test',game_version='900',campaign_guid='test-guid',game_seconds=t,player_credits=1000,player_station_count=1,player_ship_component_count=1,player_stations=[station],player_ships=[ship],faction_component_counts={'xenon':{'ship_l':3,'station':1}})

class HistoryTests(unittest.TestCase):
    def test_persistence_and_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'history.sqlite3';h=History(p);s=sample();i,new=h.add(s);self.assertTrue(new)
            renamed=copy.deepcopy(s);renamed.update(source_name='renamed.json',parser_version='0.2.0');self.assertEqual(h.add(renamed),(i,False))
            variant=copy.deepcopy(s);variant['player_credits']=1200;self.assertTrue(h.add(variant)[1]);self.assertEqual(len(h.list()),2)
            h.close();h=History(p);self.assertEqual(h.get(i),s);self.assertEqual(len(h.list('test-guid')),2);h.close()
    def test_comparison_and_id_churn(self):
        a=sample(7200);b=sample();a['player_credits']=1800;a['player_stations'][0].update(id='new-id',account={'amount':'700'},cargo={'ore':50},buy_overrides={'ore':50});a['player_ships'][0]['id']='new-ship-id';a['faction_component_counts']['xenon']['ship_l']=1
        d=compare(b,a);self.assertEqual(d['cash_per_hour'],1000);self.assertEqual(d['fleet'],[]);self.assertEqual(d['stations'][0][-1],200);self.assertEqual(d['wares'][0],('A','ore',10,50,40,None,50,0,0));self.assertEqual(d['factions'][0][3],-2)
        a['player_ships'][0]['group']='1';self.assertEqual(compare(b,a)['fleet'][0][2],'Assignment changed')
        a['player_ships'][0]['spawntime']='200';self.assertEqual({r[2] for r in compare(b,a)['fleet']},{'Added','Absent now'})
    def test_wrong_campaign_and_time(self):
        a=sample();b=sample(7200)
        for x,y in [(a,a),(b,a)]:
            with self.assertRaises(ValueError):compare(x,y)
        b['campaign_guid']='other'
        with self.assertRaises(ValueError):compare(a,b)
    def test_invalid_json_and_nonfinite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'s.json';s=sample();p.write_text(json.dumps(s));self.assertEqual(read_stable(p)[0],s)
            for k,v in [('campaign_guid',''),('game_seconds',float('nan')),('player_station_count',2),('parser_version','future')]:
                x=copy.deepcopy(s);x[k]=v
                with self.assertRaises(ValueError):validate(x)
            p.write_text('{bad');
            with self.assertRaises(ValueError):read_stable(p)
    def test_stability_guard(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'s.json';p.write_text(json.dumps(sample()))
            with patch('galactic_intelligence.history.signature',side_effect=[(1,2,3),(2,3,4)]):
                with self.assertRaisesRegex(ValueError,'changed during import'):read_stable(p)
if __name__=='__main__':unittest.main()
