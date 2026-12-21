"""Regression tests for the paired-model homepage summary."""
import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import study_summary as summary
import build_website as site

class StudySummaryTests(unittest.TestCase):
 def setUp(self):
  self.manifests=[json.loads(p.read_text()) for p in sorted((ROOT/'challenges').glob('*/challenge.json'))]
  self.results=summary.read_csv(ROOT/'results/summary.csv')
  self.timing=summary.read_csv(ROOT/'results/challenge-timing.csv')
 def test_current_summary_matches_paired_records(self):
  first_six=self.manifests[:6]
  pairs=summary.paired_problems(first_six,self.results)
  self.assertEqual(len(pairs),6)
  self.assertEqual([c['challenge_id'][:2] for c,*_ in pairs],['01','02','03','04','05','06'])
  text=summary.summary_sections(first_six,self.results,self.timing)
  for c,p,g,a in pairs:
   for row in (g,a):
    self.assertIn(f'title="{row["official_fitness"]}"',text)
    t=next(r for r in self.timing if r['challenge']==c['challenge_id'] and r['model']==row['model'])
    self.assertIn(f'title="{t["total_elapsed_seconds"]} seconds"',text)
   self.assertIn(c['title'],text)
  self.assertIn('12/12',text)
  self.assertIn('Numerically lower',text)
  self.assertIn('Matched',text)
  self.assertNotIn('Programmable Cubes',text)
  self.assertIn('id="timing"',text)
 def test_future_multi_problem_pairs_and_missing_data(self):
  c={'challenge_id':'example','title':'Example','problems':[
   {'problem_id':'a','title':'Small','objective_type':'single_objective','status':'audited'},
   {'problem_id':'b','title':'Large','objective_type':'single_objective','status':'partial'}]}
  def row(problem,model):
   return dict(challenge='example',problem_id=problem,model=model,verification_status=summary.VERIFIED,archived_public_best='1',official_fitness='0.5',comparison='improved',feasible='True')
  records=[row('a','chatgpt'),row('a','claude'),row('b','chatgpt')]
  pairs=summary.paired_problems([c],records)
  self.assertEqual(len(pairs),1)
  text=summary.summary_sections([c],records,[])
  self.assertIn('challenges/example/problems/a/index.html',text)
  self.assertNotIn('Large',text)
  self.assertNotIn('id="timing"',text)
 def test_minimization_label(self):
  base=dict(archived_public_best='-0.99119',feasible='True',comparison='not_improved')
  self.assertIn('>Worse</small>',summary.score_cell(dict(base,official_fitness='-0.989777'),6))
  self.assertIn('>Improved</small>',summary.score_cell(dict(base,official_fitness='-0.992452'),6))
  self.assertIn('>Matched</small>',summary.score_cell(dict(base,official_fitness='-0.99119'),6))
 def test_website_sections_link(self):
  html=site.home(self.manifests)
  self.assertLess(html.index('id="question"'),html.index('id="results"'))
  self.assertIn('Given only a simple prompt, two frontier language models would have won all 12 challenges',html)
  self.assertNotIn('Above best',html)
  self.assertIn('>Worse</small>',html)
  for frag in ['question','results','timing','design','challenge-reports']:
   self.assertIn('href="#'+frag+'"',html)
   self.assertIn('id="'+frag+'"',html)
if __name__=='__main__':unittest.main()
