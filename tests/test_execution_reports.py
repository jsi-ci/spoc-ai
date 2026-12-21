"""Regression tests for the audited report and run-directory naming."""
import json,sys,tempfile,unittest,zipfile,io,os,shlex
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import execution_run_label, verification_command, print_run_report
from verify_run import verify_report
import list_runs
REPORT=ROOT/'runs/archived-evidence/v37/results/exploratory-reconstruction/01-delivery-scheduling/main/chatgpt/full-01/run-report.zip'

class ExecutionReportTests(unittest.TestCase):
 def test_budget_labels(self):
  self.assertEqual(execution_run_label('chatgpt',True),'chatgpt-quick')
  self.assertEqual(execution_run_label('chatgpt',False),'chatgpt-full')
  self.assertEqual(execution_run_label('claude',True,'integer'),'claude-quick-integer')
 @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
 def test_archived_report(self):
  result,ok=verify_report(REPORT)
  self.assertTrue(ok)
  self.assertFalse(result['reported_quick'])
  self.assertEqual(result['recomputed_result']['official_fitness'],-9.583812713623047)
  self.assertEqual(result['recomputed_result']['exact_min_material'],'9.583809')
  self.assertEqual(result['reported_algorithm_source_count'],24)
  self.assertTrue(result['reported_algorithm_source_hashes_match'])
  self.assertTrue(result['reported_official_input_hashes_match'])
  self.assertTrue(result['stage_summary_matches'])
  self.assertEqual(result['comparison']['identical_window_count'],4)
  self.assertEqual(result['comparison']['identical_asteroid_triples'],294)
  self.assertTrue(result['comparison']['same_station_order'])
  self.assertEqual(result['convergence']['records'],14)
  historical=json.loads(REPORT.with_name('audit.json').read_text())
  self.assertEqual({key:result[key] for key in historical},historical)
  self.assertTrue(result['matches_new_run_reported_fitness'])
  self.assertFalse(result['matches_historical_reported_fitness'])
  self.assertFalse(result['matches_independently_verified_historical_fitness'])
 @unittest.skipUnless((ROOT/"runs/archived-evidence/v37/results").is_dir(),"Optional local reproduction evidence not installed")
 def test_report_hash_does_not_substitute_for_source_check(self):
  with tempfile.TemporaryDirectory(dir=ROOT) as td:
   path=Path(td)/'altered.zip'
   with zipfile.ZipFile(REPORT) as z,zipfile.ZipFile(path,'w') as new:
    for name in z.namelist():
     data=z.read(name)
     if name=='run.json':
      d=json.loads(data);d['staged_algorithm_sources'][0]['sha256']='0'*64;data=json.dumps(d).encode()
     new.writestr(name,data)
   result,ok=verify_report(path)
   self.assertTrue(result['solution_hash_matches'])
   self.assertFalse(result['reported_algorithm_source_hashes_match'])
   self.assertFalse(ok)
 def test_legacy_run_directory_listing(self):
  with tempfile.TemporaryDirectory(dir=ROOT) as td:
   path=Path(td)/'chatgpt-full'/'123';path.mkdir(parents=True)
   (path/'run.json').write_text(json.dumps({'model':'chatgpt','challenge':'01-delivery-scheduling','problem_id':'main','quick':True,'through':'full','status':'completed_full'}))
   (path/'run-report.zip').touch()
   buf=io.StringIO()
   with patch.object(sys,'argv',['list_runs.py','--root',td]),redirect_stdout(buf):self.assertEqual(list_runs.main(),0)
   self.assertIn('quick | full | completed_full',buf.getvalue())
   self.assertIn('chatgpt-full/123/run-report.zip',buf.getvalue().replace('\\','/'))
  self.assertIn('Verify:',buf.getvalue())
  self.assertIn(verification_command(path/'run-report.zip'),buf.getvalue())

 def test_paste_ready_verification_command(self):
  with tempfile.TemporaryDirectory(prefix='test path with spaces ',dir=ROOT) as td:
   out=Path(td);report=out/'run-report.zip'
   report.touch();(out/'solution.json').write_text('[]')
   buf=io.StringIO()
   with patch('common.Path.cwd',return_value=ROOT),redirect_stdout(buf):
    print_run_report(out)
   cmd=buf.getvalue().splitlines()[-1]
   self.assertIn(str(report.resolve()),cmd)
   self.assertIn('Verify this report (copy and paste):',buf.getvalue())
   if os.name=='nt':
    self.assertEqual(cmd,f'python "{Path("tools/verify_run.py")}" "{report.resolve()}"')
   else:
    self.assertEqual(shlex.split(cmd),['python','tools/verify_run.py',str(report.resolve())])
   with patch('common.Path.cwd',return_value=out):
    cmd=verification_command(report)
   if os.name!='nt':
    self.assertEqual(shlex.split(cmd),['python',str(ROOT/'tools/verify_run.py'),str(report.resolve())])

 def test_report_command_without_solution(self):
  with tempfile.TemporaryDirectory(dir=ROOT) as td:
   out=Path(td);(out/'run-report.zip').touch();buf=io.StringIO()
   with redirect_stdout(buf):print_run_report(out)
   self.assertIn('No returned solution',buf.getvalue())
   self.assertEqual(buf.getvalue().splitlines()[-1],verification_command(out/'run-report.zip'))

if __name__=='__main__':unittest.main()
