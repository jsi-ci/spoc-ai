"""Tests of search-input isolation (no solver installation required)."""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import CHALLENGE,challenge_path
from delivered_execution import clean_stage
from delivery_scheduling import EVAL_SHA,DATA_SHA
from common import sha256

class FreshStageTests(unittest.TestCase):
 def test_source_only_staging(self):
  for model in ('chatgpt','claude'):
   with self.subTest(model=model),tempfile.TemporaryDirectory(dir=ROOT) as td:
    work,sources=clean_stage(challenge_path(CHALLENGE),model,Path(td))
    self.assertTrue(sources)
    official=work if model=='chatgpt' else work/'official'
    evaluator=official/('esa.py' if model=='chatgpt' else 'udp_official.py')
    data=official/'data/spoc/scheduling/candidates.txt'
    self.assertEqual(sha256(evaluator),EVAL_SHA)
    self.assertEqual(sha256(data),DATA_SHA)
    files=[p.relative_to(work).as_posix() for p in work.rglob('*') if p.is_file()]
    self.assertEqual([x for x in files if Path(x).suffix not in ('.py','.cpp','.hpp','.h')],[data.relative_to(work).as_posix()])
    for name in ('champion_windows.txt','dual/start_three.txt','modesA.txt','solution.json'):
     self.assertFalse((work/name).exists())

if __name__=='__main__':unittest.main()
