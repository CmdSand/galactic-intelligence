"""Run with python -m unittest -v. Optional real-save regression via test_campaign.py."""
import gzip
import tempfile
import unittest
from pathlib import Path
from galactic_intelligence.parser import parse_save

FIXTURE = b'''<savegame><info><save name="Fixture"/><game id="X4" version="900" time="3600" guid="test"/><player name="Tester" money="100"/></info><universe><component class="sector" macro="test_sector"><connections><connection><component class="station" owner="player" id="s1" code="AAA-001" macro="station_test" name="Test station"><account own="1" amount="30"/><overrides><buy><ware ware="ore" amount="50000"/></buy><sell><ware ware="ore"/></sell></overrides><trade><offers><production><trade buyer="s1" ware="ore" amount="0"/></production></offers></trade><construction><sequence><entry id="planned" macro="dockarea_test"/></sequence></construction><connections><connection connection="subordinates" id="x"><connected connection="y"/></connection><connection connection="modules"><component class="storage"><cargo><ware ware="ore" amount="200"/></cargo></component></connection><connection connection="modules"><component class="storage"><cargo><ware ware="ore" amount="300"/></cargo></component></connection><connection connection="modules"><component class="production" macro="prod_test"><production state="producing"><queue ware="test"/></production></component></connection><connection connection="modules"><component class="pier" macro="pier_test"><connections><connection><component class="ship_m" owner="player" id="ship1" code="BBB-002" macro="ship_test"><subordinate group="2"/><orders><order order="MiningRoutine" failed="1"/><failed message="No buyers found in range."/></orders><connections><connection connection="commander" id="y"><connected connection="x"/></connection><connection><component class="storage"><cargo><ware ware="ore" amount="90"/></cargo></component></connection></connections></component></connection><connection><component class="ship_m" owner="argon" id="ship2"><connections><connection><component class="storage"><cargo><ware ware="ore" amount="700"/></cargo></component></connection></connections></component></connection></connections></component></connection></connections></component></connection></connections></component></universe></savegame>'''

class ParserTests(unittest.TestCase):
    def test_gzip_and_plain(self):
        with tempfile.TemporaryDirectory() as d:
            for ext,content in [('xml',FIXTURE),('xml.gz',gzip.compress(FIXTURE))]:
                path=Path(d)/('fixture.'+ext);path.write_bytes(content); x=parse_save(path)
                self.assertEqual(path.read_bytes(),content)
                self.assertEqual(x['player_credits'],100)
                self.assertEqual(x['player_ship_component_count'],1)
                s=x['player_stations'][0]; ship=x['player_ships'][0]
                self.assertEqual(s['cargo'],{'ore':500})
                self.assertEqual(ship['cargo'],{'ore':90})
                self.assertEqual(ship['commander_code'],'AAA-001')
                self.assertEqual(s['buy_overrides'],{'ore':50000})
                self.assertEqual(s['offers'][0]['amount'],'0')
                self.assertEqual(s['sell_overrides'],{'ore':0})
                self.assertEqual(s['production'][0]['state'],'producing')
                self.assertEqual(s['planned_modules'][0]['macro'],'dockarea_test')
                self.assertFalse(any(m.get('class')=='dockarea' for m in s['modules']))
    def test_invalid_and_dtd(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'invalid.xml'
            for raw in (b'<other/>',b'<!DOCTYPE x [<!ENTITY y "a">]><x>&y;</x>'):
                p.write_bytes(raw)
                with self.assertRaises(ValueError):parse_save(p)

if __name__=='__main__':unittest.main()
