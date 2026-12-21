import pathlib,sys,unittest,json,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from common import challenge_path,load_json,CHALLENGE,sha256
from delivery_scheduling import audit_vector,triples,EVAL_SHA,DATA_SHA
class DeliveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=challenge_path(CHALLENGE)
    def test_artifact_integrity(self):
        for row in load_json(self.c/'provenance-manifest.json')['files']:
            self.assertEqual(sha256(self.c/row['repository_path']),row['sha256'])
    def test_saved_vectors(self):
        for model in ('chatgpt','claude'):
            with self.subTest(model=model):
                x=load_json(self.c/model/'solution.json');metadata=load_json(self.c/model/'metadata.json');r=audit_vector(self.c,x);self.assertTrue(r['feasible']);self.assertEqual(r['official_fitness'],metadata['result']['official_fitness']);self.assertEqual(r['exact_min_material'],'9.593933')
    def test_verification_cli_dispatch(self):
        # Exercise the actual user-facing command; a direct test of the
        # adapter alone cannot catch branch-local import shadowing.
        result=subprocess.run([sys.executable,str(ROOT/'tools/verify.py'),CHALLENGE],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout.count('"matches_saved_official_fitness": true'),2)
        self.assertEqual(result.stdout.count('"feasible": true'),2)
        self.assertEqual(result.stdout.count('"matches_reported_fitness": true'),2)
        self.assertEqual(result.stdout.count('"matches_independently_verified_fitness": true'),2)
        self.assertIn('"reported_fitness_agreement": "within_reported_precision"',result.stdout)
    def test_rounding_effect(self):
        b=load_json(self.c/'chatgpt/solution.json');a=load_json(self.c/'chatgpt/canonical.json');self.assertEqual(a[:24],b[:24]);self.assertEqual(sorted(triples(a)),sorted(triples(b)));self.assertLess(audit_vector(self.c,b)['official_fitness'],audit_vector(self.c,a)['official_fitness']);self.assertEqual(audit_vector(self.c,a)['exact_min_material'],audit_vector(self.c,b)['exact_min_material'])
    def test_cross_model_agreement(self):
        a=load_json(self.c/'chatgpt/canonical.json');b=load_json(self.c/'claude/solution.json');self.assertEqual(a[:24],b[:24]);self.assertEqual(len(set(triples(a))&set(triples(b))),324)
if __name__=='__main__':unittest.main()
