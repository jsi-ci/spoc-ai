"""Claude archived results and independent physical checks, no optimization."""
import csv,importlib.util,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from common import load_json,problem_path,sha256
from kttsp import CID,IDS,decompose,FILES
from kttsp_claude_execute import stage
from kttsp_physical import audit
class ClaudeKTTSPTests(unittest.TestCase):
    def test_artifacts(self):
        for pid,count,valid,scored in [('small',17,17,17),('medium',191,164,185),('large',38,36,37)]:
            c=problem_path(CID,pid);m=c/'claude';orig=load_json(m/'original-best.json');x=load_json(m/'solution.json')
            self.assertEqual(x,orig['decisionVector']);self.assertEqual(x,load_json(m/'original-submission.json')[0]['decisionVector'])
            d,f,_=decompose(c,x);self.assertEqual(d[-1]+f[-1],orig['score'])
            a=load_json(m/'log-audit.json');self.assertEqual((a['total_rows'],a['valid_rows'],a['officially_scored']),(count,valid,scored))
            with (m/'logged-candidates.csv').open() as f:rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),scored)
            self.assertAlmostEqual(min(float(r['reported_fitness']) for r in rows if r['reported_feasible']=='1'),orig['score'],places=8)
            self.assertEqual((m/'algorithm/official'/f'evaluator_{pid}.py').read_bytes(),(c/'official'/f'{pid}.py').read_bytes())
            self.assertEqual((m/'algorithm/official/data/spoc4/kttsp/problems'/f'{FILES[pid]}.kttsp').read_bytes(),(c/'official/github'/f'{FILES[pid]}.kttsp').read_bytes())
            self.assertEqual(load_json(m/'metadata.json')['result']['official_fitness'],orig['score'])
            receipt=load_json(m/'official-verification.json')
            self.assertTrue(receipt['feasible'])
            self.assertEqual(receipt['official_fitness'],orig['score'])
            self.assertTrue(all(receipt['checks'].values()))
    def test_staged_launchers_exclude_historical_inputs(self):
        for pid in IDS:
            with tempfile.TemporaryDirectory(dir=ROOT) as td:
                c=problem_path(CID,pid);work,sources=stage(c,Path(td))
                self.assertTrue((work/f'run_{pid}.sh').is_file())
                for folder in ('work','logs','solutions','small','medium','large'):
                    self.assertFalse((work/folder).exists())
                for r in sources:self.assertEqual(sha256(work/r['path']),r['sha256'])
    def test_independent_physical_checks(self):
        for pid in IDS:
            c=problem_path(CID,pid);m=c/'claude';x=load_json(m/'solution.json')
            r=audit(c,x)
            self.assertTrue(r['physical_feasible'])
            self.assertEqual(r['derived_fitness'],load_json(m/'original-best.json')['score'])
            self.assertEqual(r['exception_count'],5)
            self.assertLess(r['max_position_miss_m'],.001)
    @unittest.skipUnless(importlib.util.find_spec('pykep') is not None,'PyKEP environment not present')
    def test_official_verification(self):
        from kttsp import audit_vector
        for pid in IDS:
            c=problem_path(CID,pid);m=c/'claude';r=audit_vector(c,load_json(m/'solution.json'))
            self.assertTrue(r['feasible']);self.assertEqual(r['official_fitness'],load_json(m/'original-best.json')['score'])
if __name__=='__main__':unittest.main()
