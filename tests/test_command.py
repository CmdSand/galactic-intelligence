import copy, tempfile, unittest
from pathlib import Path
from galactic_intelligence.command import reference_extras,layout,overlay,incidents,rates
from galactic_intelligence.reference import read_reference,load_cache
from tests.test_history import sample
import json

GAL=b'''<macros><macro name="XU_EP2_universe_macro" class="galaxy"><connections><connection ref="clusters"><offset><position x="15000000" z="8660000"/></offset><macro ref="Cluster_01_macro"/></connection></connections></macro></macros>'''
CL=b'''<macros><macro name="Cluster_01_macro" class="cluster"><connections><connection ref="sectors" name="a"><macro ref="Cluster_01_sector001_macro"/></connection><connection ref="sectors" name="b"><offset><position x="50000"/></offset><macro ref="Cluster_01_sector002_macro"/></connection></connections></macro></macros>'''
DLC=b'''<diff><add sel="/macros/macro[@name='XU_EP2_universe_macro']/connections"><connection ref="clusters"><offset><position x="30000000" z="0"/></offset><macro ref="Cluster_02_macro"/></connection></add></diff>'''
CL2=b'''<macros><macro name="Cluster_02_macro" class="cluster"><connections><connection ref="sectors"><macro ref="Cluster_02_sector001_macro"/></connection></connections></macro></macros>'''
WARE=b'''<wares><ware id="testware" name="Test ware"><production time="600" amount="10" method="default"><primary><ware ware="ore" amount="5"/></primary></production><production time="300" amount="8" method="terran"><primary><ware ware="silicon" amount="2"/></primary></production></ware></wares>'''

def fixture(root):
    p=root/'maps'/'xu_ep2_universe';p.mkdir(parents=True);(p/'galaxy.xml').write_bytes(GAL);(p/'clusters.xml').write_bytes(CL)
    (root/'libraries').mkdir();(root/'libraries'/'wares.xml').write_bytes(WARE)
    p=root/'extensions'/'ego_dlc_test'/'maps'/'xu_ep2_universe';p.mkdir(parents=True);(p/'galaxy.xml').write_bytes(DLC);(p/'clusters_test.xml').write_bytes(CL2)

class CommandTests(unittest.TestCase):
    def test_local_map_and_recipes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);fixture(p);r=read_reference(p);g=r['geometry'];self.assertEqual(len(g),3);self.assertEqual(g['cluster_01_sector001_macro']['x'],15000000);self.assertEqual(g['cluster_02_sector001_macro']['x'],30000000);self.assertEqual(len(r['recipes']),2);self.assertEqual(rates(r['recipes'][0],2),(120.,{'ore':60.}));self.assertEqual(rates(r['recipes'][1]),(96.,{'silicon':24.}));self.assertRaises(ValueError,rates,r['recipes'][0],0)
            path=p/'cache.json';path.write_text(json.dumps(r));self.assertEqual(load_cache(path)['geometry'],g);coords=layout(g);self.assertEqual(coords['cluster_02_sector001_macro'][:2],(30000000.,0.));self.assertNotEqual(coords['cluster_01_sector001_macro'],coords['cluster_01_sector002_macro'])
    def test_conflicting_anchors(self):
        conflicting=GAL.replace(b'15000000',b'20000000');g=reference_extras([(Path('base'),{'maps/xu_ep2_universe/galaxy.xml':GAL,'maps/xu_ep2_universe/clusters.xml':CL}),(Path('dlc'),{'maps/xu_ep2_universe/galaxy.xml':conflicting})]);self.assertEqual(g['geometry'],{})
    def test_overlay_scope(self):
        data=dict(sectors=[{'macro':'a','known':True},{'macro':'b','known':False}],station_counts=[dict(sector='a',owner='player',known=True,count=2)],fleet=[dict(sector='a',owner='xenon',known=False,role='destroyer',count=5),dict(sector='b',owner='xenon',known=True,role='fighter',count=9)],offers=[dict(sector='a',known=True,ware='ore',side='buy',amount=20),dict(sector='a',known=False,ware='ore',side='sell',amount=4)])
        v,c=overlay(data,False,'ore');self.assertEqual(set(v),{'a'});self.assertEqual(c['a']['player_stations'],2);self.assertEqual(c['a']['combat'],0);self.assertEqual(c['a']['buy'],20);self.assertEqual(c['a']['sell'],0);v,c=overlay(data,True,'ore');self.assertEqual(c['b']['xenon'],9);self.assertEqual(c['a']['xenon'],5)
    def test_incident_identity(self):
        b=sample();a=copy.deepcopy(b);a['game_seconds']+=60;r=b['player_ships'][0];r['sector_macro']='sector_a';r['commander_code']='AES-095';r['orders']=[{'order':'Escort'}];a['player_ships']=[];i=incidents(b,a);self.assertEqual(i[0]['code'],r['code']);self.assertEqual(i[0]['sector'],'sector_a');self.assertEqual(i[0]['orders'],['Escort']);self.assertEqual(incidents(a,b),[]);a['player_ships']=[dict(r,id='different')];self.assertEqual(incidents(b,a),[])
