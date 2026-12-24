import unittest,tempfile,copy
from pathlib import Path
from tests.test_industry import REC
from galactic_intelligence.industry import chain
from tests.test_history import sample
from galactic_intelligence.history import History
from galactic_intelligence.presentation import dependency_graph,history_points

class PresentationTests(unittest.TestCase):
    def test_shared_graph(self):
        rows=chain(REC,REC[0],1,'default');depths,edges=dependency_graph(rows,REC,REC[0]);self.assertEqual(len(depths),5);self.assertEqual(depths['shared'],2);self.assertEqual(depths['ore'],3);self.assertIn(('shared','left',4),edges);self.assertIn(('shared','right',4),edges);self.assertIn(('ore','shared',5),edges);self.assertEqual(len(edges),5)
    def test_selected_recipe(self):
        rows=chain(REC,REC[0],1,'teladi');depths,edges=dependency_graph(rows,REC,REC[0]);self.assertIn(('silicon','shared',7),edges);self.assertNotIn('ore',depths)
    def test_history_scope_variants(self):
        with tempfile.TemporaryDirectory() as td:
            h=History(Path(td)/'db');a=sample();b=sample(7200);c=sample(10800);d=copy.deepcopy(b);d['player_credits']+=1;other=copy.deepcopy(a);other['campaign_guid']='other';other['player_credits']+=2
            for s in (a,b,c,d,other):h.add(s)
            pts=history_points(h,b);self.assertEqual(len(pts),3);self.assertEqual(sum(p['variant'] for p in pts),2);self.assertEqual(len(history_points(h,b,2)),2);h.close()
