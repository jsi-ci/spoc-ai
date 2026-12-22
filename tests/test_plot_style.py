"""Check that published plots use the common visual conventions."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from plot_style import MODELS, MARKERS, LINESTYLES, model_step, incumbent_series, public_best
except ImportError:
    plt=None

@unittest.skipIf(plt is None,'Matplotlib unavailable')
class PlotStyleTests(unittest.TestCase):
    def test_right_continuous_steps_and_model_identity(self):
        fig,ax=plt.subplots()
        try:
            for m,(name,color) in MODELS.items():
                line=model_step(ax,m,[2,5,8],[-1,-3,-5],end=10)
                self.assertEqual(line.get_drawstyle(),'steps-post')
                self.assertEqual(line.get_color(),color)
                self.assertEqual(line.get_label(),name)
                self.assertEqual(line.get_marker(),MARKERS[m])
                self.assertEqual(line.get_linestyle(),LINESTYLES[m])
                self.assertEqual(list(line.get_xdata()),[2,5,8,10])
                self.assertEqual(list(line.get_ydata()),[-1,-3,-5,-5])
                self.assertEqual(line.get_markevery(),[0,1,2])
            b=public_best(ax,-4)
            self.assertEqual(b.get_label(),'Public best')
            self.assertEqual(b.get_linestyle(),'--')
            self.assertEqual(list(b.get_ydata()),[-4,-4])
            self.assertNotIn(b.get_color(),[s[1] for s in MODELS.values()])
        finally:plt.close(fig)

    def test_unordered_points_are_rejected(self):
        fig,ax=plt.subplots()
        try:
            with self.assertRaises(ValueError):model_step(ax,'chatgpt',[3,1],[4,2])
        finally:plt.close(fig)

    def test_equal_rounded_times_do_not_worsen_the_incumbent(self):
        x,y=incumbent_series([(2,-2),(1,-1),(2,-5),(2,-3),(3,-4),(4,-6)])
        self.assertEqual(x,[1,2,3,4]);self.assertEqual(y,[-1,-5,-5,-6])

    def test_tiny_claude_actual_recorded_ties(self):
        import csv
        table=ROOT/'challenges/08-interferometric-mission/problems/tiny/claude/convergence.csv'
        with table.open() as f:raw=list(csv.DictReader(f))
        x,y=incumbent_series((float(r['elapsed_seconds']),float(r['fitness'])) for r in raw)
        self.assertEqual(x,[93.859,93.86])
        self.assertTrue(all(b<=a for a,b in zip(y,y[1:])))
        self.assertAlmostEqual(y[-1],-1/7)
