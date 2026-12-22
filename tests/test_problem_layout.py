"""Problem selection and multi-problem website navigation."""
import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import common
import build_website as site

class LayoutTest(unittest.TestCase):
 def test_registered_problem(self):
  manifest=common.challenge_manifest(common.CHALLENGE)
  self.assertEqual(manifest['problems'][0]['problem_id'],'main')
  self.assertEqual(common.problem_path(common.CHALLENGE),ROOT/'challenges'/common.CHALLENGE/'problems/main')
  self.assertEqual(common.problem_path(common.CHALLENGE,'main'),common.challenge_path(common.CHALLENGE))
  with self.assertRaises(ValueError):common.problem_path(common.CHALLENGE,'missing')
 def test_multiple_problem_selection_and_website_routes(self):
  manifest={'challenge_id':'test-multiple','title':'Example challenge','problems':[
   {'problem_id':'a','title':'Problem A','adapter':'test','status':'audited'},
   {'problem_id':'b','title':'Problem B','adapter':'test','status':'audited'}]}
  with patch.object(common,'challenge_manifest',return_value=manifest):
   with self.assertRaises(ValueError):common.problem_path('test-multiple')
   self.assertEqual(common.problem_path('test-multiple','b').name,'b')
  # All real multi-problem challenge pages share the same route conventions.
  manifests=[json.loads(p.read_text()) for p in sorted((ROOT/'challenges').glob('*/challenge.json'))]
  count=0
  cat=site.catalog(manifests,'../')
  for c in manifests:
   if len(c['problems'])<2:continue
   count+=1
   base=ROOT/'docs'/'challenges'/c['challenge_id']
   hub=(base/'index.html').read_text()
   for p in c['problems']:
    pid=p['problem_id']
    self.assertIn(f'href="problems/{pid}/index.html"',hub)
    self.assertIn(f'href="../challenges/{c["challenge_id"]}/problems/{pid}/index.html"',cat)
    content=(base/'problems'/pid/'index.html').read_text()
    self.assertIn('../../../../index.html',content)
  self.assertEqual(count,5)

if __name__=='__main__':unittest.main()
