"""Check the evidence from the experimenter's native saved-solution batch."""
import collections,json,hashlib,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import load_json,problem_path

class VerificationBatchTests(unittest.TestCase):
    @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
    def test_receipts_and_statuses(self):
        d=ROOT/'runs/archived-evidence/v37/results/verification-batches/2026-12-21-macos-arm64'
        b=load_json(d/'batch.json')
        self.assertEqual(b['mode'],'verify')
        self.assertEqual(dict(collections.Counter(j['status'] for j in b['jobs'])),b['counts'])
        self.assertEqual(b['counts'],{'passed':23,'failed':1,'unsupported_platform':13,'setup_failed':4,'skipped':3})
        self.assertTrue(b['all_tool_hashes_match'])
        self.assertTrue(b['source_claim_hashes_match'])
        self.assertNotIn('/Users/',json.dumps(b))
        for j in b['jobs']:
            if 'report' not in j:continue
            f=d/j['report'];r=load_json(f)
            self.assertEqual(hashlib.sha256(f.read_bytes()).hexdigest(),j['report_sha256'])
            self.assertTrue(r['feasible'])
            self.assertNotIn('/Users/',json.dumps(r))
            self.assertEqual(r['matches_reported_fitness'],j['status']=='passed')
            if j['challenge'].startswith('10-') and j['model']=='claude':
                m=problem_path(j['challenge'],j['problem_id'])/'claude'
                self.assertEqual(load_json(m/'metadata.json')['result']['official_fitness'],r['recomputed_fitness'])
                self.assertIsNone(r['independently_verified_fitness'])
            if j['status']=='failed':
                self.assertEqual(j['challenge'],'05-morphing-rovers')
                self.assertEqual(r['recomputed_fitness'],1.3660098314285278)
                self.assertEqual(r['independently_verified_fitness'],1.364320993423462)
if __name__=='__main__':unittest.main()
