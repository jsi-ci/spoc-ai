"""The leaderboard evidence and the summary use the same reference values."""
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from audit_public_best import audit

class PublicBestTest(unittest.TestCase):
    def test_all_reference_values(self):
        data=audit(ROOT)
        self.assertEqual(len(data),22)
        self.assertEqual(data,json.loads((ROOT/'results/public-best-evidence.json').read_text()))
        images=[x for x in data if x['evidence_type']=='leaderboard_screenshot']
        self.assertEqual({x['challenge']:x['minimum'] for x in images},{'04-quantum-communications-constellations':-6466.645,'06-wormhole-transportation-network':273.335})

if __name__=='__main__':unittest.main()
