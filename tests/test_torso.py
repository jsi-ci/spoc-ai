"""Static checks of preserved original sources, exact fresh execution, and report semantics."""
import csv,hashlib,json,sys,tempfile,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import load_json,sha256,problem_path
from torso import CID,IDS,NODES,hypervolume_score,cache_hashes
from torso_execute import stage
class TestTorso(unittest.TestCase):
    def test_exact_abridged_scores_and_provenance(self):
        for pid,n,score,count in [('small',1357,-1829923,16),('medium',1399,-1755492,20),('large',2426,-5503437,20)]:
            c=problem_path(CID,pid);m=c/'chatgpt';x=load_json(m/'solutions.json')[0]['decisionVector'];r=load_json(m/'official-verification.json')
            self.assertEqual(len(x),count)
            self.assertTrue(all(len(v)==n+1 and set(v[:-1])==set(range(n)) and 0<=v[-1]<n for v in x))
            self.assertEqual(r['official_fitness'],score);self.assertEqual(hypervolume_score(r['fitness_pairs'],n),score)
            self.assertEqual(r['fitness_pairs'],load_json(m/'original-best.json')['fitness'])
            for row in load_json(c/'provenance-manifest.json')['files']:
                self.assertEqual(sha256(c/row['repository_path']),row['sha256'])
    def test_fresh_medium_staging_does_not_copy_optimized_caches(self):
        c=problem_path(CID,'medium')
        with tempfile.TemporaryDirectory(dir=ROOT) as td:
            work,sources=stage(c,Path(td),False)
            self.assertFalse((work/'dense_plans.txt').exists())
            self.assertFalse((work/'partial').exists())
            self.assertFalse((work/'results').exists())
            self.assertEqual(len(sources),15)
        with tempfile.TemporaryDirectory(dir=ROOT) as td:
            work,sources=stage(c,Path(td),True)
            self.assertEqual(len(list((work/'partial').glob('*.json'))),101)
            self.assertEqual(len(cache_hashes(c)),102)
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    def test_reproduction_evidence(self):
        base=ROOT/'runs/archived-evidence/v37/results/reproductions'/CID
        for pid in ('small','large'):
            with zipfile.ZipFile(base/pid/'chatgpt/full-run-report.zip') as z:
                d=json.loads(z.read('run.json'));b=z.read('solution.json')
                self.assertEqual(d['status'],'completed_full')
                self.assertEqual(hashlib.sha256(b).hexdigest(),d['solution_sha256'])
                self.assertFalse(d['historical_search_inputs_used'])
                self.assertTrue(d['comparison']['same_official_fitness'])
                self.assertTrue(d['comparison']['same_ordered_fitness_pairs'])
                self.assertEqual(d['comparison']['same_decision_vector_set'],pid=='small')
        m=load_json(base/'medium/chatgpt/fresh-execution-audit.json')
        self.assertEqual(len(m['cache_sha256']),102)
        self.assertTrue(all(v['original_sha256']==v['regenerated_sha256'] for v in m['cache_sha256'].values()))
        self.assertTrue(m['exact_ordered_population_match'])
        self.assertFalse(m['historical_search_inputs_used'])
        self.assertEqual(load_json(base/'medium/chatgpt/fresh-solution.json'),load_json(problem_path(CID,'medium')/'chatgpt/solutions.json'))
        with zipfile.ZipFile(base/'medium/chatgpt/cached-run-report.zip') as z:
            r=json.loads(z.read('run.json'));self.assertTrue(r['historical_search_inputs_used'])
            self.assertEqual(r['status'],'completed_conditional')
    def test_log_scope_and_session_timing(self):
        primary=[load_json(problem_path(CID,pid)/'chatgpt/log-audit.json')['primary'] for pid in IDS]
        self.assertEqual(sum(r['record_types']['search'] for r in primary),214230)
        self.assertEqual(sum(r['distinct_search_decision_vectors'] for r in primary),198143)
        with (ROOT/'results/challenge-timing.csv').open() as f:
            rows=[r for r in csv.DictReader(f) if r['challenge']==CID and r['model']=='chatgpt']
        self.assertEqual(len(rows),1);self.assertEqual(float(rows[0]['total_elapsed_seconds']),1089.300)
        with (ROOT/'results/summary.csv').open() as f:
            rows=[r for r in csv.DictReader(f) if r['challenge']==CID and r['model']=='chatgpt']
        self.assertEqual(len(rows),3);self.assertTrue(all(not r['total_elapsed_seconds'] for r in rows))
if __name__=='__main__':unittest.main()
