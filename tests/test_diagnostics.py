import copy
import unittest
from galactic_intelligence.diagnostics import analyze, incoming, dock_status
from tests.test_history import sample

class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.s=sample();self.st=self.s['player_stations'][0];self.ship=self.s['player_ships'][0]
        self.ship.update(commander_id=self.st['id'],cargo={'ore':10},orders=[{'id':'order1','order':'MiningRoutine','failed':'1'}],failed_orders=[{'ref':'order1','message':'No matching trade offer found.'}])
        self.st.update(trade_settings={'buy':['ore'],'sell':['ore']},offers=[{'buyer':self.st['id'],'ware':'ore','amount':'0'}],modules=[{'class':'pier','macro':'pier'}])
    def rules(self,s=None,p=None):return {r['rule'] for r in analyze(s or self.s,p)['findings']}
    def test_missing_override_is_review_not_proven_fault(self):
        d=analyze(self.s);r=next(r for r in d['findings'] if r['rule']=='HUB_BUY_UNCLEAR');self.assertEqual(r['severity'],'Review');self.assertNotIn('bug',r['title'])
    def test_target_met_waiting(self):
        self.st['buy_overrides']['ore']=10;d=analyze(self.s);self.assertEqual(d['logistics'][0]['status'],'Likely waiting: commander target covered');self.assertNotIn('HUB_NO_OFFER',self.rules());self.assertNotIn('FLEET_FLAGS',self.rules())
    def test_target_gap_not_waiting(self):
        self.st['buy_overrides']['ore']=100;d=analyze(self.s);self.assertEqual(d['logistics'][0]['status'],'Failed order needs review');self.assertIn('HUB_NO_OFFER',self.rules())
    def test_reservations_explicit_not_virtual_or_duplicate(self):
        self.st['reservations']=[{'id':'a','buyer':self.st['id'],'ware':'ore','amount':'30'},{'id':'a','buyer':self.st['id'],'ware':'ore','amount':'30'},{'ware':'ore','amount':'100','flags':'sell|virtual'},{'id':'b','seller':self.st['id'],'ware':'ore','amount':'90'}]
        self.assertEqual(incoming(self.st,'ore'),30);self.st['buy_overrides']['ore']=40;self.assertTrue(analyze(self.s)['logistics'][0]['status'].startswith('Likely'))
    def test_dock_explicit_construction(self):
        self.ship['class']='ship_m';self.st['modules'].append({'class':'dockarea','macro':'dock','state':'construction'});self.assertIn('DOCK_ACCESS',self.rules());self.assertEqual(dock_status(self.st,'dockarea')['construction'],1)
        before=copy.deepcopy(self.s);self.s['game_seconds']+=3600;self.st['modules'][-1].pop('state');self.assertNotIn('DOCK_ACCESS',self.rules());self.assertIn('DOCK_PROGRESS',self.rules(p=before))
    def test_reference_coverage_and_version_guard(self):
        macro='prod_ter_computronicsubstrate_macro';self.st['production']=[{'module':macro,'state':'producing'}];self.st['modules'].append({'class':'production','macro':macro});self.st['cargo']['ore']=9000
        d=analyze(self.s);r=next(r for r in d['coverage'] if r['ware']=='ore');self.assertEqual(r['hours'],0.5);self.assertEqual(r['rate'],18000)
        self.s['game_version']='910';self.assertFalse(analyze(self.s)['coverage']);self.s['game_version']='900';self.st['production'].append({'module':'unknown','state':'producing'});self.assertFalse(analyze(self.s)['coverage'])
    def test_history_change_and_campaign_guard(self):
        before=copy.deepcopy(self.s);self.s['game_seconds']+=3600;self.st['buy_overrides']['ore']=100;self.st['cargo']['ore']=100
        self.assertIn('HUB_TARGET_RESTORED',self.rules(p=before));self.assertTrue(analyze(self.s,before)['logistics'][0]['repeat']);before['campaign_guid']='other';self.assertNotIn('HUB_TARGET_RESTORED',self.rules(p=before));self.assertFalse(analyze(self.s,before)['logistics'][0]['repeat'])
    def test_unmatched_historical_message_not_used(self):
        self.st['buy_overrides']['ore']=10;self.ship['failed_orders'][0]['ref']='other';self.assertEqual(analyze(self.s)['logistics'][0]['status'],'Failed order needs review')
    def test_does_not_mutate_input(self):
        orig=copy.deepcopy(self.s);analyze(self.s);self.assertEqual(orig,self.s)
