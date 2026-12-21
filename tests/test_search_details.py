"""Recorded-point data remain distinct from true evaluation counters."""
import csv, gzip, hashlib, json, sys, tempfile, unittest, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from plot_search_details import Originals, points, save_rows, records, ROOT
class SearchDetailsTest(unittest.TestCase):
    def test_hash_checked_archive_restoration(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'originals';model=base/'chatgpt';model.mkdir(parents=True)
            data=b'elapsed_s,score\n1,-3\n'
            with zipfile.ZipFile(model/'07-wrong.zip','w') as z:z.writestr('folder/evaluations.csv',b'wrong')
            with zipfile.ZipFile(model/'07-right.zip','w') as z:z.writestr('folder/evaluations.csv',data)
            dest=Path(d)/'staged/evaluations.csv'
            self.assertTrue(Originals(base).restore(dest,hashlib.sha256(data).hexdigest(),'chatgpt',7))
            self.assertEqual(dest.read_bytes(),data)
            self.assertFalse(Originals(base).restore(Path(d)/'missing/evaluations.csv','0'*64,'chatgpt',7))
    def test_preserve_non_improvements_and_score_convention(self):
        rows=[{'elapsed_seconds':str(i),'score':str(v),'stage':'search'} for i,v in enumerate([-3,-2,-4],1)]
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/'plot.csv.gz'
            self.assertEqual(save_rows(dest,points(None,'chatgpt',3,rows)),3)
            self.assertEqual([float(r['y']) for r in records(dest)],[-3,-2,-4])
    def test_trappist_uses_feasible_objective_pairs_not_hypervolume(self):
        rows=[{'status':'ok','delta_v_m_s':'10','days':'1800','phase':'wide'},
              {'status':'failed','delta_v_m_s':'3','days':'100','phase':'wide'}]
        self.assertEqual(list(points(None,'chatgpt',2,rows)),[(10.,1800.,'wide','Logged feasible trajectories')])
    def test_bundled_plot_tables(self):
        for p in (ROOT/'results/search-details').rglob('plot.json'):
            info=json.loads(p.read_text())
            if info['status']=='available':
                table=p.parent/'plot-points.csv.gz'
                with table.open('rb') as f:self.assertEqual(hashlib.file_digest(f,'sha256').hexdigest(),info['plot_points_sha256'])
                with gzip.open(table,'rt',newline='') as f:self.assertEqual(sum(1 for _ in csv.DictReader(f)),info['points'])
                if info.get('evaluation_count_plot'):
                    self.assertEqual(p.parent.relative_to(ROOT/'results/search-details').as_posix(),'08-interferometric-mission/tiny/chatgpt')
                    self.assertEqual(info['points'],7)
if __name__=='__main__':unittest.main()
