"""Shared compact reproduction results, selected from the full-run batch campaign."""
from collections import Counter
from functools import lru_cache
from html import escape
from common import ROOT, load_json

@lru_cache(maxsize=1)
def dataset():
    return load_json(ROOT/'results/reproduction-summary.json')

@lru_cache(maxsize=1)
def index():
    return {(r['challenge'],r['problem_id'],r['model']):r for r in dataset()['results']}

def entry(cid,pid,model):
    return index().get((cid,pid,model))

def label(r):
    if not r:return 'Not tested','same'
    if r['status']=='not_executed':return 'Not run (AVX-512 required)','unavailable'
    if r['status']=='no_solution':return 'No solution returned','below'
    if r['status']=='infeasible':return 'Infeasible solution','below'
    return {
        'exact':('Matches validated','same'),
        'within_numerical_precision':('Matches within numerical precision','same'),
        'improved':('Improves on validated','improved'),
        'worse':('Worse than validated','below'),
    }[r['comparison']]

def public_label(r):
    if not r or r['status']!='feasible':return '—','unavailable'
    return {'matched':('Matched','same'),'improved':('Improved','improved'),
            'worse':('Worse','below'),'numerically_lower':('Numerically lower','same')}[r['public_comparison']]

def badge(r):
    text,style=label(r)
    return f'<span class="outcome {style}">{escape(text)}</span>'

def compact(r,score):
    if not r:return ''
    value=r['reproduced_fitness']
    s=f'<div class="rerun-value"><span class="rerun-label">Reproduced</span> {score(value) if value is not None else "—"}'
    return s+'<small>'+badge(r)+'</small></div>'

def overview():
    cases=list(index().values())
    status=Counter(r['status'] for r in cases)
    comparisons=Counter(r['comparison'] for r in cases if r['status']=='feasible')
    matches=comparisons['exact']+comparisons['within_numerical_precision']
    public=sum(r['public_comparison'] in ('improved','matched','numerically_lower') for r in cases if r['status']=='feasible')
    failed=status['no_solution']+status['infeasible']
    feasible=status['feasible']
    return (f'<div class="repro-overview" aria-label="Reproduction results"><div><b>{feasible}/{len(cases)}</b><span>Feasible new results</span></div>'
            f'<div><b>{matches}</b><span>Matched validated fitness</span></div>'
            f'<div><b>{comparisons["improved"]}</b><span>Improved on validated fitness</span></div>'
            f'<div><b>{public}/{feasible}</b><span>Matched or improved public best</span></div></div>'
            f'<p class="muted">Of the {feasible} feasible results, {comparisons["exact"]} matched exactly, '
            f'{comparisons["within_numerical_precision"]} matched within numerical precision, {comparisons["improved"]} improved and {comparisons["worse"]} were worse. '
            f'{failed} runs did not return a feasible solution; {status["not_executed"]} could not run because their CPU instructions were unavailable.</p>')

def brief():
    cases=list(index().values())
    status=Counter(r['status'] for r in cases)
    feasible=status['feasible']
    cmp=Counter(r['comparison'] for r in cases if r['status']=='feasible')
    matched=cmp['exact']+cmp['within_numerical_precision']
    failed=status['no_solution']+status['infeasible']
    return (f'<p>As an additional experiment, we reran the AI-developed algorithms from the ESA problem data. '
            f'New feasible solutions or approximation sets were obtained for {feasible} of the {len(cases)} model–problem combinations: '
            f'{matched} matched the validated fitness exactly or to numerical precision, {cmp["improved"]} improved on it and '
            f'{cmp["worse"]} obtained worse fitness. {failed} runs did not return a feasible solution, while '
            f'{status["not_executed"]} could not run on the available hardware. '
            f'See <a href="reproduce/index.html">Reproduce</a> for the detailed comparison and instructions.</p>')
