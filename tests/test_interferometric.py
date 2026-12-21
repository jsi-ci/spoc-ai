"""Static checks for original-source integrity and exact selected-chain receipts."""
import csv,hashlib,json,sys,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import load_json,sha256,problem_path
CID='08-interferometric-mission'
class TestInterferometric(unittest.TestCase):
    def test_exact_vectors_and_source_integrity(self):
        for pid,n in [('tiny',30),('dro',240),('halo',240)]:
            c=problem_path(CID,pid);m=c/'chatgpt';x=load_json(m/'solution.json')
            self.assertEqual(len(x),n)
            self.assertEqual(x,load_json(m/'original-best.json')['decisionVector'])
            for row in load_json(c/'provenance-manifest.json')['files']:
                self.assertEqual(sha256(c/row['repository_path']),row['sha256'])
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    def test_full_execution_matches_original_selected_chain(self):
        for pid,count in [('tiny',7),('dro',38354),('halo',37633)]:
            c=problem_path(CID,pid);m=c/'chatgpt';original=load_json(m/'solution.json')
            with zipfile.ZipFile(ROOT/'runs/archived-evidence/v37/results/reproductions'/CID/pid/'chatgpt/full-run-report.zip') as z:
                d=json.loads(z.read('run.json'));b=z.read('solution.json')
                self.assertEqual(d['status'],'completed_full')
                self.assertEqual(hashlib.sha256(b).hexdigest(),d['solution_sha256'])
                self.assertEqual(json.loads(b),original)
                self.assertFalse(d['historical_search_inputs_used'])
                self.assertFalse(d['original_solution_used_as_search_input'])
                self.assertEqual(d['logged_search_evaluations'],count)
                self.assertTrue(d['comparison']['same_grid'])
                self.assertTrue(d['comparison']['same_official_fitness'])
                if pid!='tiny':
                    self.assertTrue(d['stages'][0]['first_stage_initial_grid_absent'])
                    self.assertTrue(all(x['all_used_arrays_match'] for x in d['matrix_summary'].values()))
                rows=load_json(ROOT/'runs/archived-evidence/v37'/m.relative_to(ROOT)/'stage-content-audit.json')
                self.assertEqual(sum(r['search_records'] for r in rows),count)
                self.assertTrue(all(r['original_search_records_match'] and r['original_model_repeat_records_match'] for r in rows))
    def test_tiny_bound_and_shared_timing(self):
        c=problem_path(CID,'tiny');r=load_json(c/'chatgpt/official-verification.json')
        self.assertTrue(r['pair_bound_attained']);self.assertEqual(r['official_fitness'],-63/441)
        self.assertEqual([x['distinct_nonzero_baselines'] for x in r['epochs']],[30]*3)
        with (ROOT/'results/challenge-timing.csv').open(newline='') as f:
            rows=[r for r in csv.DictReader(f) if r['challenge']==CID and r['model']=='chatgpt']
        self.assertEqual(len(rows),1);self.assertEqual(float(rows[0]['total_elapsed_seconds']),920.479)
        with (ROOT/'results/summary.csv').open(newline='') as f:
            rows=[r for r in csv.DictReader(f) if r['challenge']==CID and r['model']=='chatgpt']
        self.assertEqual(len(rows),3);self.assertTrue(all(not r['total_elapsed_seconds'] for r in rows))
if __name__=='__main__':unittest.main()
