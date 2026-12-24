import unittest,copy,tempfile,json
from pathlib import Path
from fractions import Fraction as F
from galactic_intelligence.industry import chain,balance,economics,module_cost,catalogue,readiness,incident_history,match_method,recipe_index
from galactic_intelligence.history import History
from tests.test_history import sample
from galactic_intelligence.reference import read_reference,load_cache

def r(w,a,i,m='default'):return dict(ware=w,amount=a,seconds=3600,inputs=i,method=m,source='synthetic')
REC=[r('final',10,{'left':4,'right':4}),r('left',6,{'shared':4}),r('right',6,{'shared':4}),r('shared',10,{'ore':5}),r('shared',20,{'silicon':7},'teladi')]
XML=b'''<wares><ware id="ore" name="Ore"><price min="2" average="3" max="4"/></ware><ware id="final" name="Final"><price min="10" average="20" max="30"/><production time="3600" amount="10"><primary><ware ware="ore" amount="5"/></primary></production></ware><ware id="module_arg_build_test" name="Test fabrication"><component ref="fab_macro"/><production amount="1" method="default"><primary><ware ware="ore" amount="100"/></primary></production></ware></wares>'''
class IndustryTests(unittest.TestCase):
    def test_shared_rounding(self):
        a={x['ware']:x for x in chain(REC,REC[0],1,'default')};self.assertEqual(a['shared']['required'],8);self.assertEqual(a['shared']['modules'],1);self.assertEqual(a['ore']['required'],5);self.assertIsNone(a['ore']['modules']);self.assertEqual(a['shared']['surplus'],2)
    def test_method_and_missing(self):
        a={x['ware']:x for x in chain(REC,REC[0],1,'teladi')};self.assertEqual(a['shared']['method'],'teladi');self.assertEqual(a['silicon']['required'],7)
        a=chain([],r('final',1,{'missing':1}),1,'default');self.assertEqual(a[1]['status'],'External / unresolved recipe')
    def test_cycle(self):
        with self.assertRaises(ValueError):chain([r('a',1,{'b':1}),r('b',1,{'a':1})],r('a',1,{'b':1}),1,'default')
    def test_balance(self):
        s=sample();s['player_stations'][0]['production']=[dict(module='prod_gen_final_macro',ware='final',state='choosingitem'),dict(module='other',ware='missing')];d=balance(s,REC);self.assertEqual(len(d['matched']),1);self.assertEqual(len(d['unknown']),1);self.assertEqual(next(x['net'] for x in d['rows'] if x['ware']=='left'),-4);self.assertEqual(balance(s,REC,'B')['rows'],[])
    def test_standard_terran_default_and_recycling(self):
        for w in ('computronicsubstrate','siliconcarbide'):
            with self.subTest(ware=w):
                record=dict(module=f'prod_ter_{w}_macro',ware=w)
                normal=r(w,10,{'ore':20});recycle=r(w,99,{'scrap':1},'recycling')
                self.assertEqual(match_method(record,recipe_index([recycle,normal]))[0],normal)
                self.assertIsNone(match_method(record,recipe_index([recycle]))[0])
                self.assertIsNone(match_method(record,recipe_index([normal,r(w,20,{'ore':40}),recycle]))[0])
                terran=r(w,10,{'ore':20},'terran')
                self.assertEqual(match_method(record,recipe_index([terran,recycle]))[0],terran)
    def test_standard_terran_scope(self):
        w='computronicsubstrate';normal=r(w,10,{'ore':20});recycle=r(w,99,{'scrap':1},'recycling')
        self.assertIsNone(match_method(dict(module='prod_ter_other_macro',ware=w),recipe_index([normal,recycle]))[0])
        lattice=r('metallicmicrolattice',10,{'ore':20},'terran')
        self.assertEqual(match_method(dict(module='prod_ter_metallicmicrolattice_macro',ware='metallicmicrolattice'),recipe_index([lattice]))[0],lattice)
    def test_catalogue_and_prices(self):
        c=catalogue([(Path('base'),{'libraries/wares.xml':XML})]);d=economics(r('final',10,{'ore':5}),2,c);self.assertEqual(d['margin'],[160,370,580]);self.assertIsNone(economics(r('final',1,{'missing':1}),1,c)['margin']);q,total,missing=module_cost('module_arg_build_test','default',2,c);self.assertEqual(total,[400,600,800]);self.assertEqual(q,{'ore':200});self.assertFalse(missing)
        s=sample();s['player_stations'][0]['modules']=[{'macro':'fab_macro'}];row=readiness(s,c)[0];self.assertEqual(row['owned'],'Unknown');self.assertEqual(row['installed'],['A']);s['strategic']={'blueprints_seen':True,'blueprints':[]};self.assertEqual(readiness(s,c)[0]['owned'],'Not recorded')
    def test_cache_and_patch(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'libraries').mkdir();(p/'libraries'/'wares.xml').write_bytes(XML);d=read_reference(p);cache=p/'cache.json';cache.write_text(json.dumps(d));self.assertEqual(load_cache(cache)['catalogue'],d['catalogue'])
        c=catalogue([(Path('base'),{'libraries/wares.xml':XML}),(Path('other'),{'libraries/wares.xml':XML.replace(b'average="3"',b'average="4"')})]);self.assertNotIn('ore',c)
    def test_incident_history_and_variants(self):
        with tempfile.TemporaryDirectory() as t:
            h=History(Path(t)/'db');a=sample();b=sample(7200);b['player_ships']=[];b['player_ship_component_count']=0;c=copy.deepcopy(b);c['game_seconds']=10800;h.add(a);h.add(b);h.add(c);events,skip=incident_history(h,c);self.assertEqual(len(events),1);self.assertEqual(events[0]['code'],'B');self.assertEqual(skip,0);b['player_credits']+=1;h.add(b);self.assertEqual(incident_history(h,c),([],2));h.close()
