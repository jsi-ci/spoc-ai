"""Luna Tomato Logistics original artifacts, stage provenance and reproduction."""
import csv,hashlib,json,sys,tempfile,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import load_json,sha256,problem_path
from logistics import CID,IDS,DIMS,unpack,audit_vector,trajectory_arithmetic
from logistics_execute import stage
from logistics_ranking import calculate

class TestLogistics(unittest.TestCase):
    def test_artifacts_and_official_matching(self):
        for pid,s,n in [('matching-i',-33567.56399999998,4483),('matching-ii',-73815.84700000014,9184),('trajectory-matching',-526064.3204493131,400)]:
            c=problem_path(CID,pid);m=c/'chatgpt';x=load_json(m/'solution.json')
            self.assertEqual(len(x),DIMS[pid]);self.assertEqual(x,load_json(m/'original-best.json')[0]['decisionVector']);unpack(c,pid,x)
            for row in load_json(c/'provenance-manifest.json')['files']:
                self.assertEqual(sha256(c/row['repository_path']),row['sha256'])
            r=load_json(m/'official-verification.json')
            self.assertEqual(r['official_fitness'],s);self.assertEqual(r['selected'],n)
            self.assertTrue(r['feasible'] and r['arithmetic_agrees'])
            if pid!='trajectory-matching':
                a=audit_vector(c,pid,x);self.assertEqual(a['official_fitness'],s)
            else:
                a=trajectory_arithmetic(c,x)
                self.assertAlmostEqual(a['arithmetic_fitness'],s,places=7)
                self.assertEqual(r['official_validated_transfers'],400)
                self.assertEqual(r['coasts_over_15_days'],325);self.assertEqual(r['capacity_limited_transfers'],39)
    def test_fresh_staging_excludes_results_and_archived_arcs(self):
        for pid in IDS:
            c=problem_path(CID,pid)
            with tempfile.TemporaryDirectory(dir=ROOT) as td:
                work,sources,historical=stage(c,Path(td),False)
                self.assertFalse(historical);self.assertFalse(list(work.rglob('*.npz')))
                self.assertFalse((work/'trajectory/warm').exists());self.assertFalse((work/'trajectory/pairs.txt').exists())
                self.assertFalse(list(work.rglob('*.csv.gz')))
                self.assertFalse(list(work.rglob('*best.json')))
                for row in sources:self.assertEqual(sha256(work/row['path']),row['sha256'])
        c=problem_path(CID,'trajectory-matching')
        with tempfile.TemporaryDirectory(dir=ROOT) as td:
            work,sources,historical=stage(c,Path(td),True)
            self.assertEqual(len(historical),9);self.assertTrue(all(k.startswith('trajectory/warm/') for k in historical))
            self.assertFalse((work/'trajectory/pairs.txt').exists())
    def test_log_audits(self):
        for pid,n,distinct,first in [('matching-i',7155,1835,5895),('matching-ii',633,301,522)]:
            m=problem_path(CID,pid)/'chatgpt';a=load_json(m/'log-audit.json')
            self.assertEqual(a['total_rows'],n);self.assertEqual(a['replayed_exact_score_rows'],n);self.assertEqual(a['feasible_rows'],n)
            self.assertEqual(a['distinct_vectors'],distinct);self.assertEqual(a['first_best_evaluation'],first);self.assertEqual(a['max_absolute_replay_score_difference'],0)
        a=load_json(problem_path(CID,'trajectory-matching')/'chatgpt/log-audit.json')
        self.assertEqual(a['total_rows'],6);self.assertEqual(a['arithmetic_validated_rows'],6);self.assertEqual(a['original_interrupted_calls'],3);self.assertEqual(a['original_arithmetic_checks'],6)
        self.assertTrue(a['all_representation_hashes_match'])
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    def test_execution_receipts(self):
        for pid,kind,same,n in [('matching-i','full',False,97),('matching-i','conditional',True,4),('matching-ii','full',True,110),('trajectory-matching','conditional',True,1)]:
            c=problem_path(CID,pid);directory=ROOT/'runs/archived-evidence/v37/results/reproductions'/CID/pid/'chatgpt'
            with zipfile.ZipFile(directory/(kind+'-run-report.zip')) as z:
                d=json.loads(z.read('run.json'));b=z.read('solution.json')
                self.assertEqual(d['comparison']['same_decision_vector'],same)
                self.assertEqual(json.loads(b)==load_json(c/'chatgpt/solution.json'),same)
                self.assertEqual(hashlib.sha256(b).hexdigest(),d['solution_sha256'])
                self.assertEqual(d['logged_evaluations']['total'],n);self.assertFalse(d['original_solution_used_as_search_input'])
                self.assertEqual(d['historical_search_inputs_used'],kind=='conditional')
            a=load_json(directory/(kind+'-run-report.audit.json'));self.assertTrue(a['reported_result_matches'])
            self.assertTrue(a['reported_stage_summary_consistent']);self.assertTrue(a['recomputed_result']['feasible'])
        with zipfile.ZipFile(ROOT/'runs/archived-evidence/v37/results/reproductions'/CID/'trajectory-matching/chatgpt/cold-bounded-run-report.zip') as z:
            r=json.loads(z.read('run.json'));self.assertNotIn('solution.json',z.namelist());self.assertEqual(r['status'],'time_limit_reached')
            self.assertTrue(r['regenerated_pairing_matches']);self.assertFalse(r['historical_search_inputs_used'])
        st=load_json(ROOT/'runs/archived-evidence/v37'/problem_path(CID,'trajectory-matching').relative_to(ROOT)/'chatgpt/stage-content-audit.json')['cold_assessment']
        for k in ('short.txt','rush.txt'):self.assertTrue(st['direct_short_comparisons'][k]['same_array'])
        self.assertEqual(load_json(ROOT/'runs/archived-evidence/v37'/problem_path(CID,'matching-ii').relative_to(ROOT)/'chatgpt/stage-content-audit.json')['exact_matching_vector_rows'],110)
        self.assertEqual(load_json(ROOT/'runs/archived-evidence/v37'/problem_path(CID,'matching-i').relative_to(ROOT)/'chatgpt/stage-content-audit.json')['first_matching_original_evaluation'],623)
    def test_claude_saved_and_staged(self):
        from logistics_claude_execute import stage as claude_stage
        for pid,score in zip(IDS,(-33567.56399999998,-73865.7540000002,-509964.1328788792)):
            c=problem_path(CID,pid);m=c/'claude';x=load_json(m/'solution.json')
            self.assertEqual(x,load_json(m/'original-submission.json')[0]['decisionVector'])
            r=load_json(m/'official-verification.json');self.assertEqual(r['official_fitness'],score);self.assertTrue(r['feasible'] and r['arithmetic_agrees'])
            if pid.startswith('matching'):
                self.assertEqual(audit_vector(c,pid,x)['official_fitness'],score)
            else:
                self.assertEqual(r['official_validated_transfers'],400)
                self.assertAlmostEqual(trajectory_arithmetic(c,x)['arithmetic_fitness'],score,places=7)
            with tempfile.TemporaryDirectory(dir=ROOT) as td:
                work,sources,historical=claude_stage(c,Path(td),False)
                self.assertFalse(historical);self.assertFalse(list(work.rglob('*.sols*')))
                self.assertFalse(list(work.rglob('submission_*.json')))
                self.assertTrue(sources)
                for row in sources:self.assertEqual(sha256(work/row['path']),row['sha256'])
        self.assertEqual([x['combined_rank'] for x in calculate('claude')['cases']],[1,1])
    def test_rank_and_total_timing(self):
        self.assertEqual(calculate(),load_json(ROOT/'challenges'/CID/'evidence/chatgpt/ranking-recalculated.json'))
        self.assertEqual([x['combined_rank'] for x in calculate()['cases']],[1,1])
        self.assertEqual(load_json(ROOT/'challenges'/CID/'timing-chatgpt.json')['total_elapsed_seconds'],1521.561)
        with (ROOT/'results/summary.csv').open() as f:r=[row for row in csv.DictReader(f) if row['challenge']==CID]
        self.assertEqual([row['comparison'] for row in r],['matched','improved','improved','matched','improved','worse'])
        self.assertTrue(all(not row['total_elapsed_seconds'] for row in r))
if __name__=='__main__':unittest.main()
