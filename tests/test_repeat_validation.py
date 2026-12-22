"""Public repeat-validation assessment has no raw logs and preserves references."""
import collections
import csv
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
KEY=('challenge','problem_id','model')


class RepeatValidationTests(unittest.TestCase):
    def test_sanitized_summary(self):
        path=ROOT/'results/repeat-validation.csv'
        with path.open(newline='') as f:
            rows=list(csv.DictReader(f))
        meta=json.loads((ROOT/'results/repeat-validation-evidence.json').read_text())
        groups=collections.defaultdict(list)
        for row in rows:
            groups[tuple(row[k] for k in KEY)].append(row)
            self.assertRegex(row['batch_sha256'],r'^[0-9a-f]{64}$')
            if row['current_fitness']:
                self.assertRegex(row['result_sha256'],r'^[0-9a-f]{64}$')
            else:
                self.assertFalse(row['feasible'])
                self.assertFalse(row['matches_ai_reported'])
            if row['status']=='passed':
                self.assertEqual((row['feasible'],row['matches_ai_reported'],row['matches_validated']),
                                 ('True','True','True'))
        self.assertEqual(len(groups),meta['total_cases'])
        self.assertEqual(sum(any(r['status']=='passed' for r in v) for v in groups.values()),meta['counts']['matched'])
        self.assertEqual(sum(bool(r['current_fitness']) for r in rows),meta['evaluated_attempts'])
        self.assertNotIn('/Users/',path.read_text())
        self.assertNotIn('/Users/',json.dumps(meta))
        self.assertEqual((ROOT/'docs/assets/repeat-validation.csv').read_bytes(),path.read_bytes())
        self.assertEqual((ROOT/'docs/assets/repeat-validation-evidence.json').read_bytes(),
                         (ROOT/'results/repeat-validation-evidence.json').read_bytes())
        self.assertIn('Repeat validation',(ROOT/'docs/validate/index.html').read_text())


if __name__=='__main__':unittest.main()
