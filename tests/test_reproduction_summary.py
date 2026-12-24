"""Regression checks for the consolidated full-run campaign and shared rendering."""
import csv
import json
import re
import sys
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from reproduction_results import index, overview
from verify_run import kttsp_result_agrees
from audit_reproduction_batches import close_wait

class ReproductionSummaryTests(unittest.TestCase):
    def test_counts_and_reference_consistency(self):
        cases=index()
        with (ROOT/'results/summary.csv').open(newline='',encoding='utf-8') as f:
            refs={(r['challenge'],r['problem_id'],r['model']):r for r in csv.DictReader(f)}
        self.assertEqual(set(refs),set(cases))
        self.assertEqual(len(cases),44)
        self.assertEqual(Counter(r['status'] for r in cases.values()),
                         {'feasible':38,'no_solution':2,'infeasible':1,'not_executed':3})
        good=[r for r in cases.values() if r['status']=='feasible']
        self.assertEqual(Counter(r['comparison'] for r in good),
                         {'exact':13,'within_numerical_precision':2,'improved':9,'worse':14})
        self.assertEqual(Counter(r['public_comparison'] for r in good),
                         {'improved':27,'matched':3,'worse':8})
        for k,r in cases.items():
            ref=refs[k]
            self.assertEqual(Decimal(r['validated_fitness']),Decimal(ref['official_fitness']))
            self.assertEqual(Decimal(r['public_best']),Decimal(ref['archived_public_best']))
            self.assertEqual(r['reproduced_fitness'] is not None,r['status']=='feasible')
            if r['status']=='not_executed':
                self.assertIn('AVX-512',r['note'])
        self.assertIn('38/44',overview())
        self.assertIn('30/38',overview())

    def test_roundoff_in_derived_waiting_time_only(self):
        claim={'official_fitness':111.75601477259173,'total_wait_days':6.552389952569836,
               'feasible':True,'targets':10,'total_delta_v_m_s':12.3}
        recomputed=dict(claim,total_wait_days=6.552389952569837)
        self.assertTrue(kttsp_result_agrees(recomputed,claim))
        self.assertTrue(close_wait(claim,recomputed))
        self.assertFalse(kttsp_result_agrees(dict(recomputed,total_wait_days=6.56),claim))
        self.assertFalse(kttsp_result_agrees(dict(recomputed,feasible=False),claim))
        self.assertFalse(kttsp_result_agrees(dict(recomputed,official_fitness=111.75),claim))
        self.assertFalse(close_wait(claim,dict(recomputed,targets=9)))

    def test_website_surfaces(self):
        docs=ROOT/'docs'
        home=(docs/'index.html').read_text(encoding='utf-8')
        table=re.search(r'<table class="study-results">(.*?)</table>',home,re.S).group(1)
        self.assertNotIn('Reproduced',table)
        self.assertNotIn('class="rerun-value"',table)
        self.assertEqual(table.count('<th scope="col"') ,6)
        supplement=re.search(r'<section class="section" id="reproduction">(.*?)</section>',home,re.S).group(1)
        self.assertIn('38 of the 44',supplement)
        self.assertIn('As an additional experiment',supplement)
        self.assertIn('href="reproduce/index.html"',supplement)
        self.assertLess(home.index('id="fitness-validation"'),home.index('id="reproduction"'))
        self.assertIn('id="package-usage"',home)
        repro=(docs/'reproduce/index.html').read_text(encoding='utf-8')
        self.assertIn('most recent batch result',repro)
        self.assertIn('38/44',repro)
        for key,r in index().items():
            cid,pid,model=key
            base=docs/'challenges'/cid
            p=base/'index.html' if pid=='main' else base/'problems'/pid/'index.html'
            html=p.read_text(encoding='utf-8')
            self.assertIn('Reproduced fitness',html)
            self.assertIn('Reproduction status',html)
            self.assertEqual(re.findall(r'<tr class="results-group"><th scope="rowgroup" colspan="3">(.*?)</th>',html),
                             ['AI-delivered solutions','Validation','Reproduction'])
            self.assertLess(html.index('scope="rowgroup" colspan="3">AI-delivered solutions'),html.index('>AI-reported fitness</th>'))
            self.assertLess(html.index('scope="rowgroup" colspan="3">Validation'),html.index('>Validated fitness</th>'))
            self.assertLess(html.index('>Validated fitness</th>'),html.index('scope="rowgroup" colspan="3">Reproduction'))
            self.assertLess(html.index('scope="rowgroup" colspan="3">Reproduction'),html.index('>Reproduced fitness</th>'))
            if r['reproduced_fitness'] is not None:
                self.assertIn('title="'+r['reproduced_fitness']+'"',html)
            elif r['status']=='infeasible':
                self.assertIn('Infeasible solution',html)
            elif r['status']=='not_executed':
                self.assertIn('Not run (AVX-512 required)',html)
            else:
                self.assertIn('No solution returned',html)

if __name__=='__main__':unittest.main()
