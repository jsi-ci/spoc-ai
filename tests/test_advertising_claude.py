"""Claude advertising: source-only staging, original ledger audit, fresh report verification."""
import importlib.util,json,sys,tempfile,unittest,zipfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import load_json,sha256,problem_path
from advertising import CID,active,vector,input_hashes
from advertising_claude_execute import stage

class TestClaudeAdvertising(unittest.TestCase):
    def setUp(self):self.c=problem_path(CID,'main');self.m=self.c/'claude'
    def test_solution_and_manifest(self):
        x=load_json(self.m/'solution.json');d=load_json(self.m/'evidence/best_solution.json')
        self.assertEqual(x,d['decision_vector']);self.assertEqual(x,vector(d['orbit_phase']))
        self.assertTrue(np.array_equal(np.load(self.m/'evidence/best_x.npy'),x))
        self.assertEqual(len(active(x)),28);self.assertEqual(sum(v>0 for v in x[:779]),22)
    def test_source_only_stage(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as td:
            work,sources=stage(self.c,Path(td))
            self.assertTrue((work/'luna_opt.py').exists())
            self.assertFalse(any(work.rglob('best_solution.json')));self.assertFalse(any(work.rglob('*.npy')));self.assertFalse(any(work.rglob('evaluations.csv')))
            self.assertEqual(sha256(work/'official/lta_udp.py'),input_hashes(self.c)['official/esa_udp.py'])
            self.assertTrue(all(sha256(work/r['path'])==r['sha256'] for r in sources))
    def test_ledger(self):
        a=load_json(self.m/'log-audit.json');b=load_json(self.m/'final-ledger-replay-audit.json')
        self.assertEqual(a['total_rows'],54705);self.assertEqual(a['distinct_unordered_fleets'],54687);self.assertEqual(a['final_run_rows'],2916)
        self.assertEqual(a['official_internal_disagreements_by_stage'],{'exploration (C++ prototype)':1121})
        self.assertEqual(a['sample_same_feasible'],a['official_replay_sample_count'])
        self.assertEqual(a['arithmetic_disagreement_evaluations'],[])
        self.assertTrue(a['merged_final_rows_match']);self.assertEqual(b['same_feasible'],2916);self.assertEqual(b['rows_beyond_csv_rounding'],[])
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    def test_quick_receipt(self):
        directory=ROOT/'runs/archived-evidence/v37/results/reproductions'/CID/'main/claude'
        with zipfile.ZipFile(directory/'claude-quick-run-report.zip') as z:
            r=json.loads(z.read('run.json'));x=json.loads(z.read('solution.json'))
        self.assertTrue(r['quick']);self.assertFalse(r['historical_search_inputs_used']);self.assertEqual(len(active(x)),29)
        self.assertEqual(r['settings']['time_seconds'],120)
        a=load_json(directory/'claude-quick-run-report.audit.json')
        self.assertTrue(a['reported_result_matches'] and a['reported_stage_summary_consistent'] and a['recomputed_result']['feasible'])
        self.assertFalse(a['comparison']['same_official_fitness'])
    @unittest.skipUnless(importlib.util.find_spec('heyoka') is not None,'Heyoka environment not present')
    def test_independent_official(self):
        from advertising import audit_vector,summary
        r=summary(audit_vector(self.c,load_json(self.m/'solution.json')))
        self.assertEqual(r['official_fitness'],28);self.assertEqual(r['mse'],0.04981549815498155)
        self.assertTrue(r['feasible'] and r['mse_agrees'] and r['score_agrees'])
if __name__=='__main__':unittest.main()
