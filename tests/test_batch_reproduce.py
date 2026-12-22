"""Batch coordinator tests; use a stub environment, never install or run long searches."""
import csv,json,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import batch_reproduce as b

class BatchTests(unittest.TestCase):
    def test_inventory_and_recipes(self):
        jobs=b.jobs()
        self.assertEqual(len(jobs),44)
        self.assertEqual(sum(j['available'] for j in jobs),44)
        self.assertEqual([(j['challenge'][:2],j['model']) for j in jobs if not j['available']],[])
        for j in jobs:
            if not j['available']:continue
            for phase in ('verify','execute'):
                for linux in (True,False):
                    recipe=b.recipes(j['challenge'],j['problem_id'],j['model'],phase,linux)
                    spec,key=b.recipe_fingerprint(recipe)
                    self.assertTrue(spec['recipe']['name']);self.assertEqual(len(key),14)
            command=b.optimize_command(j,'full',Path('a path'))
            self.assertNotIn('--quick',command)
            self.assertNotIn('--conditional',command)
            self.assertIn('--problem',command)
            if j['quick_supported']:self.assertIn('--quick',b.optimize_command(j,'quick',Path('a path')))
        self.assertEqual(len(b.jobs(['10'],['claude'])),3)
        self.assertEqual(len(b.jobs(['1'],['chatgpt'])),1)

    def test_native_verification_compatibility_recipes(self):
        for cid,num in [('04-quantum-communications-constellations','04'),('09-torso-decompositions','09'),('11-luna-tomato-advertising','11')]:
            j=b.jobs([num],['chatgpt'])[0]
            args=(cid,j['problem_id'],j['model'])
            native=b.recipes(*args,'verify',False)
            linux=b.recipes(*args,'verify',True)
            execute=b.recipes(*args,'execute',False)
            self.assertFalse(native.linux_only)
            self.assertIn('verify-native',native.name)
            self.assertNotEqual(native,linux)
            self.assertNotEqual(native,execute)
        for num in ('08','12'):
            j=b.jobs([num],['chatgpt'],['trajectory-matching'] if num=='12' else None)[0]
            self.assertTrue(b.recipes(j['challenge'],j['problem_id'],j['model'],'verify',False).linux_only)

    def test_logistics_verify_only(self):
        for model in ('chatgpt','claude'):
            for pid in ('matching-i','matching-ii'):
                r=b.recipes('12-luna-tomato-logistics',pid,model,'verify',False)
                self.assertEqual(r.packages,('numpy==2.3.5',))
                self.assertFalse(r.linux_only)
                self.assertFalse(r.special)
                self.assertFalse(r.requirements)
            r=b.recipes('12-luna-tomato-logistics','trajectory-matching',model,'verify',False)
            self.assertTrue(r.linux_only)
            self.assertEqual(r.special,'logistics')

    def test_interferometric_runtime_includes_tbb(self):
        r=b.recipes('08-interferometric-mission','tiny','chatgpt','verify',True)
        self.assertIn('tbb=2021.*',r.conda_packages)
        prefix=ROOT/'runs'/'example-prefix'
        extra=b.Batch.extra_env(None,r,prefix)
        self.assertEqual(extra['LD_LIBRARY_PATH'].split(b.os.pathsep),
                         [str(prefix/'interferometric-venv/lib'),str(prefix/'lib')])
        self.assertTrue(r.linux_only)
    def test_saved_solution_environments_are_shared_and_lightweight(self):
        for j in b.jobs():
            cid,pid=j['challenge'],j['problem_id']
            for linux in (True,False):
                a=b.recipes(cid,pid,'chatgpt','verify',linux)
                c=b.recipes(cid,pid,'claude','verify',linux)
                self.assertEqual(a,c,(cid,pid,linux))
                self.assertEqual(a.linux_only if not linux else False,
                    (cid.startswith('08-') or cid.startswith('12-') and pid=='trajectory-matching') if not linux else False)
        for num in ('02','06','07','09','10'):
            j=b.jobs([num],['chatgpt'])[0]
            args=(j['challenge'],j['problem_id'],'chatgpt')
            for linux in (True,False):
                self.assertNotEqual(b.recipes(*args,'verify',linux),b.recipes(*args,'execute',linux))
        for num,excluded in [('06',('highspy','numba','igraph','scipy')),('07',('scipy',)),('09',('numba','igraph','networkx'))]:
            j=b.jobs([num],['chatgpt'])[0]
            r=b.recipes(j['challenge'],j['problem_id'],'chatgpt','verify',True)
            spec=' '.join(r.packages+r.conda_packages)+' '.join((ROOT/f).read_text() for f in r.requirements)
            for x in excluded:self.assertNotIn(x,spec)
        j=b.jobs(['10'],['chatgpt'])[0]
        r=b.recipes(j['challenge'],j['problem_id'],'chatgpt','verify',False)
        spec=(ROOT/r.yaml).read_text()
        self.assertNotIn('  - cxx-compiler',spec)
        self.assertNotIn('  - make',spec)
        self.assertNotIn('make',b.recipes(j['challenge'],j['problem_id'],'chatgpt','verify',True).conda_packages)

    def test_batch_summary_keeps_reference_and_current_fitness_distinct(self):
        from batch_summary import rows
        j=b.jobs(['12'],['chatgpt'],['matching-i'])[0]
        j['steps']={'archived':{'status':'passed','dictionary':'result.json'}}
        with tempfile.TemporaryDirectory(dir=ROOT) as td:
            p=Path(td)
            (p/'result.json').write_text(json.dumps({'recomputed_fitness':-33567.56399999998,'feasible':True,
               'matches_reported_fitness':True,'matches_independently_verified_fitness':True}))
            row=list(rows({'jobs':[j],'mode':'verify'},p))[0]
            self.assertEqual(row['current_fitness'],-33567.56399999998)
            self.assertTrue(row['matches_ai_reported'])
            self.assertTrue(row['matches_validated'])
            self.assertEqual(row['compared_with_public_best'],'matched')

    def test_json_identity(self):
        j=b.jobs(['01'],['chatgpt'])[0]
        v={k:j[k] for k in ('challenge','problem_id','model')}
        self.assertEqual(b.parse_dictionary('solver log\n'+json.dumps(v,indent=2)+'\n',j),v)
        self.assertIsNone(b.parse_dictionary(json.dumps({**v,'model':'claude'}),j))
        self.assertIsNone(b.parse_dictionary(json.dumps(v)+'\ninvalid trailing text',j))

    def test_batch_receipt_and_failed_check(self):
        j=b.jobs(['01'],['chatgpt'])[0]
        ident={k:j[k] for k in ('challenge','problem_id','model')}
        with tempfile.TemporaryDirectory(dir=ROOT) as td:
            root=Path(td);batchdir=root/'batch';batchdir.mkdir()
            state={'jobs':[j],'environments':{},'mode':'full'}
            class Stub(b.Batch):
                def environment(self,r):
                    return (root,r)
                def call(self,cmd,log,**kwargs):
                    log.parent.mkdir(parents=True,exist_ok=True)
                    out=log.with_suffix('.stdout.txt');err=log.with_suffix('.stderr.txt')
                    err.write_text('diagnostic')
                    if 'tools/optimize.py' in cmd:
                        d=Path(cmd[cmd.index('--out')+1]);d.mkdir(parents=True)
                        with zipfile.ZipFile(d/'run-report.zip','w') as z:
                            z.writestr('run.json',json.dumps({**ident,'status':'completed_full'}))
                            z.writestr('solution.json','[]')
                        out.write_text('generated test receipt');rc=0
                    elif 'tools/verify_run.py' in cmd:
                        out.write_text(json.dumps({**ident,'match':False}));rc=2
                    else:
                        out.write_text('message\n'+json.dumps(ident));rc=0
                    return dict(returncode=rc,timed_out=False,stdout=str(out.relative_to(batchdir)),stderr=str(err.relative_to(batchdir)))
            # Keep all figures and generated test data under a temporary directory.
            with patch.object(b,'ROOT',root),patch.object(b,'recipe_fingerprint',return_value=({},'test-key')):
                runner=Stub(batchdir,'conda',state)
                for phase in ('archived','execute','new_verification'):runner.step(j,phase,'full')
                self.assertEqual(j['steps']['archived']['status'],'passed')
                self.assertEqual(j['steps']['new_verification']['status'],'failed')
                with zipfile.ZipFile(runner.archive()) as z:
                    self.assertIn('batch.json',z.namelist())
                    rows=list(csv.DictReader(z.read('summary.csv').decode().splitlines()))
                    self.assertEqual([r['check'] for r in rows],['validation','reproduction'])
                    self.assertEqual(rows[1]['status'],'failed')
                    self.assertEqual(rows[1]['current_fitness'],'')
                    self.assertTrue(rows[0]['ai_reported_fitness'])
                    self.assertIn('cases/'+j['key']+'/run-report.zip',z.namelist())
                    self.assertIn('cases/'+j['key']+'/new_verification.json',z.namelist())
                    self.assertIsNone(z.testzip())
                runner.step(j,'execute','full') # resumes without rerunning completed step
                self.assertEqual(len(list((root/'runs').rglob('run-report.zip'))),1)

if __name__=='__main__':unittest.main()
