import unittest,tempfile,copy
from pathlib import Path
from galactic_intelligence.parser import parse_save
from galactic_intelligence.history import History,validate
from tests.test_history import sample
from galactic_intelligence.strategic import role,military,market,Collector

XML=b'''<savegame><info><save name="Fixture"/><game id="X4" version="900" time="3600" guid="test"/><player name="Tester" money="100"/></info><universe><component class="sector" macro="sector_a" owner="argon" known="1" contested="1"><component class="station" id="a" owner="argon" known="1"><trade><offers><production><trade id="t1" buyer="a" ware="ore" amount="80"/><trade id="t1" buyer="a" ware="ore" amount="80"/><trade id="t2" seller="a" ware="ore" amount="10"/><trade id="t3" buyer="a" ware="ore" amount="999" flags="buyercargovirtual"/><trade id="t4" buyer="a" ware="ore" amount="999" flags="supplies"/><trade id="t5" buyer="different" ware="ore" amount="999"/></production></offers></trade><component class="ship_m" owner="argon" macro="ship_arg_m_frigate_01_a_macro" known="1"/></component></component><component class="sector" macro="sector_b" owner="xenon"><component class="station" id="b" owner="xenon"><trade><offers><production><trade id="t6" buyer="b" ware="ore" amount="100"/></production></offers></trade></component><component class="ship_xl" owner="xenon" macro="ship_xen_xl_destroyer_01_a_macro" known="1"/></component><component class="player" owner="player"><blueprints><blueprint ware="module_gen_prod_microchips_01"/><blueprint ware="module_gen_prod_microchips_01"/></blueprints></component><component class="npc" owner="argon"><blueprints><blueprint ware="not_owned"/></blueprints></component></universe></savegame>'''

class StrategicTests(unittest.TestCase):
    def test_extract_and_filter(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.xml';p.write_bytes(XML);s=parse_save(p);data=s['strategic'];self.assertEqual(p.read_bytes(),XML)
        self.assertEqual(len(data['sectors']),2);self.assertEqual(data['sectors'][0]['contested'],'1')
        self.assertEqual(market(data)['ore'],{'buy':80,'sell':10});self.assertEqual(market(data,True)['ore']['buy'],180);self.assertEqual(market(data,True,'sector_b')['ore']['buy'],100)
        self.assertEqual(military(data)['argon']['combat'],1);self.assertNotIn('xenon',military(data));self.assertEqual(military(data,True)['xenon']['destroyer'],1)
        self.assertEqual(data['blueprints'],['module_gen_prod_microchips_01']);self.assertEqual(data['blueprint_sources'],{'player':1})
    def test_gate_reciprocity(self):
        fixture=XML.replace(b'<component class="station" id="a"',b'<component class="gate" id="g1" code="G1" known="1"><connections><connection id="l1"><connected connection="l2"/></connection></connections></component><component class="station" id="a"').replace(b'<component class="station" id="b"',b'<component class="gate" id="g2" code="G2"><connections><connection id="l2"><connected connection="l1"/></connection></connections></component><component class="station" id="b"')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.xml';p.write_bytes(fixture);links=parse_save(p)['strategic']['gate_links'];self.assertEqual(len(links),1);self.assertEqual({links[0]['a'],links[0]['b']},{'sector_a','sector_b'});self.assertFalse(links[0]['known']);p.write_bytes(fixture.replace(b'connection="l1"',b'connection="bad"'));self.assertEqual(parse_save(p)['strategic']['gate_links'],[])
    def test_roles(self):
        self.assertEqual(role('ship_ter_l_miner_solid_01_a_macro'),'miner');self.assertEqual(role('ship_xen_xl_destroyer_01_a_macro'),'destroyer');self.assertEqual(role('ship_arg_m_trans_container_01_a_macro'),'trans');self.assertEqual(role('nonsense_fighter'),'unknown')
    def test_upgrade_dedup_and_variant(self):
        with tempfile.TemporaryDirectory() as d:
            h=History(Path(d)/'db');old=sample();i,_=h.add(old);s=copy.deepcopy(old);s.update(parser_version='0.4.0',strategic=Collector().result());self.assertEqual(h.add(s),(i,False));self.assertIn('strategic',h.get(i));self.assertEqual(h.add(old),(i,False));self.assertIn('strategic',h.get(i));self.assertEqual(h.add(s),(i,False));v=copy.deepcopy(s);v['strategic']['blueprints']=['other'];j,new=h.add(v);self.assertTrue(new);self.assertEqual(h.add(v),(j,False));self.assertEqual(len(h.list()),2);h.close()
    def test_invalid_schema(self):
        s=sample();s['strategic']={'schema':1};
        with self.assertRaises(ValueError):validate(s)
if __name__=='__main__':unittest.main()
