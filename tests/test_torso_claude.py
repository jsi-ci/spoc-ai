"""Integrity checks on archival verification and documented clean-copy reproduction."""
import csv,hashlib,json,sys,tempfile,unittest,zipfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import load_json,problem_path
from torso import CID,IDS,NODES,hypervolume_score
from torso_claude_execute import stage,settings
from plot_torso_claude import profile,optimal_front_score
class TestClaudeTorso(unittest.TestCase):
    def test_population_and_order_audits(self):
        for pid,score,count,rows,distinct in [('small',-1829923,16,87,12),('medium',-1753548,20,125,105),('large',-5501442,20,80,68)]:
            p=problem_path(CID,pid)/'claude';a=load_json(p/'log-audit.json');r=load_json(p/'official-verification.json');o=load_json(p/'original-best.json')
            self.assertEqual(r['official_fitness'],score);self.assertEqual(r['solution_count'],count)
            self.assertEqual(r['fitness_pairs'],o['width_threshold_pairs'])
            self.assertEqual(hypervolume_score(r['fitness_pairs'],NODES[pid]),score)
            self.assertEqual(a['rows'],rows);self.assertEqual(a['distinct_orders'],distinct)
            self.assertTrue(a['all_logged_order_profiles_and_scores_match']);self.assertTrue(a['all_logged_archive_transitions_match']);self.assertTrue(a['final_archive_matches'])
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    def test_clean_repeat_and_provenance(self):
        for pid in IDS:
            target=ROOT/'runs/archived-evidence/v37/results/reproductions'/CID/pid/'claude'
            with zipfile.ZipFile(target/('full-run-report.zip' if pid=='small' else 'quick-run-report.zip')) as z:
                d=json.loads(z.read('run.json'));x=z.read('solution.json')
                self.assertEqual(d['quick'],pid!='small');self.assertEqual(d['status'],'completed_full')
                self.assertEqual(d['solution_sha256'],hashlib.sha256(x).hexdigest())
                self.assertFalse(d['historical_search_inputs_used'])
                self.assertEqual(d['settings']['commands'][0],settings(pid,pid!='small'))
                self.assertEqual(d['comparison']['same_decision_vector_set'],pid=='small')
                self.assertEqual(d['logged_order_count'],4)
            r=load_json(target/'clean-repeat-audit.json');self.assertEqual(r['matches'],4)
            self.assertTrue(all(e['regenerated_order_sha256']==e['original_order_sha256'] and e['archive_score_matches'] for e in r['records']))
            with tempfile.TemporaryDirectory(dir=ROOT) as td:
                work,sources=stage(problem_path(CID,pid),Path(td));self.assertFalse((work/'runs').exists());self.assertEqual(len(sources),12)
    def test_timing_shared(self):
        with (ROOT/'results/challenge-timing.csv').open() as f:
            r=[r for r in csv.DictReader(f) if r['challenge']==CID and r['model']=='claude']
        self.assertEqual(len(r),1);self.assertEqual(float(r[0]['total_elapsed_seconds']),10804)
    def test_independent_profile_and_dp(self):
        # Triangle: all three ancestors have maximum subsequent elimination degree 2,
        # except the second and third ranks; t=(2,1,0) for widths 0,1,2.
        p,md=profile(np.array([[0,1],[1,2],[0,2]]),np.array([0,1,2]),3,3)
        self.assertEqual(md,2);self.assertEqual(p.tolist(),[2,1,0])
        self.assertEqual(optimal_front_score(p,3),-6)
if __name__=='__main__':unittest.main()
