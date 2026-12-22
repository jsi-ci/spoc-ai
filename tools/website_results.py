"""One source of truth for the website's score comparisons and result tables."""
from decimal import Decimal
from functools import lru_cache
from html import escape
from pathlib import Path
import csv
from common import ROOT, load_json, problem_path
from study_summary import duration
from fitness_claims import comparison_fields

MODELS=('chatgpt','claude')
NAMES={'chatgpt':'ChatGPT','claude':'Claude'}
# Reader-facing terminology; the compatibility keys in JSON reports are unchanged.
PUBLIC='Public best'
REPORTED='AI-reported fitness'
VALIDATED='Validated fitness'
REPRODUCED='Reproduced fitness'
AGREEMENT={'exact':'Yes — exact','within_reported_precision':'Yes — reported precision',
           'within_evaluator_tolerance':'Yes — evaluator tolerance','different':'No','unavailable':'Unavailable'}

def csv_rows(name):
    with (ROOT/'results'/name).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))

@lru_cache(maxsize=1)
def summary_index():
    return {(r['challenge'],r['problem_id'],r['model']):r for r in csv_rows('summary.csv')}

@lru_cache(maxsize=1)
def timing_index():
    return {(r['challenge'],r['model']):r for r in csv_rows('challenge-timing.csv')}

def record(c,p,model):
    cid,pid=c['challenge_id'],p['problem_id']
    row=summary_index()[cid,pid,model]
    m=load_json(problem_path(cid,pid)/model/'metadata.json')
    r=m['result']
    if str(r['official_fitness'])!=row['official_fitness'] and Decimal(str(r['official_fitness']))!=Decimal(row['official_fitness']):
        raise ValueError(f'Inconsistent fitness metadata: {cid}/{pid}/{model}')
    fields=comparison_fields(cid,pid,model,r['official_fitness'])
    return row,m,fields

def display(value,places=None):
    if value is None or value=='':return '—'
    d=Decimal(str(value))
    if places is None:answer=format(d,',f')
    else:
        answer=format(d,f',.{places}f')
        if '.' in answer:answer=answer.rstrip('0').rstrip('.')
    return answer.replace('-','−')

def score(value,places=None):
    return '<span class="fitness-number" title="'+escape(str(value),quote=True)+'">'+display(value,places)+'</span>' if value is not None else '—'

def comparison_label(row):
    if row['feasible']!='True':return 'Infeasible','below'
    if row['comparison']=='numerical improvement due to summation order':return 'Numerically lower','same'
    if row['comparison'] in ('matched','matched_optimum') or Decimal(row['official_fitness'])==Decimal(row['archived_public_best']):return 'Matched','same'
    return ('Improved','improved') if Decimal(row['official_fitness'])<Decimal(row['archived_public_best']) else ('Worse','below')

def outcome(row):
    label,style=comparison_label(row)
    return f'<span class="outcome {style}">{label}</span>'

def row(label,values,cls=''):
    return '<tr'+(f' class="{cls}"' if cls else '')+'><th scope="row">'+escape(label)+'</th>'+''.join('<td>'+str(v)+'</td>' for v in values)+'</tr>'

def paired_table(rows,cls='paired-results'):
    return '<div class="scroll"><table class="'+cls+'"><thead><tr><th scope="col">Measure</th><th scope="col" class="gpt-heading">ChatGPT</th><th scope="col" class="claude-heading">Claude</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'

def property_rows(num,pid,results):
    g,a=results
    def prop(label,fn):return row(label,[escape(str(fn(r))) for r in (g,a)])
    def integer(key):return lambda r:f'{r[key]:,}'
    def dec(key,n=3):return lambda r:display(r[key],n)
    cfg={
        '01':[('Exact minimum material',dec('exact_min_material',6)),('Asteroids delivered',integer('delivered_asteroids')),('Minimum window gap (days)',dec('minimum_gap_days'))],
        '02':[('Nondominated tours',integer('nondominated_count')),('Distinct planet orders',integer('unique_planet_sequences')),('Shortest tour (days)',dec('min_time_days'))],
        '03':[('Material totals (three resources)',lambda r:' / '.join(display(x,4) for x in r['material_totals'])),('Transfers',lambda r:f'{r["stops_including_start"]-1:,}'),('Total Δv (m/s)',dec('total_delta_v_m_s',2))],
        '04':[('Nondominated designs',integer('nondominated_count')),('Satellites per design',lambda r:'–'.join(map(str,r['satellite_count_range']))),('Distinct rover-site sets',integer('distinct_rover_sets')),('Minimum rover separation (km)',dec('min_rover_km'))],
        '05':[('Samples reached',lambda r:f'{r["samples_reached"]} / 30'),('Longest mission (moves)',integer('longest_mission_moves'))],
        '06':[('Arrival-time spread',dec('arrival_spread',6)),('Total jumps',integer('total_jumps')),('Distinct departure nodes',integer('distinct_departure_nodes'))],
        '07':[('Cubes correctly placed',lambda r:f'{r["typed_matches"]:,} / {r["cube_count"]:,}'),('Legal commands',integer('legal_commands'))],
        '08':[('Visible satellites (three observations)',lambda r:' / '.join(str(x['visible_satellites']) for x in r['epochs'])),('Distinct baselines (three observations)',lambda r:' / '.join(str(x['distinct_nonzero_baselines']) for x in r['epochs']))],
        '09':[('Selected trade-off solutions',integer('solution_count'))],
        '10':[('Targets visited',integer('targets')),('Exceptional transfers',integer('exception_count')),('Maximum Δv (m/s)',dec('max_delta_v_m_s',3))],
        '11':[('Spacecraft',integer('spacecraft')),('Waveform MSE',dec('mse',10)),('Distinct orbits',integer('unique_orbits'))],
        '12':[('Selected transfers',integer('selected'))],
    }
    out=[prop(label,fn) for label,fn in cfg[num]]
    if num=='12' and pid=='trajectory-matching':
        out.extend([prop('Delivered mass (kg)',dec('total_delivered_mass_kg')),prop('Flights passing ESA evaluator',integer('official_validated_transfers')),prop('Capacity-limited transfers',integer('capacity_limited_transfers'))])
    return out

def problem_results(c,p):
    records=[record(c,p,m) for m in MODELS]
    g,a=records
    public=g[0]['archived_public_best']
    if Decimal(public)!=Decimal(a[0]['archived_public_best']):raise ValueError('Public benchmarks differ')
    rows=[row(PUBLIC,[score(public),score(public)],'benchmark-row'),
          row(REPORTED,[score(f['reported_fitness_text']) for _,_,f in records]),
          row(VALIDATED,[score(r['official_fitness']) for r,_,_ in records],'validated-row'),
          row('Matches AI-reported fitness',[escape(AGREEMENT[f['reported_fitness_agreement']]) for _,_,f in records]),
          row('Compared with public best',[outcome(r) for r,_,_ in records]),
          row('Feasible',['Yes' if m['result']['feasible'] else 'No' for _,m,_ in records])]
    rows+=property_rows(c['challenge_id'][:2],p['problem_id'],[m['result'] for _,m,_ in records])
    if len(c['problems'])==1:rows.append(row('Total task time',[escape(duration(timing_index()[c['challenge_id'],m]['total_elapsed_seconds'])) for m in MODELS]))
    return '<p class="muted">Lower fitness is better. Public best checked on December 18.</p>'+paired_table(rows)

def hub_results(c):
    rows=[]
    for p in c['problems']:
        g,a=[record(c,p,m) for m in MODELS]
        pub=g[0]['archived_public_best']
        vals=[score(r['official_fitness'],9 if c['challenge_id'].startswith('08') else 6)+'<small>'+outcome(r)+'</small>' for r,_,_ in (g,a)]
        link=f'<a href="problems/{escape(p["problem_id"])}/index.html">{escape(p["title"])}</a>'
        rows.append(f'<tr><th scope="row">{link}</th><td>{score(pub,9 if c["challenge_id"].startswith("08") else 6)}</td>'+''.join(f'<td>{x}</td>' for x in vals)+'</tr>')
    times=[duration(timing_index()[c['challenge_id'],m]['total_elapsed_seconds']) for m in MODELS]
    return '<p class="muted">Validated fitness (lower is better). Public best checked on December 18.</p><div class="scroll"><table class="hub-results"><thead><tr><th scope="col">Problem</th><th scope="col">'+PUBLIC+'</th><th scope="col" class="gpt-heading">ChatGPT</th><th scope="col" class="claude-heading">Claude</th></tr></thead><tbody>'+''.join(rows)+'</tbody><tfoot><tr><th scope="row" colspan="2">Total task time (whole challenge)</th>'+''.join('<td>'+escape(x)+'</td>' for x in times)+'</tr></tfoot></table></div><p class="muted">The models worked on these problems in a single session. Search stages can overlap, so the task time belongs to the whole challenge.</p>'

def problem_href(c,p,root=''):
    return root+'challenges/'+c['challenge_id']+'/'+('problems/'+p['problem_id']+'/' if len(c['problems'])>1 else '')+'index.html'

def problem_label(c,p):
    return c['title']+(' — '+p['title'] if len(c['problems'])>1 else '')

def problem_key(c,p):
    return c['challenge_id']+'-'+p['problem_id']
