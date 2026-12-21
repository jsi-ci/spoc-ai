"""Quantum constellation integrity, aggregation, source-only staging and evidence checks."""
import csv,importlib.util,sys,tempfile,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from common import problem_path,load_json,sha256
from quantum_constellations import CHALLENGE,EVAL_SHA,DATA_SHA,vectors,bounds_ok,negative_hv,audit_set
from quantum_execute import stage
C=problem_path(CHALLENGE)
class QuantumTest(unittest.TestCase):
    def test_original_integrity(self):
        for row in load_json(C/'provenance-manifest.json')['files']:
            self.assertEqual(sha256(C/row['repository_path']),row['sha256'])
        self.assertEqual(sha256(C/'problem/constellations_udp.py'),EVAL_SHA)
        self.assertEqual(sha256(C/'problem/data/spoc2/constellations/rovers.txt'),DATA_SHA)
    def test_scaled_hypervolume(self):
        self.assertAlmostEqual(negative_hv([(1.,1.)]),-800.)
        self.assertAlmostEqual(negative_hv([(1.,1.),(.9,1.2),(1.1,1.1)]),-1000.)
        self.assertEqual(negative_hv([(1.3,1.),(1.,1.5)]),0.)
    def test_original_sets_and_aggregation(self):
        for m in ('chatgpt','claude'):
            x=vectors(load_json(C/m/'solutions.json'));self.assertEqual(len(x),100);self.assertTrue(all(bounds_ok(v) for v in x))
            with (C/m/'front.csv').open() as f:pts=[(float(r['J1']),float(r['J2'])) for r in csv.DictReader(f)]
            self.assertAlmostEqual(negative_hv(pts),load_json(C/m/'metadata.json')['result']['official_fitness'],places=9)
    def test_log_capped_convergence(self):
        d=load_json(ROOT/'results'/f'{CHALLENGE}-log-audit.json')
        self.assertEqual(d['chatgpt']['rows'],1013283);self.assertEqual(d['chatgpt']['record_types'],{'screen':1013077,'ESA':206})
        self.assertEqual(d['chatgpt']['final_vectors_present_in_search'],100)
        self.assertEqual(d['claude']['rows'],147688);self.assertEqual(d['claude']['missing_rover_rows'],17843)
        self.assertEqual(d['claude']['total_worker_exact_evaluations_lower_bound'],66403748)
        self.assertEqual(d['claude']['final_vectors_present_in_search'],0)
        with (ROOT/'results'/f'{CHALLENGE}-convergence.csv').open() as f:rows=list(csv.DictReader(f))
        for m in ('chatgpt','claude'):
            scores=[float(r['best_capped_fitness_from_recorded_objectives']) for r in rows if r['model']==m]
            self.assertTrue(all(b<=a+1e-8 for a,b in zip(scores,scores[1:])))
            self.assertEqual(scores[-1],d[m]['final_capped_fitness_from_recorded_objectives'])
    def test_staged_inputs(self):
        for m in ('chatgpt','claude'):
            with tempfile.TemporaryDirectory(dir=ROOT) as td:
                w,_=stage(C,m,Path(td))
                self.assertFalse((w/'geometry/high.log').exists())
                self.assertFalse((w/'best.json').exists())
                self.assertFalse((w/'solutions.json').exists())
                self.assertFalse((w/'pos_m.npy').exists())
                self.assertFalse(list(w.rglob('*.pkl')))
        with tempfile.TemporaryDirectory(dir=ROOT) as td:
            w,_=stage(C,'chatgpt',Path(td),True)
            self.assertEqual(sha256(w/'geometry/high.log'),sha256(C/'chatgpt/evidence/geometry/high.log'))
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    def test_fresh_execution_evidence(self):
        base=ROOT/'runs/archived-evidence/v37/results/reproductions'/CHALLENGE/'main'
        d=load_json(base/'chatgpt/geometry-and-output-verification.json')
        self.assertTrue(d['all_21_seed_parameter_tuples_match_exactly'])
        self.assertEqual(d['best_json_sha256'],d['new_best_json_sha256']);self.assertEqual(d['frontier_csv_sha256'],d['new_frontier_csv_sha256'])
        for m,kind in [('chatgpt','full'),('claude','quick')]:
            d=load_json(base/m/f'{kind}-verification.json')
            self.assertTrue(d['reported_objective_matches'] and d['reported_algorithm_source_hashes_match'] and d['reported_official_input_hashes_match'])
            self.assertTrue(d['recomputed_result']['feasible'])
            self.assertFalse(d['reported_historical_search_inputs_used'])
            self.assertEqual(d['reported_quick'],kind=='quick')
    @unittest.skipUnless(all(importlib.util.find_spec(m) for m in ('pykep','pygmo','sgp4','networkx','seaborn')),'Quantum Conda dependencies not present')
    def test_official_verification(self):
        for m in ('chatgpt','claude'):
            r=audit_set(C,load_json(C/m/'solutions.json'),workers=4)
            self.assertTrue(r['feasible'] and r['aggregation_matches']);self.assertEqual(r['nondominated_count'],100)
            self.assertAlmostEqual(r['official_fitness'],load_json(C/m/'metadata.json')['result']['official_fitness'],places=5)
if __name__=='__main__':unittest.main()
