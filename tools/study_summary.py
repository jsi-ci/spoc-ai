"""Generate paired-model study results and timing sections from audited CSVs."""
import csv
from decimal import Decimal
from html import escape
from math import ceil
from common import ROOT

MODELS=('chatgpt','claude')
VERIFIED='independently_verified_official_evaluator'

def read_csv(path):
    with path.open(newline='',encoding='utf-8') as f:
        return list(csv.DictReader(f))

def paired_problems(manifests,rows):
    """Only show paired independently checked results; retain problem granularity."""
    by_key={(r['challenge'],r['problem_id'],r['model']):r for r in rows}
    pairs=[]
    for c in manifests:
        cid=c['challenge_id']
        for p in c['problems']:
            pid=p['problem_id']
            if p.get('status')!='audited':
                continue
            rs=[by_key.get((cid,pid,model)) for model in MODELS]
            if any(not r or r.get('verification_status')!=VERIFIED for r in rs):
                continue
            # A common benchmark is needed, not two potentially different reference scores.
            if not all(r['archived_public_best'] for r in rs) or Decimal(rs[0]['archived_public_best'])!=Decimal(rs[1]['archived_public_best']):
                raise ValueError(f'Inconsistent paired leaderboard reference for {cid}/{pid}')
            pairs.append((c,p,*rs))
    return pairs

def scoreformat(value,places):
    s=f'{Decimal(value):,.{places}f}'.rstrip('0').rstrip('.')
    return s.replace('-','−')

def score_cell(r,places):
    value=r['official_fitness']
    comp=r['comparison']
    score=Decimal(value);benchmark=Decimal(r['archived_public_best'])
    if r['feasible']!='True':
        label,style='Infeasible','below'
    elif comp=='numerical improvement due to summation order':
        label,style='Numerically lower','same'
    elif score==benchmark or comp in ('matched','matched_optimum'):
        label,style='Matched','same'
    elif score<benchmark:
        label,style='Improved','improved'
    else:
        label,style='Worse','below'
    return f'<td class="summary-score"><span title="{escape(value)}">{scoreformat(value,places)}</span><small class="outcome {style}">{label}</small></td>'

def duration(value):
    secs=round(Decimal(value))
    hours,secs=divmod(secs,3600);minutes,secs=divmod(secs,60)
    return (f'{hours} h {minutes:02} min {secs:02} s' if hours else f'{minutes} min {secs:02} s')

def summary_sections(manifests, results=None, timing=None):
    """Render the currently available two-model results and exact timing evidence."""
    from build_website import sect
    if results is None:results=read_csv(ROOT/'results/summary.csv')
    if timing is None:timing=read_csv(ROOT/'results/challenge-timing.csv')
    pairs=paired_problems(manifests,results)
    if not pairs:return ''
    challenge_ids=list(dict.fromkeys(c['challenge_id'] for c,_,_,_ in pairs))
    total=len(pairs)*2
    feasible=sum(r['feasible']=='True' for _,_,g,c in pairs for r in (g,c))
    improved=sum(r['comparison']=='improved' and r['feasible']=='True' for _,_,g,c in pairs for r in (g,c))
    rows=[]
    for c,p,g,a in pairs:
        cid=c['challenge_id'];pid=p['problem_id'];single=len(c['problems'])==1
        href=f'challenges/{cid}/index.html' if single else f'challenges/{cid}/problems/{pid}/index.html'
        name=c['title'] if single else f'{c["title"]} — {p["title"]}'
        spec=p.get('specification',{})
        n=spec.get('decision_variables')
        dim=f'{n:,}' if n is not None else '—'
        eq=spec.get('explicit_equalities');ineq=spec.get('explicit_inequalities')
        cons=f'<span title="{eq} equality and {ineq} inequality residuals">{eq+ineq:,}</span>' if eq is not None and ineq is not None else '—'
        objective='2' if p['objective_type']=='multi_objective' else '1'
        subtype='<small class="muted">Hypervolume</small>' if objective=='2' else ''
        places=9 if any(r['comparison']=='numerical improvement due to summation order' for r in (g,a)) else 6
        benchmark=g['archived_public_best']
        rows.append(f'<tr><th scope="row"><a href="{escape(href)}">{escape(name)}</a></th><td class="summary-num">{dim}</td><td class="summary-num">{objective}{subtype}</td><td class="summary-num">{cons}</td><td class="summary-score"><span title="{escape(benchmark)}">{scoreformat(benchmark,places)}</span></td>{score_cell(g,places)}{score_cell(a,places)}</tr>')
    delivery=any(r['comparison']=='numerical improvement due to summation order' for _,_,g,a in pairs for r in (g,a))
    precision_note=('<p class="muted">Delivery Scheduling: Claude matches the public fitness; ChatGPT’s slightly lower official score results from floating-point summation order. Both schedules achieve the same exact minimum material total.</p>' if delivery else '')
    if delivery and total-improved==2:
        improvement_note=f'<p class="lede">Both models improved on the public best in {improved//2} of the {len(pairs)} problems shown. In Delivery Scheduling, both reached the same physical objective, with a small difference in the evaluator’s numerical score.</p>'
    else:
        improvement_note=f'<p class="lede">Across the {len(pairs)} problems shown, {improved} of {total} independently verified model results improve on the archived public best.</p>'
    at_least=sum(any(r['comparison'] in ('improved','matched','matched_optimum','numerical improvement due to summation order') for r in (g,a)) for _,_,g,a in pairs)
    if len(pairs)==22:
        improvement_note+=f'<p>At least one model matches or improves on the public best in {at_least} of {len(pairs)} problems. On the remaining problem, Keplerian Tomato Traveling Salesperson — Small, both models fall short. For the multi-problem challenges the combined competition standings determine the projected challenge winner.</p>'
    results_html=sect('Results',''.join([
        f'<p class="eyebrow summary-scope">{len(challenge_ids)} challenges with results available for both models</p>',
        improvement_note,
        f'<div class="bigstats study-stats"><div><b>{len(pairs)}</b><span>Problems compared</span></div><div><b>{feasible}/{total}</b><span>Feasible model results</span></div><div><b>{improved}</b><span>Improvements over the public best</span></div></div>',
        '<p>Independently verified official fitness (lower is better). Public benchmark checked on December 18. Negative hypervolume is the official fitness for the two-objective problems.</p>',
        '<div class="scroll" tabindex="0" role="region" aria-label="Verified fitness comparison"><table class="study-results"><thead><tr><th scope="col">Problem</th><th scope="col">Variables</th><th scope="col">Objectives</th><th scope="col">Explicit<br>constraints</th><th scope="col">Public best</th><th scope="col" class="gpt-heading">ChatGPT</th><th scope="col" class="claude-heading">Claude</th></tr></thead><tbody>',
        ''.join(rows),'</tbody></table></div>',
        precision_note,
        '<p class="muted">Displayed fitness is rounded for readability; the linked reports contain full-precision values. Counts of explicit constraints exclude variable bounds and requirements encoded inside the evaluator. The linked reports give the independent verification and original score source for each result.</p>'
    ]),'results')
    pending=[r for r in results if r.get('verification_status')=='official_verification_pending']
    if pending:
        pending_cids=list(dict.fromkeys(r['challenge'] for r in pending))
        pending_links='; '.join(f'<a href="challenges/{escape(cid)}/index.html">{escape(next(c["title"] for c in manifests if c["challenge_id"]==cid))}</a>' for cid in pending_cids if any(c['challenge_id']==cid for c in manifests))
        if pending_links:
            # Keep these outside the independently verified paired result totals.
            from common import problem_path,load_json
            pending_rows=[]
            for row in pending:
                c=next((c for c in manifests if c['challenge_id']==row['challenge']),None)
                if c is None:continue
                pid=row['problem_id'];m=row['model'];folder=problem_path(row['challenge'],pid)
                claim=load_json(folder/m/'reported-result.json')
                other=next((v for v in results if v['challenge']==row['challenge'] and v['problem_id']==pid and v['model']!=m and v['verification_status']==VERIFIED),None)
                if other is None:continue
                href=f'challenges/{row["challenge"]}/'+(f'problems/{pid}/' if len(c['problems'])>1 else '')+'index.html'
                title=c['title']+' — '+pid.title()
                pending_rows.append(f'<tr><th scope="row"><a href="{escape(href)}">{escape(title)}</a></th><td>{scoreformat(other["official_fitness"],6)}</td><td>{scoreformat(claim["reported_fitness"],6)}</td><td>{scoreformat(row["archived_public_best"],6)}</td></tr>')
            if pending_rows:
                results_html+=sect('Additional reported results','<p>Official-evaluator confirmation is pending for the Claude scores below. They agree with the separate physical audit; these results are not counted in the verified comparison above.</p><div class="scroll"><table><thead><tr><th>Problem</th><th>ChatGPT verified</th><th>Claude reported</th><th>Public best</th></tr></thead><tbody>'+''.join(pending_rows)+'</tbody></table></div>','pending-results')
    time_by_key={(r['challenge'],r['model']):r for r in timing}
    time_rows=[]
    for c in manifests:
        cid=c['challenge_id']
        ts=[time_by_key.get((cid,m)) for m in MODELS]
        if all(r and r['total_elapsed_seconds'] for r in ts):
            time_rows.append((c,*[r['total_elapsed_seconds'] for r in ts]))
    if not time_rows:return results_html
    max_time=max(Decimal(v) for _,g,a in time_rows for v in (g,a))
    # A common linear hour scale. For a wide future range, keep at most 8 ticks.
    tick_hours=max(1,ceil(max_time/Decimal(3600*7)))
    tick_seconds=tick_hours*3600
    ticks=ceil(max_time/tick_seconds)
    axis=ticks*tick_seconds
    labels=''.join(f'<span>{i*tick_hours} h</span>' for i in range(ticks+1))
    bars=[];data_rows=[]
    for c,g,a in time_rows:
        name=escape(c['title'])
        bar_group=[]
        for model,value in zip(MODELS,(g,a)):
            width=100*Decimal(value)/axis
            label='ChatGPT' if model=='chatgpt' else 'Claude'
            bar_group.append(f'<div class="time-bar-row" aria-label="{label}: {duration(value)}"><div class="time-track" style="--tick:{100/ticks:.6f}%"><span class="time-bar {model}" style="width:{width:.6f}%"></span></div><span class="time-value" title="{escape(value)} seconds">{duration(value)}</span></div>')
        bars.append(f'<div class="time-comparison-row"><a href="challenges/{escape(c["challenge_id"])}/index.html">{name}</a><div class="time-bar-pair">{"".join(bar_group)}</div></div>')
        cells=''.join(f'<td>{Decimal(v):,.3f}</td>' for v in (g,a))
        data_rows.append(f'<tr><th scope="row">{name}</th>{cells}</tr>')
    timing_html=sect('Measured time by challenge',f'''<p class="lede">Reported total elapsed wall-clock time for the original tasks, including research, implementation, optimization and the reported final deliverable preparation.</p>
<div class="card timing-figure"><div class="timing-legend"><span><i class="swatch chatgpt"></i> ChatGPT</span><span><i class="swatch claude"></i> Claude</span></div><div class="time-comparison" role="group" aria-label="Original total task time on a common linear scale"><div class="time-axis"><div></div><div class="time-axis-inner"><div class="time-ticks">{labels}</div><div></div></div></div>{''.join(bars)}</div></div>
<p class="muted">Bars share the same linear time scale. These are elapsed times, not equivalent computational budgets or measurements of algorithm speed. Phase definitions and the final measured endpoint vary between experiments; see the linked challenge reports for the original timing breakdowns and limitations.</p>
<details><summary>Reported durations in seconds</summary><div class="scroll" tabindex="0" role="region" aria-label="Exact recorded total elapsed time"><table class="study-timing-table"><thead><tr><th scope="col">Challenge</th><th scope="col" class="gpt-heading">ChatGPT (s)</th><th scope="col" class="claude-heading">Claude (s)</th></tr></thead><tbody>{''.join(data_rows)}</tbody></table></div><p class="muted">Reported totals are shown in seconds; precision differs by original report.</p></details>''','timing')
    return results_html+timing_html
