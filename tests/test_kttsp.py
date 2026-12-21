"""Static and optional official checks of KTTSP artifacts, sources and fresh runs."""
import csv,hashlib,importlib.util,json,sys,tempfile,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import load_json,sha256,problem_path
from kttsp import CID,IDS,TARGETS,decompose
from kttsp_execute import stage
from kttsp_ranking import calculate

class TestKTTSP(unittest.TestCase):
    def test_exact_vectors_and_source_integrity(self):
        for pid,n,score in [('small',49,111.75601477258442),('medium',181,146.06411871561562),('large',1051,240.95926798181318)]:
            c=problem_path(CID,pid);m=c/'chatgpt';x=load_json(m/'solution.json')
            self.assertEqual(len(x),3*n-2)
            self.assertEqual(x,load_json(m/'original-best.json')['x'])
            d,f,ids=decompose(c,x);self.assertEqual(d[-1]+f[-1],score)
            self.assertEqual(sorted(ids),list(range(n)))
            r=load_json(m/'official-verification.json');self.assertTrue(r['feasible'])
            self.assertEqual(r['fitness_platform'],[score,0,0,0,0]);self.assertEqual(r['fitness_platform'],r['fitness_github'])
            self.assertEqual(r['exception_count'],5)
            self.assertTrue(all(r['checks'].values()))
            for row in load_json(c/'provenance-manifest.json')['files']:
                self.assertEqual(sha256(c/row['repository_path']),row['sha256'])
    def test_staging_excludes_original_results_and_prefixes(self):
        c=problem_path(CID,'medium')
        with tempfile.TemporaryDirectory(dir=ROOT) as td:
            work,sources=stage(c,Path(td))
            self.assertFalse((work/'results').exists())
            self.assertFalse((work/'runs').exists())
            self.assertFalse(any(work.rglob('*.prefix')))
            self.assertFalse(any(work.rglob('*.sol')))
            self.assertTrue((work/'esa_sources/github/medium.kttsp').is_file())
            self.assertTrue((work/'esa_sources/data/spoc4/kttsp/problems/medium.kttsp').is_file())
            for row in sources:self.assertEqual(sha256(work/row['path']),row['sha256'])
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    def test_fresh_run_evidence(self):
        for pid,count in [('small',9),('medium',12),('large',6)]:
            c=problem_path(CID,pid);old=load_json(c/'chatgpt/solution.json')
            directory=ROOT/'runs/archived-evidence/v37/results/reproductions'/CID/pid/'chatgpt'
            with zipfile.ZipFile(directory/'full-run-report.zip') as z:
                d=json.loads(z.read('run.json'));b=z.read('solution.json');x=json.loads(b)
                self.assertEqual(d['status'],'completed_full')
                self.assertEqual(hashlib.sha256(b).hexdigest(),d['solution_sha256'])
                self.assertFalse(d['historical_search_inputs_used'])
                self.assertFalse(d['original_solution_used_as_search_input'])
                self.assertTrue(d['comparison']['same_visit_order']);self.assertTrue(d['comparison']['fitness_within_1e_8_days'])
                self.assertEqual(x==old,pid!='small');self.assertEqual(d['logged_evaluations']['total'],count)
                self.assertTrue(d['result']['feasible'])
            a=load_json(directory/'full-run-report.audit.json')
            self.assertTrue(a['reported_result_matches']);self.assertTrue(a['reported_official_input_hashes_match'])
    def test_log_scope_and_session_timing(self):
        logs=[load_json(problem_path(CID,pid)/'chatgpt/log-audit.json') for pid in IDS]
        self.assertEqual(sum(r['total_rows'] for r in logs),300)
        self.assertEqual(sum(r['original_search_rows'] for r in logs),261)
        self.assertEqual(sum(r['distinct_vectors'] for r in logs),268)
        self.assertEqual(sum(r['distinct_orders'] for r in logs),150)
        with (ROOT/'results/challenge-timing.csv').open() as f:rows=[r for r in csv.DictReader(f) if r['challenge']==CID]
        self.assertEqual({r['model']:float(r['total_elapsed_seconds']) for r in rows},{'chatgpt':1289.633,'claude':30035.0})
        with (ROOT/'results/summary.csv').open() as f:rows=[r for r in csv.DictReader(f) if r['challenge']==CID]
        self.assertEqual(len(rows),6);self.assertTrue(all(not r['total_elapsed_seconds'] for r in rows))
        self.assertEqual([r['comparison'] for r in rows if r['model']=='chatgpt'],['not_improved','improved','improved'])
    def test_hypothetical_combined_ranking(self):
        r=calculate();self.assertEqual([x['problem_ranks']['small'] for x in r['cases']],list(range(6,11)))
        self.assertTrue(all(x['combined_rank']==1 for x in r['cases']))
        self.assertEqual(r,load_json(ROOT/'challenges'/CID/'evidence/chatgpt/ranking-recalculated.json'))
        self.assertEqual(calculate('claude'),load_json(ROOT/'challenges'/CID/'evidence/claude/ranking-recalculated.json'))
    @unittest.skipUnless(importlib.util.find_spec('pykep') is not None,'PyKEP environment not present')
    def test_independent_official_verification(self):
        from kttsp import audit_vector,summary
        for pid in IDS:
            c=problem_path(CID,pid);x=load_json(c/'chatgpt/solution.json')
            r=summary(audit_vector(c,x));self.assertTrue(r['feasible']);self.assertEqual(r['fitness_platform'],load_json(c/'chatgpt/original-best.json')['fitness'])
if __name__=='__main__':unittest.main()
