import sys,json,unittest,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from optimize import delivered_args

class DeliveredEntrypointTests(unittest.TestCase):
 def test_original_defaults(self):
  self.assertEqual(delivered_args('chatgpt',False,2),['fresh'])
  self.assertEqual(delivered_args('claude',False,2),['--procs','2'])
  self.assertEqual(delivered_args('claude',True,2),['--procs','2','--quick'])
 @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
 def test_original_window_replay_evidence(self):
  replay=ROOT/'runs/archived-evidence/v37/results/reproductions/01-delivery-scheduling/main/chatgpt/window-replay'
  d=json.loads((replay/'audit.json').read_text())
  data=(replay/'window-stream.txt').read_bytes()
  orig=(ROOT/'challenges/01-delivery-scheduling/problems/main/chatgpt/algorithm/experiments/three_windows.txt').read_bytes()
  self.assertEqual(data,orig)
  self.assertEqual(len(data.splitlines()),320)
  self.assertEqual(hashlib.sha256(data).hexdigest(),d['generated_window_stream_sha256'])
  self.assertTrue(d['historical_starting_pool_used'])
  self.assertTrue(all(x['matching_initial_pool_rows_1_based'] for x in d['seed_pool_provenance']['seed_mappings']))
  self.assertFalse(d['seed_pool_provenance']['exact_upstream_generation_and_selection_history_recovered'])
if __name__=='__main__':unittest.main()
