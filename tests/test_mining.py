"""Integrity, route representation, historical log and fresh-execution checks."""
import csv,importlib.util,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import problem_path,load_json,sha256
from mine_the_belt import CHALLENGE,EVAL_SHA,DATA_SHA,full_vector,route,audit_vector,load_official
C=problem_path(CHALLENGE)
class MiningTest(unittest.TestCase):
    def test_original_integrity(self):
        for row in load_json(C/'provenance-manifest.json')['files']:
            self.assertEqual(sha256(C/row['repository_path']),row['sha256'])
        self.assertEqual(sha256(C/'problem/mine_the_belt_official.py'),EVAL_SHA)
        self.assertEqual(sha256(C/'problem/data/spoc/mining/candidates.txt'),DATA_SHA)
    def test_original_vectors(self):
        for m,n in [('chatgpt',60),('claude',54)]:
            v=full_vector(load_json(C/m/'solution.json'))
            self.assertEqual(len(v),30000)
            self.assertEqual(sorted(v[20000:]),list(range(10000)))
            ids,arr,stay=route(v.tolist())
            self.assertEqual(len(ids),n)
            self.assertEqual(arr[0],0)
            self.assertLessEqual(arr[-1],1827)
            self.assertGreater(arr[-1]+stay[-1],1827)
            self.assertTrue(all(b-a-s>=.1 for a,b,s in zip(arr,arr[1:],stay)))
        self.assertEqual(full_vector(load_json(C/'claude/submission-original.json')).tolist(),load_json(C/'claude/solution.json'))
    def test_log_audit_and_convergence(self):
        d=load_json(ROOT/'results/03-mining-log-audit.json')
        self.assertEqual(d['chatgpt']['rows'],12169)
        self.assertEqual(d['chatgpt']['distinct_logged_representations'],10576)
        self.assertEqual(d['chatgpt']['distinct_asteroid_orders'],8656)
        self.assertEqual(d['chatgpt']['best_logged_rows'],[9523,11270,12169])
        self.assertEqual(d['claude']['rows'],1520238)
        self.assertEqual(d['claude']['distinct_logged_representations'],995246)
        self.assertEqual(d['claude']['stage_counts']['official_check'],7)
        with (ROOT/'results/03-mining-convergence.csv').open() as f:
            rows=list(csv.DictReader(f))
        for m in ('chatgpt','claude'):
            r=[x for x in rows if x['model']==m]
            scores=[float(x['best_logged_fitness']) for x in r]
            times=[float(x['elapsed_seconds']) for x in r]
            self.assertTrue(all(b<=a for a,b in zip(scores,scores[1:])))
            self.assertTrue(all(b>=a for a,b in zip(times,times[1:])))
            self.assertEqual(scores[-1],d[m]['best_logged_fitness'])
    @unittest.skipUnless(importlib.util.find_spec('pykep'),'PyKEP environment not present')
    def test_verification_and_deadline(self):
        off=load_official(C)
        v=full_vector(load_json(C/'chatgpt/best-original.json'),off)
        self.assertEqual(v.tolist(),load_json(C/'chatgpt/solution.json'))
        for m,x,cut in [('chatgpt',-11.046300325581022,-10.186467940333689),('claude',-11.396779161129944,-10.5274347458)]:
            r=audit_vector(C,load_json(C/m/'solution.json'))
            self.assertTrue(r['feasible'])
            self.assertAlmostEqual(r['official_fitness'],x,places=7)
            self.assertAlmostEqual(r['independent_full_route_fitness'],x,places=7)
            self.assertAlmostEqual(r['fitness_if_harvest_truncated_at_day_1827'],cut,places=7)
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    @unittest.skipUnless(importlib.util.find_spec('pykep'),'PyKEP environment not present')
    def test_full_execution_report(self):
        from verify_run import verify_report
        p=ROOT/'runs/archived-evidence/v37/results/reproductions/03-mining/main/chatgpt/full-run-report.zip'
        result,ok=verify_report(p)
        self.assertTrue(ok)
        self.assertFalse(result['reported_quick'])
        self.assertTrue(result['comparison']['same_active_schedule'])
        self.assertEqual(result['comparison']['official_fitness_difference'],0)
if __name__=='__main__':unittest.main()
