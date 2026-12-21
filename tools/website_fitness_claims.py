"""Show original, independently evaluated and subsequently reproducible fitness."""
from html import escape
from pathlib import Path
import re
from common import ROOT, load_json, problem_path, write_json
from fitness_claims import comparison_fields, load_claim

LABELS={
    'exact':'Exact match',
    'within_reported_precision':'Matches reported precision',
    'within_evaluator_tolerance':'Within evaluator tolerance',
    'different':'Different',
    'unavailable':'No original claim available',
}


def details(c,p,root,content):
    cid,pid=c['challenge_id'],p['problem_id']
    folder=ROOT/'challenges'/cid/'problems'/pid
    rows=[]
    for model,name in [('chatgpt','ChatGPT'),('claude','Claude')]:
        if not (folder/model/'metadata.json').is_file():continue
        meta=load_json(folder/model/'metadata.json')['result'];baseline=meta['official_fitness']
        claim=load_claim(cid,pid,model)
        fields=comparison_fields(cid,pid,model,baseline)
        status=fields['reported_fitness_agreement']
        source='—'
        if claim:
            src=claim['source']
            filename=f'{model}-reported-result.json'
            target=ROOT/'docs/assets'/cid/pid/filename
            target.parent.mkdir(parents=True,exist_ok=True)
            write_json(target,dict(**claim,independently_verified_fitness=baseline,agreement=status))
            loc=f'line {src["line"]}' if 'line' in src else src['json_pointer']
            source=f'<a href="{root}assets/{cid}/{pid}/{filename}">{escape(Path(src["archive_member"] or src["repository_path"]).name)}</a><small class="muted fitness-source-location">{escape(loc)}</small>'
        # Pending official evaluations must not be presented as independently verified.
        display='Pending official check' if baseline is None else str(baseline)
        outcome='Physical objective agrees; official check pending' if baseline is None and claim and meta.get('physical_feasible') and float(claim['reported_fitness'])==meta.get('derived_fitness') else LABELS[status]
        rows.append(f'<tr><th scope="row">{name}</th><td class="summary-score">{escape(fields["reported_fitness_text"] or "—")}</td><td class="summary-score">{escape(display)}</td><td>{outcome}</td><td>{source}</td></tr>')
    if not rows:return content
    table='<h3 id="fitness-validation">Reported versus independently verified fitness</h3><p>We compare the score in each model’s original deliverables with our independent evaluation of its delivered solution or solution set. The source links identify the exact original file and score location.</p><div class="scroll"><table><thead><tr><th>Model</th><th>Original reported fitness</th><th>Independently verified fitness</th><th>Agreement</th><th>Original source</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div><p class="muted">A rounded report agrees when the independently evaluated value is within half a unit of its last reported decimal place. The saved-solution verification command below recomputes fitness and checks both values.</p>'
    match=re.search(r'<section[^>]*id="results"[^>]*><h2>[^<]+</h2>',content)
    if not match:raise ValueError(f'No results section in {cid}/{pid}')
    return content[:match.end()]+table+content[match.end():]


def hub_details(content):
    match=re.search(r'<section[^>]*id="results"[^>]*><h2>[^<]+</h2>',content)
    if not match:return content
    note='<p>Each linked problem report distinguishes the original model-reported score from the independent evaluation, including any pending official checks.</p>'
    return content[:match.end()]+note+content[match.end():]
