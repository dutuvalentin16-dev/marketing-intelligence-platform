import copy,json,tempfile,unittest
from pathlib import Path
from marketing.pipeline import build,generate,experiment,experiment_stats,wilson,validate,render

class PipelineTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.data=build();cls.sessions,cls.media=generate()
 def test_valid(self):self.assertTrue(validate(self.data))
 def test_deterministic(self):self.assertEqual(self.data,build())
 def test_grain(self):self.assertEqual(len(self.data['daily']),540)
 def test_days(self):self.assertEqual(len({r['day'] for r in self.data['daily']}),90)
 def test_campaigns(self):self.assertEqual(len({r['campaign'] for r in self.data['daily']}),6)
 def test_source_revenue(self):self.assertEqual(sum(r[8] for r in self.sessions),self.data['baseline']['revenue_cents'])
 def test_source_spend(self):self.assertEqual(sum(r[6] or 0 for r in self.media),self.data['baseline']['spend_cents'])
 def test_source_sessions(self):self.assertEqual(len(self.sessions),self.data['baseline']['sessions'])
 def test_source_purchases(self):self.assertEqual(sum(r[7] for r in self.sessions),self.data['baseline']['purchases'])
 def test_new_buyers(self):self.assertEqual(len({r[1] for r in self.sessions if r[7]}),self.data['baseline']['new_buyers'])
 def test_source_flags(self):self.assertTrue(all(r[4]>=r[5]>=r[6]>=r[7]>=r[9] for r in self.sessions))
 def test_unmeasured_costs(self):self.assertTrue(all(r['spend_cents'] is None for r in self.data['daily'] if r['channel'] in ('Organic','Email')))
 def test_paid_costs(self):self.assertTrue(all(r['spend_cents']>0 for r in self.data['daily'] if r['channel'].startswith('Paid')))
 def test_cohort_counts(self):self.assertEqual(sum(r['buyers'] for r in self.data['cohorts']),self.data['baseline']['buyers'])
 def test_cohort_right_censoring(self):self.assertEqual([len(r['retained']) for r in self.data['cohorts']],[3,2,1])
 def test_independent_cohort_reconciliation(self):
  from collections import defaultdict
  people=defaultdict(set)
  for r in self.sessions:
   if r[7]:people[r[1]].add(r[2][:7])
  for c in self.data['cohorts']:
   cohort=[v for v in people.values() if min(v)==c['month']]
   months=['2026-01','2026-02','2026-03'];self.assertEqual(c['retained'],[sum(m in v for v in cohort) for m in months[months.index(c['month']):]])
 def test_duplicate_grain_rejected(self):
  d=copy.deepcopy(self.data);d['daily'].append(d['daily'][0]);self.assertRaises(ValueError,validate,d)
 def test_tampered_revenue_rejected(self):
  d=copy.deepcopy(self.data);d['daily'][0]['revenue_cents']+=1;self.assertRaises(ValueError,validate,d)
 def test_tampered_funnel_rejected(self):
  d=copy.deepcopy(self.data);d['daily'][0]['cart']=999999;self.assertRaises(ValueError,validate,d)
 def test_no_visitor_ids_public(self):self.assertFalse(any(k in json.dumps(self.data) for k in ('"visitor"','"subject"','"user_id"','"email"')))
 def test_public_renderer_rejects_modified_metadata(self):
  d=copy.deepcopy(self.data);d['meta']['mode']='unknown'
  with tempfile.TemporaryDirectory() as t:
   self.assertRaisesRegex(ValueError,'canonical synthetic',render,d,Path(t)/'output');self.assertFalse((Path(t)/'output').exists())
 def test_rendered_snapshot(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);render(self.data,p);self.assertEqual(json.loads((p/'snapshot.json').read_text()),self.data)
   self.assertIn('"mode":"synthetic demo"',(p/'index.html').read_text())
   import csv
   with (p/'campaign_daily.csv').open() as f: rows=list(csv.DictReader(f))
   self.assertEqual(len(rows),540);self.assertEqual(sum(int(r['revenue_cents']) for r in rows),self.data['baseline']['revenue_cents'])

class ExperimentTests(unittest.TestCase):
 def test_subjects(self):self.assertEqual(len({r[0] for r in experiment()}),2800)
 def test_balanced(self):self.assertEqual(sum(r[1]=='A' for r in experiment()),1400)
 def test_known_null(self):
  arms=[{'n':100,'converted':10},{'n':100,'converted':10}];r=experiment_stats(arms);self.assertEqual(r['p_value'],1);self.assertEqual(r['difference'],0);self.assertLess(r['ci95'][0],0);self.assertGreater(r['ci95'][1],0)
 def test_known_effect(self):
  r=experiment_stats([{'n':1000,'converted':100},{'n':1000,'converted':150}]);self.assertAlmostEqual(r['difference'],.05);self.assertAlmostEqual(r['p_value'],.000723,places=5);self.assertGreater(r['ci95'][0],0)
 def test_zero_baseline(self):self.assertIsNone(experiment_stats([{'n':100,'converted':0},{'n':100,'converted':5}])['relative_lift'])
 def test_wilson_bounds(self):
  self.assertAlmostEqual(wilson(0,100)[0],0);self.assertAlmostEqual(wilson(100,100)[1],1)
 def test_invalid_arm(self):self.assertRaises(ValueError,experiment_stats,[{'n':0,'converted':0},{'n':100,'converted':5}])
