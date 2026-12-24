import copy,tempfile,unittest
from pathlib import Path
from tests.test_history import sample
from galactic_intelligence.adviser import briefing,Actions,markdown
from galactic_intelligence.history import History
from galactic_intelligence.strategic_adviser import recommendations,ranked,answer

class StrategicAdviserTests(unittest.TestCase):
    def test_empty_and_history(self):
        s=sample();self.assertEqual(recommendations(s,briefing(s)),[])
        a=sample(7200);a['player_credits']+=100
        rows=recommendations(a,briefing(a,s),s);self.assertEqual([r['key'] for r in rows],['cash']);self.assertIn('+100 Cr',rows[0]['evidence'])
    def test_priority_and_objective(self):
        rows=[dict(key='a',category='economy',priority='Review'),dict(key='b',category='military',priority='Opportunity'),dict(key='c',category='economy',priority='Check first')]
        self.assertEqual([x['key'] for x in ranked(rows,'Military dominance')],['c','b','a']);self.assertEqual([x['key'] for x in answer(rows,'Which fleet issues should I review?','Military dominance')],['b'])
    def test_stock_evidence(self):
        s=sample();st=s['player_stations'][0];macro='prod_ter_computronicsubstrate_macro';st.update(production=[{'module':macro,'state':'producing'}],modules=[{'class':'production','macro':macro}],cargo={'ore':100})
        old=copy.deepcopy(s);rows=recommendations(s,briefing(s));r=next(r for r in rows if r['ware']=='ore');self.assertEqual(r['priority'],'Check first');self.assertEqual(r['station'],'A');self.assertEqual(r['basis'],'Scenario estimate');self.assertIn('100 stock',r['evidence']);self.assertEqual(s,old)
    def test_missing_ship_and_campaign(self):
        b=sample();a=sample(7200);a['player_ships']=[];a['player_ship_component_count']=0;r=next(r for r in recommendations(a,briefing(a,b),b) if r['route']=='incidents');self.assertEqual(r['target'],'B');self.assertIn('absent',r['meaning']);self.assertIn('confirm whether',r['action'])
    def test_visible_market_and_blueprint_unknown(self):
        s=sample();s['strategic']={'sectors':[dict(macro='sector1',known=True,owner='player',contested='1'),dict(macro='hidden',known=False,owner='xenon')],'fleet':[],'blueprints':['module_gen_prod_ore_01'],'blueprints_seen':True,'offers':[dict(sector='sector1',owner='argon',known=True,ware='ore',side='buy',amount=100),dict(sector='hidden',owner='argon',known=True,ware='ore',side='buy',amount=999)]};s['player_stations'][0]['sector_macro']='sector1'
        rows=recommendations(s,briefing(s));r=next(r for r in rows if r['route']=='market');self.assertIn('100 buy',r['evidence']);self.assertNotIn('999',r['evidence']);self.assertTrue(any(r['route']=='sector' for r in rows));self.assertTrue(any(r['key']=='fabrication-data' for r in rows))
    def test_action_link_persistence_and_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'db';h=History(path);b=sample();a=sample(7200);a['player_credits']+=100;i,_=h.add(b);h.add(a);rec=recommendations(a,briefing(a,b),b)[0];act=Actions(h);j=act.add(i,'Review cash',recommendation=rec);self.assertEqual(act.add(i,'Review cash',recommendation=rec),j);h.close();h=History(path);act=Actions(h);r=act.list(b['campaign_guid'])[0];self.assertEqual(r['recommendation'],rec);self.assertIn('+100',act.assess(r,a));self.assertEqual(act.list('another'),[]);act.status(j,b['campaign_guid'],'Closed');self.assertEqual(act.list(b['campaign_guid'])[0]['status'],'Closed');h.close()
    def test_export(self):
        b=sample();a=sample(7200);d=briefing(a,b);d['recommendations']=recommendations(a,d,b);self.assertIn('Strategic recommendations',markdown(d));self.assertIn('Evidence (Observed change)',markdown(d))
if __name__=='__main__':unittest.main()
