"""Challenge 06 artifact and run-label regression tests."""
import sys,unittest,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import problem_path,load_json,sha256
from wormhole import CID,data_root,DB,audit_vector,input_hashes
from wormhole_execute import stage,pool_hash,POOL,comparison
from verify_run import verify_report
class WormholeTests(unittest.TestCase):
 def test_registry_and_artifacts(self):
  c=problem_path(CID);manifest=load_json(c/'provenance-manifest.json')
  for row in manifest['files']:self.assertEqual(sha256(c/row['repository_path']),row['sha256'])
  a=load_json(c/'claude/log-audit.json')
  self.assertEqual(a['merged_official_replay_exact_matches'],61)
  self.assertEqual(a['merged_official_replay_disagreements'],[])
  self.assertEqual(a['official_best'],load_json(c/'claude/metadata.json')['result']['official_fitness'])
  self.assertEqual(pool_hash(c),load_json(c/'claude/metadata.json')['reproducibility']['historical_cut_pool_sha256'])
 @unittest.skipUnless((data_root()/DB).is_file(),'Official database not prepared')
 def test_staged_inputs_and_comparison(self):
  c=problem_path(CID)
  with tempfile.TemporaryDirectory(dir=ROOT) as td:
   base=Path(td)
   for model,with_cuts in [('chatgpt',False),('claude',False),('claude',True)]:
    out=base/f'{model}-{with_cuts}';out.mkdir()
    work,sources=stage(c,out,model,with_cuts)
    self.assertEqual((work/POOL).exists(),with_cuts)
    self.assertFalse((work/'solution.json').exists())
    self.assertTrue(sources)
    self.assertEqual(sha256(work/DB),input_hashes()['database'])
   self.assertTrue(comparison(c,{'official_fitness':273.3218664798187},'claude')['same_official_fitness'])
if __name__=='__main__':unittest.main()
