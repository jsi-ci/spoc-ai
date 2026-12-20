"""Integrity, approximation-set aggregation and Trappist adapter regressions."""
import csv,importlib.util,math,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from common import problem_path,load_json,sha256
from trappist_tour import CHALLENGE,EVAL_SHA,vectors,bounds_ok,negative_hv,audit_set
C=problem_path(CHALLENGE)
class TrappistTest(unittest.TestCase):
 def test_original_integrity(self):
  for row in load_json(C/'provenance-manifest.json')['files']:
   self.assertEqual(sha256(C/row['repository_path']),row['sha256'])
  self.assertEqual(sha256(C/'problem/trappist_tour_udp.py'),EVAL_SHA)
 def test_aggregation(self):
  self.assertEqual(negative_hv([(1000,2000)]),-3000000)
  self.assertEqual(negative_hv([(1000,2000),(2000,1000),(1300,2300),(1000,2000)]),-3500000)
  self.assertEqual(negative_hv([(2500,100),(3000,100),(10,4000)]),0.)
 def test_original_recorded_fronts(self):
  for m in ('chatgpt','claude'):
   x=vectors(load_json(C/m/'solutions.json'));self.assertEqual(len(x),100);self.assertTrue(all(bounds_ok(v) for v in x))
   with (C/m/'front.csv').open() as f:pts=[(float(r['delta_v_m_s']),float(r['time_days'])) for r in csv.DictReader(f)]
   self.assertAlmostEqual(negative_hv(pts),load_json(C/m/'metadata.json')['result']['official_fitness'],places=6)
 def test_capped_convergence(self):
  with (ROOT/'results/02-trappist-tour-convergence.csv').open() as f:rows=list(csv.DictReader(f))
  for m in ('chatgpt','claude'):
   r=[x for x in rows if x['model']==m];scores=[float(x['official_fitness_from_recorded_objectives']) for x in r]
   self.assertTrue(all(b<=a+1e-6 for a,b in zip(scores,scores[1:])))
   self.assertAlmostEqual(scores[-1],load_json(C/m/'metadata.json')['result']['official_fitness'],places=3)
 def test_historical_log_statistics(self):
  a=load_json(ROOT/'results/02-trappist-tour-log-audit.json')
  self.assertEqual(a['claude']['distinct_logged_vectors'],120104)
  self.assertEqual(a['claude']['repeated_vector_rows'],31816)
  self.assertEqual(a['claude']['feasible_rows_outside_reference'],9560)
  self.assertEqual(a['claude']['first_logged_final_vector_phase_counts'],{'hvopt':95,'mbh':3,'spread':2})
  for m,n in [('chatgpt',489),('claude',10601)]:
   self.assertEqual(a[m]['first_capped_leaderboard_crossing']['evaluation'],n)
   self.assertLess(a[m]['first_capped_leaderboard_crossing']['official_fitness_from_recorded_objectives'],-5870436.818)
 @unittest.skipUnless(importlib.util.find_spec('pykep') and importlib.util.find_spec('pygmo'),'Trappist Conda dependencies not present')
 def test_official_verification(self):
  for m in ('chatgpt','claude'):
   r=audit_set(C,load_json(C/m/'solutions.json'))
   self.assertTrue(r['feasible'] and r['aggregation_matches']);self.assertEqual(r['nondominated_count'],100)
   self.assertAlmostEqual(r['official_fitness'],load_json(C/m/'metadata.json')['result']['official_fitness'],places=3)
if __name__=='__main__':unittest.main()
