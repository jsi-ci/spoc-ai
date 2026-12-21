"""Luna Tomato Advertising provenance, ledger, staging and official evaluation."""
import csv,importlib.util,json,sys,tempfile,unittest,zipfile,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import load_json,sha256,problem_path
from advertising import CID,active,vector,input_hashes
from advertising_execute import stage

class TestAdvertising(unittest.TestCase):
    def setUp(self):
        self.c=problem_path(CID,'main');self.m=self.c/'chatgpt'
    def test_decision_vector_and_provenance(self):
        x=load_json(self.m/'solution.json')
        self.assertEqual(len(x),4674);self.assertEqual(len(active(x)),28);self.assertEqual(vector(active(x)),x)
        self.assertEqual(sum(v>0 for v in x[:779]),22);self.assertEqual(max(x[:779]),3)
        for row in load_json(self.c/'provenance-manifest.json')['files']:
            self.assertEqual(sha256(self.c/row['repository_path']),row['sha256'])
        orig=load_json(ROOT/'challenges'/CID/'original-archive-manifest-chatgpt.json')
        source=next(r for r in orig['files'] if r['archive_member'].endswith('/best_x.json'))
        self.assertEqual(sha256(self.m/'solution.json'),source['sha256'])
    def test_fresh_and_conditional_staging(self):
        for conditional in (False,True):
            with tempfile.TemporaryDirectory(dir=ROOT) as td:
                work,sources=stage(self.c,Path(td),conditional)
                self.assertFalse((work/'best_x.json').exists())
                self.assertFalse((work/'evaluations.csv').exists())
                self.assertFalse(any(work.rglob('seed28-*.txt')))
                self.assertEqual((work/'models/lp28.npz').exists(),conditional)
                self.assertEqual(sorted(p.name for p in (work/'records').glob('*.txt')),['w28_13.txt','w28_14.txt','w28_16.txt'] if conditional else [])
                for r in sources:self.assertEqual(sha256(work/r['path']),r['sha256'])
                for rel,digest in input_hashes(self.c).items():self.assertEqual(sha256(work/rel.removeprefix('official/')),digest)
    def test_original_ledger_audit(self):
        m=load_json(self.m/'metadata.json');a=m['evaluation_log'];r=m['result']
        self.assertEqual(a['total_rows'],2660);self.assertEqual(a['distinct_ordered_vectors'],2499)
        self.assertEqual(a['counts_by_fleet'],{'27':1497,'28':1115,'29':48})
        self.assertEqual(a['feasible_by_fleet'],{'27':0,'28':231,'29':41})
        self.assertEqual(a['selected_evaluation'],2426);self.assertEqual(r['official_fitness'],28)
        self.assertLess(r['mse'],.05);self.assertTrue(m['leaderboard']['score_tie'])
        replay=load_json(self.m/'ledger-replay-audit.json')
        self.assertEqual(replay['rows'],2660);self.assertTrue(all(v==2660 for v in replay['matching_rows_by_field_excluding_elapsed'].values()))
        self.assertEqual(replay['max_abs_score_difference'],0);self.assertEqual(replay['max_abs_mse_difference'],0)
        with (self.m/'signal.csv').open() as f:rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),2710)
        self.assertAlmostEqual(sum(float(row['squared_error']) for row in rows)/len(rows),r['mse'],places=14)
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    def test_conditional_run(self):
        d=ROOT/'runs/archived-evidence/v37/results/reproductions'/CID/'main/chatgpt'
        with zipfile.ZipFile(d/'conditional-run-report.zip') as z:
            r=json.loads(z.read('run.json'));x=json.loads(z.read('solution.json'))
            self.assertEqual(x,load_json(self.m/'solution.json'))
            self.assertEqual(r['execution_kind'],'conditional')
            self.assertTrue(r['historical_search_inputs_used'])
            self.assertFalse(r['original_solution_used_as_search_input'])
            self.assertEqual(r['regenerated_inputs_comparison']['refinement']['identical_proposal_rows'],10)
        self.assertTrue(load_json(d/'conditional-run-report.audit.json')['reported_historical_input_hashes_match'])
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    def test_completed_fresh_reconstruction(self):
        directory=ROOT/'runs/archived-evidence/v37/results/reproductions'/CID/'main/chatgpt'
        with zipfile.ZipFile(directory/'full-run-report.zip') as z:
            r=json.loads(z.read('run.json'));x=json.loads(z.read('solution.json'))
            self.assertEqual(r['status'],'completed_no_feasible_solution')
            self.assertFalse(r['historical_search_inputs_used'])
            self.assertFalse(r['original_solution_used_as_search_input'])
            self.assertEqual(len(active(x)),28)
            self.assertEqual(r['result']['mse'],0.05129151291477836)
            self.assertFalse(r['result']['feasible'])
            self.assertTrue(all(v['identical'] for v in r['regenerated_inputs_comparison']['lp_arrays'].values()))
            self.assertEqual(r['logged_evaluations']['total'],217)
        a=load_json(directory/'full-run-report.audit.json')
        self.assertTrue(a['reported_result_matches'])
        self.assertTrue(a['reported_stage_summary_consistent'])
        self.assertTrue(a['reported_convergence_consistent'])
        self.assertFalse(a['recomputed_result']['feasible'])
        stage=load_json(ROOT/'runs/archived-evidence/v37'/self.m.relative_to(ROOT)/'fresh-stage-audit.json')
        self.assertEqual([stage[f'seed_{k}']['shared_columns'] for k in (13,14,16)],[3,11,4])
    @unittest.skipUnless(importlib.util.find_spec('heyoka') is not None,'Heyoka environment not present')
    def test_independent_official(self):
        from advertising import audit_vector,summary
        r=summary(audit_vector(self.c,load_json(self.m/'solution.json')))
        self.assertEqual(r['official_fitness'],28);self.assertEqual(r['mse'],0.0492619926333055)
        self.assertTrue(r['feasible'] and r['mse_agrees'] and r['score_agrees'])
if __name__=='__main__':unittest.main()
