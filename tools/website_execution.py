"""Reader-facing results of the full-run batch reproduction campaign."""
from html import escape
from website_results import record, score, problem_href, problem_label, problem_key, MODELS, REPRODUCED
from reproduction_results import entry, index, badge, public_label, overview

# A case-by-case lookup, retained for coverage tests.
STATUS={(cid[:2],pid):tuple(entry(cid,pid,m) for m in MODELS) for cid,pid,_ in index()}

def render_status(c,p,model,r):
    original,_,_=record(c,p,model)
    text='<strong>'+badge(r)+'</strong>'
    text+='<small>Validated fitness: '+score(original['official_fitness'],9)+'</small>'
    if r['reproduced_fitness'] is not None:
        text+='<span class="reproduced-score">'+REPRODUCED+': '+score(r['reproduced_fitness'],9)+'</span>'
        verdict,style=public_label(r)
        text+='<small>Compared with public best: <span class="outcome '+style+'">'+escape(verdict)+'</span></small>'
    if r['note']:text+='<small>'+escape(r['note'])+'</small>'
    return text

def status_table(manifests,root='../'):
    rows=[]
    for c in manifests:
        for p in c['problems']:
            entries=STATUS[c['challenge_id'][:2],p['problem_id']]
            r,_,_=record(c,p,'chatgpt')
            href=problem_href(c,p,root)+'#results'
            key=problem_key(c,p)
            rows.append(f'<tr id="{key}"><th scope="row"><a href="{href}">{escape(problem_label(c,p))}</a></th><td>{score(r["archived_public_best"],9)}</td>'+''.join('<td>'+render_status(c,p,m,e)+'</td>' for m,e in zip(MODELS,entries))+'</tr>')
    return '<div class="scroll"><table class="reproduction-status"><thead><tr><th scope="col">Problem</th><th scope="col">Public best</th><th scope="col" class="gpt-heading">ChatGPT</th><th scope="col" class="claude-heading">Claude</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'
