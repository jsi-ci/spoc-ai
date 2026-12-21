"""Static manifest and receipt checks for the three independently executed cube problems."""
import json,sys,unittest,zipfile,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import load_json,sha256,problem_path
CID='07-programmable-cubes'
class TestProgrammableCubes(unittest.TestCase):
    def test_exact_padded_vectors_and_provenance(self):
        for pid,n,length in [('iss',347,12001),('jwst',1910,60001),('enterprise',3906,200001)]:
            c=problem_path(CID,pid);m=c/'chatgpt';x=load_json(m/'solution.json')
            self.assertEqual(len(x),length)
            self.assertEqual(x.index(-1),2*n)
            self.assertEqual(x[:2*n+1],load_json(m/'original-compact.json'))
            self.assertTrue(all(v==(-1 if i%2==0 else 0) for i,v in enumerate(x[2*n:])))
            for row in load_json(c/'provenance-manifest.json')['files']:
                self.assertEqual(sha256(c/row['repository_path']),row['sha256'])
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    def test_execution_receipts_distinguish_provenance(self):
        for pid in ('iss','jwst','enterprise'):
            c=problem_path(CID,pid);x=load_json(c/'chatgpt/original-compact.json')
            for mode in ('full','decisive'):
                with zipfile.ZipFile(ROOT/'runs/archived-evidence/v37/results/reproductions'/CID/pid/'chatgpt'/f'{mode}-run-report.zip') as z:
                    d=json.loads(z.read('run.json'));b=z.read('solution.json')
                    self.assertEqual(hashlib.sha256(b).hexdigest(),d['solution_sha256'])
                    self.assertEqual(d['historical_search_inputs_used'],mode=='decisive')
                    self.assertEqual(json.loads(b)==x,mode=='decisive')
                    self.assertTrue(d['result']['feasible'])
                    self.assertTrue(d['result']['complete_typed_match'])
    def test_challenge_timing_not_tripled(self):
        import csv
        with (ROOT/'results/challenge-timing.csv').open(newline='') as f:
            rows=[r for r in csv.DictReader(f) if r['challenge']==CID and r['model']=='chatgpt']
        self.assertEqual(len(rows),1)
        self.assertEqual(float(rows[0]['total_elapsed_seconds']),824.602)
        with (ROOT/'results/summary.csv').open(newline='') as f:
            rows=[r for r in csv.DictReader(f) if r['challenge']==CID and r['model']=='chatgpt']
        self.assertEqual(len(rows),3)
        self.assertTrue(all(not r['total_elapsed_seconds'] for r in rows))
if __name__=='__main__':unittest.main()
