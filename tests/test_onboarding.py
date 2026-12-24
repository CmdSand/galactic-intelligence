import tempfile,unittest
from pathlib import Path
from galactic_intelligence.onboarding import discover_games,discover_saves,documents_roots,steam_libraries,path_inside

class DiscoveryTests(unittest.TestCase):
    def test_steam_secondary_library(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve(); steam=root/'Steam';lib=root/'Other';(steam/'steamapps').mkdir(parents=True);(steam/'steamapps'/'libraryfolders.vdf').write_text('"libraryfolders" { "1" { "path" "'+str(lib)+'" } }');game=lib/'steamapps'/'common'/'X4 Foundations';game.mkdir(parents=True);(game/'X4.exe').touch();self.assertEqual(discover_games([steam]),[game]);self.assertEqual(discover_games([],extra=[game,game]),[game]);self.assertEqual(steam_libraries([steam]),[steam,lib])
    def test_multiple_profiles_and_onedrive(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve();docs=root/'Documents';cloud=root/'Cloud'/'Documents';f=docs/'Egosoft'/'X4'/'profile1'/'save';g=cloud/'Egosoft'/'X4'/'profile2'/'save';f.mkdir(parents=True);g.mkdir(parents=True);a=f/'quicksave.xml.gz';b=g/'save_001.xml';a.touch();b.touch();(f/'random.xml').touch();(f/'quicksave.xml.gz.tmp').touch();self.assertEqual(set(discover_saves(documents_roots(root,{'OneDrive':str(root/'Cloud')}))),{a,b});self.assertEqual(discover_saves([root/'absent']),[])
    def test_manual_and_protection(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td).resolve();f=p/'custom';f.mkdir();s=f/'autosave_03.xml.gz';s.touch();self.assertEqual(discover_saves([],extra=[f,f]),[s]);self.assertTrue(path_inside(s,[f]));self.assertFalse(path_inside(p/'custom2'/'x',[f]))

    def test_friendly_save_choices(self):
        import os
        from galactic_intelligence.onboarding import save_choices
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve(); a=root/'one'; b=root/'two';a.mkdir();b.mkdir()
            q=a/'quicksave.xml.gz';q2=b/'quicksave.xml.gz';m=a/'save_001.xml';auto=a/'autosave_03.xml.gz'
            for p,t in [(q,100),(q2,100),(m,200),(auto,150)]:p.touch();os.utime(p,(t,t))
            rows=save_choices([q,m,q2,auto,q,root/'missing'])
            self.assertEqual([r.path for r in rows],[m,auto,q,q2]);self.assertEqual(len({r.label for r in rows}),4)
            self.assertIn('recommended for monitoring',rows[2].label);self.assertIn('Manual save 001',rows[0].label);self.assertIn('Autosave 03',rows[1].label)
            self.assertNotIn(str(root),rows[0].label);self.assertEqual(save_choices([root/'missing']),[])
