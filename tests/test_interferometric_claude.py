"""Static integrity checks on Claude's archived solutions and run receipts."""
import hashlib,json,sys,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import load_json,problem_path
CID='08-interferometric-mission'
class TestClaudeInterferometric(unittest.TestCase):
    def test_archived_scores_and_sampled_logs(self):
        for pid,n,count in [('tiny',30,49810432),('dro',240,2241729280),('halo',240,2452557568)]:
            p=problem_path(CID,pid)/'claude';a=load_json(p/'log-audit.json');r=load_json(p/'official-verification.json');o=load_json(p/'original-best.json')
            self.assertEqual(len(o['x']),n);self.assertEqual(o['x'],load_json(p/'solution.json'))
            self.assertAlmostEqual(o['fitness'],r['official_fitness'],places=14);self.assertTrue(r['feasible']);self.assertTrue(r['aggregation_matches'])
            self.assertEqual(a['reported_accelerated_evaluations'],count);self.assertEqual(len(a['official_replays']),4)
            self.assertTrue(all(v['matches'] for v in a['official_replays']));self.assertFalse(a['sample_disagreements'])
            self.assertLess(a['rows'],count)
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    def test_documented_run_receipts(self):
        for pid in ('tiny','dro','halo'):
            target=ROOT/'runs/archived-evidence/v37/results/reproductions'/CID/pid/'claude'
            with zipfile.ZipFile(target/('full-run-report.zip' if pid=='tiny' else 'quick-run-report.zip')) as z:
                d=json.loads(z.read('run.json'));x=z.read('solution.json')
                self.assertEqual(d['quick'],pid!='tiny');self.assertEqual(d['status'],'completed_full')
                self.assertEqual(d['solution_sha256'],hashlib.sha256(x).hexdigest())
                self.assertFalse(d['historical_search_inputs_used'])
                self.assertEqual(len(d['stages']),1 if pid=='tiny' else 2)
                self.assertTrue(d['result']['aggregation_matches'])
                if pid=='tiny':self.assertTrue(d['comparison']['same_official_fitness'])
                else:self.assertTrue(d['stages'][1]['regenerated_initial_state'])
if __name__=='__main__':unittest.main()
