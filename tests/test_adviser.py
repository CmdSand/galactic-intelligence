import copy,hashlib,tempfile,unittest
from pathlib import Path
from galactic_intelligence.history import History,fingerprint
from tests.test_history import sample
from galactic_intelligence.adviser import briefing,markdown,Actions,previous_checkpoint
from galactic_intelligence.reference import read_reference,sector_name,blueprint_label,reference_files

class AdviserTests(unittest.TestCase):
    def test_briefing_and_prior(self):
        b,a=sample(),sample(7200);a['player_credits']+=100
        d=briefing(a,b);self.assertEqual(d['comparison']['delta']['combined'],100);self.assertFalse(d['strategic_available']);self.assertIn('not profit',markdown(d))
        with self.assertRaises(ValueError):briefing(a,a)
    def test_action_persistence_and_assessment(self):
        b,a=sample(),sample(7200);a['player_stations'][0]['cargo']['ore']=40
        with tempfile.TemporaryDirectory() as tmp:
            h=History(Path(tmp)/'db');i,_=h.add(b);act=Actions(h);j=act.add(i,'Increase ore','A','ore');self.assertIn('10 → 40',act.assess(act.list(b['campaign_guid'])[0],a));self.assertIn('later',act.assess(act.list(b['campaign_guid'])[0],b));act.status(j,b['campaign_guid'],'Closed');h.close();h=History(Path(tmp)/'db');act=Actions(h);self.assertEqual(act.list(b['campaign_guid'])[0]['status'],'Closed');self.assertEqual(len(h.list()),1);h.close()
    def test_ambiguous_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            h=History(Path(tmp)/'db');s=sample();h.add(s);v=copy.deepcopy(s);v['player_credits']+=10;h.add(v);self.assertIsNone(previous_checkpoint(h,sample(7200)));h.close()
    def test_reference_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);(r/'t').mkdir();(r/'libraries').mkdir();(r/'t'/'0001-L044.xml').write_text('<language><page id="1"><t id="1">Example</t><t id="2">{1,1} Sector</t><t id="3">{1,3}</t></page></language>');(r/'libraries'/'mapdefaults.xml').write_text('<defaults><dataset macro="Test_Sector_macro"><properties><identification name="{1,2}"/></properties></dataset><dataset macro="Bad_Sector_macro"><properties><identification name="{1,3}"/></properties></dataset></defaults>');(r/'libraries'/'wares.xml').write_text('<wares><ware id="ship_test" name="Test ship"><component ref="ship_test_macro"/></ware></wares>');d=read_reference(r);self.assertEqual(d['sectors'],{'test_sector_macro':'Example Sector'});self.assertEqual(d['ships'],{'ship_test_macro':'Test ship'});self.assertEqual(sector_name({'macro':'test_sector_macro'},d),'Example Sector');self.assertEqual(blueprint_label('ship_test',d),'Test ship')
    def test_cat_member_and_checksum(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);data=b'<defaults><dataset macro="Test_Sector_macro"><properties><identification name="Local Sector"/></properties></dataset></defaults>';junk=b'abc';(r/'01.dat').write_bytes(junk+data);(r/'01.cat').write_text(f'other/file {len(junk)} 0 {hashlib.md5(junk).hexdigest()}\nlibraries/mapdefaults.xml {len(data)} 0 {hashlib.md5(data).hexdigest()}\n');self.assertEqual(read_reference(r)['sectors']['test_sector_macro'],'Local Sector');(r/'01.dat').write_bytes(junk+b'x'+data[1:]);self.assertRaises(ValueError,reference_files,r)
    def test_seed_and_unknown(self):
        self.assertEqual(sector_name({'macro':'cluster_31_sector001_macro'}),"Heretic's End");self.assertEqual(sector_name({'macro':'unknown_macro'}),'unknown');self.assertIn('Metallic Microlattice',blueprint_label('module_ter_prod_metallicmicrolattice_01'))

if __name__=='__main__':unittest.main()
