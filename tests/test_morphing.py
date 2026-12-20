import sys,unittest, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import problem_path,load_json,sha256
from morphing_rovers import CHALLENGE,input_hashes
from morphing_execute import stage
class MorphingTest(unittest.TestCase):
    def test_hashes_and_stage(self):
        c=problem_path(CHALLENGE);self.assertEqual(len(input_hashes(c)),8)
        manifest=load_json(c/'provenance-manifest.json')['files']
        for r in manifest:self.assertEqual(sha256(c/r['repository_path']),r['sha256'])
        for m in ('chatgpt','claude'):
            with tempfile.TemporaryDirectory(dir=ROOT) as td:
                work,rows=stage(c,m,Path(td))
                for r in rows:self.assertEqual(sha256(work/r['path']),r['sha256'])
                self.assertFalse((work/'archive').exists());self.assertFalse((work/'best.json').exists());self.assertFalse((work/'checkpoints').exists());self.assertFalse((work/'data/FINAL.npz').exists())
    def test_results(self):
        c=problem_path(CHALLENGE)
        for m in ('chatgpt','claude'):
            v=load_json(c/m/'solution.json');r=load_json(c/m/'official-verification.json')
            self.assertEqual(len(v),19133);self.assertTrue(r['feasible']);self.assertEqual(r['samples_reached'],30);self.assertEqual(len(r['scenarios']),30)
        a=load_json(ROOT/'results'/f'{CHALLENGE}-log-audit.json')
        self.assertEqual(a['chatgpt']['scope_counts']['official'],10);self.assertEqual(a['claude']['scope_counts']['accelerated'],134291);self.assertTrue(a['claude']['final_checkpoint_hash_matches_best_official'])
if __name__=='__main__':unittest.main()
