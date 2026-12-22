"""Reader-facing summary of independent fresh-run reproduction attempts.

A quick test or a replay with optimized inputs is not a full reproduction.
The underlying execution tools and evidence retain their detailed records.
"""
from html import escape
from website_results import record, score, problem_href, problem_label, problem_key, MODELS, REPRODUCED, comparison_label
from decimal import Decimal

# (status, reproduced fitness or None, brief limitation); 'match' obtains the
# exact validated reference when the documented fresh run recovered it.
STATUS={
('01','main'):(('Incomplete reconstruction',None,'The optimized starting pool and its generation history are incomplete.'),('Incomplete reconstruction',None,'The optimized load pools and winning code revision are incomplete.')),
('02','main'):(('Quick test passed',None,'Earlier search stages are missing; complete run not tested.'),('Quick test passed',None,'Earlier search stages and settings are missing; complete run not tested.')),
('03','main'):(('Matched fitness and schedule','match','Both transfer graphs are regenerated.'),('Quick test passed','-10.86286346586409','Two historical populations and their merge are missing.')),
('04','main'):(('Matched solution set','match','The 21 starting designs were regenerated.'),('Quick test passed',None,'Full timed run not tested.')),
('05','main'):(('Matched decision vector','match','Linux reference evaluation. Native macOS score differs slightly.'),('Build test passed',None,'Full run not tested; earlier search settings differ.')),
('06','main'):(('Matched fleet','match','Intermediate structures regenerated from ESA data.'),('Preflight passed',None,'Historical cut-generation sequence is missing.')),
('07','iss'):(('Different fitness','-0.9912992357436803','Final refinement matches only from a saved optimized path.'),('Quick test passed','-0.947353321575544','Winning planner revision is missing.')),
('07','jwst'):(('Different fitness','-0.9900835111111111','Final refinement matches only from a saved optimized path.'),('Build test passed',None,'Full timed run not tested.')),
('07','enterprise'):(('Different fitness','-0.9940336776212834','Final refinement matches only from a saved optimized path.'),('Build test passed',None,'Winning planner revision is missing.')),
('08','tiny'):(('Matched vector and fitness','match','Intermediate grids regenerated.'),('Matched fitness, different vector','match','The saved score is the mathematical optimum.')),
('08','dro'):(('Matched vector and fitness','match','Intermediate grids regenerated.'),('Quick test passed',None,'Full timed run not tested.')),
('08','halo'):(('Matched vector and fitness','match','Intermediate grids regenerated.'),('Quick test passed',None,'Full timed run not tested.')),
('09','small'):(('Matched solution set','match','Starts from ESA graph data.'),('Matched solution set','match','The 60-second run recovered the set.')),
('09','medium'):(('Matched solution set','match','All 102 intermediate orders regenerated.'),('Short trial reproduced',None,'Earlier winning trees and code revisions are missing.')),
('09','large'):(('Matched fitness and objective pairs','match','19 of 20 vectors match exactly.'),('Short trial reproduced',None,'Earlier winning trees and code revisions are missing.')),
('10','small'):(('Equivalent fitness and route','equivalent','Fitness differs by about 4.26 × 10⁻¹⁴ days; vector differs.'),('Preflight passed',None,'Full run not tested.')),
('10','medium'):(('Matched route and fitness','match','Intermediate tours and schedules regenerated.'),('Preflight passed',None,'Delivered flight tables use different timing settings.')),
('10','large'):(('Matched route and fitness','match','Intermediate tours and schedules regenerated.'),('Preflight passed',None,'Earlier route-splicing code and search states are missing.')),
('11','main'):(('No feasible fleet','3897.86949883','Refinement matches only from saved LP and parent proposals.'),('Quick test: 29 spacecraft','29','Full 2,700-second run not tested.')),
('12','matching-i'):(('Different fitness','-33565.989','Final refinement matches only from a saved optimized population.'),('Not tested',None,'Earlier search code and populations are missing.')),
('12','matching-ii'):(('Matched solution and fitness','match','The 110-evaluation search repeated from ESA data.'),('Quick test passed','-73846.00300000008','Full 1,800-second run not tested; earlier search states missing.')),
('12','trajectory-matching'):(('No complete fleet in bounded test',None,'Final refinement matches only with saved optimized arc files.'),('Not tested',None,'Earlier search states and code revisions are incomplete.')),
}

def statuses(c,p):return STATUS[c['challenge_id'][:2],p['problem_id']]

def render_status(c,p,model,entry):
    label,value,note=entry
    r,_,fields=record(c,p,model)
    validated=r['official_fitness'];public=r['archived_public_best']
    matches_reference=value=='match'
    if matches_reference:value=validated
    elif value=='equivalent':value=None
    # Distinguish a quick run score from a full reproduction.
    s='<strong>'+escape(label)+'</strong>'
    if value is not None:
        s+='<span class="reproduced-score">'+('Quick-test fitness: ' if label.startswith('Quick test') else REPRODUCED+': ')+score(value,9)+'</span>'
        if label.startswith(('Different','Quick test','No feasible')):
            s+='<small>Validated fitness: '+score(validated,9)+'</small>'
        if label!='No feasible fleet':
            verdict='Improved on' if Decimal(value)<Decimal(public) else 'Matched' if Decimal(value)==Decimal(public) else 'Worse than'
            # Avoid implying a physical improvement from floating-point roundoff.
            if matches_reference:
                verdict={'Improved':'Improved on','Matched':'Matched','Numerically lower':'Numerically lower than','Worse':'Worse than','Infeasible':'Infeasible relative to'}[comparison_label(r)[0]]
            s+='<small>'+verdict+' public best</small>'
    s+='<small>'+escape(note)+'</small>'
    return s

def status_table(manifests,root='../'):
    rows=[]
    for c in manifests:
        for p in c['problems']:
            entries=statuses(c,p)
            r,_,_=record(c,p,'chatgpt')
            href=problem_href(c,p,root)+'#results'
            key=problem_key(c,p)
            rows.append(f'<tr id="{key}"><th scope="row"><a href="{href}">{escape(problem_label(c,p))}</a></th><td>{score(r["archived_public_best"],9)}</td>'+''.join('<td>'+render_status(c,p,m,e)+'</td>' for m,e in zip(MODELS,entries))+'</tr>')
    return '<div class="scroll"><table class="reproduction-status"><thead><tr><th scope="col">Problem</th><th scope="col">Public best</th><th scope="col" class="gpt-heading">ChatGPT</th><th scope="col" class="claude-heading">Claude</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'
