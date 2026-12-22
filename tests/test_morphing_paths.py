"""The published terrain plot uses a complete, traceable trajectory export."""
import gzip
import json
from pathlib import Path
import sys
import unittest
from importlib.util import find_spec

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))

@unittest.skipUnless(all(find_spec(p) for p in ('numpy','matplotlib','PIL')), 'Plotting dependencies unavailable')
class MorphingPathsTest(unittest.TestCase):
    def test_published_paths(self):
        from plot_morphing_paths import load_paths
        source=ROOT/'results/05-morphing-rovers-paths.json.gz'
        asset=ROOT/'docs/assets/05-morphing-rovers/main/paths.json.gz'
        self.assertEqual(source.read_bytes(),asset.read_bytes())
        paths=load_paths(source)  # checks the evaluator/vector digests and complete scenario keys
        with gzip.open(source,'rt',encoding='utf-8') as f: data=json.load(f)
        for model, records in paths.items():
            evaluation=data['models'][model]['evaluation']
            self.assertTrue(evaluation['feasible'])
            self.assertEqual(evaluation['samples_reached'],30)
            scenarios={(s['map'],s['scenario']):s for s in evaluation['scenarios']}
            for r in records:
                self.assertEqual([r['x'][0],r['y'][0]],r['start'])
                row=scenarios[r['map'],r['scenario']]
                self.assertEqual(row['moves'],len(r['x'])-1)
                self.assertTrue(row['reached'])
        self.assertEqual((ROOT/'results/05-morphing-rovers-paths.png').read_bytes(),(ROOT/'docs/assets/05-morphing-rovers/main/paths.png').read_bytes())
