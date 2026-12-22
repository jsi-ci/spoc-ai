"""Regression checks for original evidence, verifier comparisons and website."""
import csv
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from common import load_json, problem_path, sha256
from fitness_claims import agreement, comparison_fields
from build_fitness_claims import SOURCES, extract

class FitnessClaimsTests(unittest.TestCase):
    def test_every_available_result_has_original_evidence(self):
        with (ROOT/'results/summary.csv').open(newline='',encoding='utf-8') as f:
            results=list(csv.DictReader(f))
        with (ROOT/'results/fitness-claims.csv').open(newline='',encoding='utf-8') as f:
            claims=list(csv.DictReader(f))
        key=lambda r:(r['challenge'],r['problem_id'],r['model'])
        self.assertEqual({key(r) for r in results},{key(r) for r in claims})
        self.assertEqual(len(claims),len(SOURCES))
        by_key={key(r):r for r in claims}
        for n,p,m,f,loc,literal,places in SOURCES:
            cid=next(c.name for c in (ROOT/'challenges').iterdir() if c.name.startswith(f'{n:02}-'))
            with self.subTest(challenge=cid,problem=p,model=m):
                c=problem_path(cid,p)
                claim=load_json(c/m/'reported-result.json')
                self.assertEqual(claim,extract(c,m,f,loc,literal,places))
                self.assertEqual(sha256(ROOT/claim['source']['repository_path']),claim['source']['sha256'])
                baseline=load_json(c/m/'metadata.json')['result']['official_fitness']
                r=comparison_fields(cid,p,m,baseline)
                if baseline is None:
                    self.assertEqual(load_json(c/m/'metadata.json')['result']['verification_status'],'official_verification_pending')
                    self.assertIsNone(r['matches_reported_fitness'])
                    self.assertIsNone(r['matches_independently_verified_fitness'])
                    physical=load_json(c/m/'physical-verification.json')
                    self.assertTrue(physical['physical_feasible'])
                    self.assertEqual(float(claim['reported_fitness']),physical['derived_fitness'])
                else:
                    self.assertTrue(r['matches_reported_fitness'])
                    self.assertTrue(r['matches_independently_verified_fitness'])
                self.assertEqual(by_key[cid,p,m]['agreement'],r['reported_fitness_agreement'])
                self.assertEqual(by_key[cid,p,m]['reported_fitness'],claim['reported_fitness'])
                self.assertEqual(float(by_key[cid,p,m]['independently_verified_fitness']),baseline)
        self.assertEqual((ROOT/'docs/assets/fitness-claims.csv').read_bytes(),(ROOT/'results/fitness-claims.csv').read_bytes())
    def test_agreement_categories(self):
        self.assertEqual(agreement(-9.593932151794434,'-9.593932','rounded_decimal',6),'within_reported_precision')
        self.assertEqual(agreement(-9.593933,'-9.593932','rounded_decimal',6),'different')
        self.assertEqual(agreement('100.00000001','100',tolerance='0.0000001'),'within_evaluator_tolerance')
        self.assertEqual(agreement(28,'28.0','integer'),'exact')
        self.assertEqual(agreement(None,'28'),'unavailable')
        self.assertEqual(agreement(28,None),'unavailable')
    def test_distinct_comparisons_and_missing_claim(self):
        cid='01-delivery-scheduling'
        observed=-9.593932151794434
        claim=load_json(problem_path(cid,'main')/'claude/reported-result.json')
        claim['reported_fitness']='-8'
        with patch('fitness_claims.load_claim',return_value=claim):
            r=comparison_fields(cid,'main','claude',observed)
            self.assertFalse(r['matches_reported_fitness'])
            self.assertTrue(r['matches_independently_verified_fitness'])
        with patch('fitness_claims.load_claim',return_value=None):
            r=comparison_fields(cid,'main','claude',observed)
            self.assertIsNone(r['matches_reported_fitness'])
        r=comparison_fields(cid,'main','claude',observed,replacement=True)
        self.assertIsNone(r['matches_reported_fitness'])
        self.assertIsNone(r['matches_independently_verified_fitness'])
    def test_website_all_problem_pages(self):
        for manifest in (ROOT/'challenges').glob('*/challenge.json'):
            c=load_json(manifest);cid=c['challenge_id']
            for p in c['problems']:
                page=ROOT/'docs/challenges'/cid
                if len(c['problems'])>1:page=page/'problems'/p['problem_id']
                text=(page/'index.html').read_text()
                self.assertIn('id="results"',text)
                self.assertIn('AI-reported fitness',text)
                self.assertIn('Validated fitness',text)

if __name__=='__main__':unittest.main()
