from pathlib import Path
import csv,json,re,html
from collections import Counter
from decimal import Decimal
root=Path(__file__).resolve().parents[1]
docs=root/'docs'
d=json.loads((docs/'data.json').read_text())
ps=d['problems'];groups=list(dict.fromkeys(p['folder'] for p in ps))
E=lambda x:html.escape(str(x),quote=True)
slug=lambda s:re.sub('[^a-z0-9]+','-',s.lower()).strip('-')
url=lambda p:f'challenges/{slug(p["folder"])}/index.html#spec-{p["id"]}'
counts=Counter(p['comparison'] for p in ps)
assert len(ps)==22 and len(groups)==12 and dict(counts)=={'better':18,'tie':3,'below':1}
labels={'better':'Better','tie':'Tie','below':'Below best'}
archive='https://drive.google.com/file/d/12DUe6uD7TsGpXMg8Maf4xD0586TQoOT6/view?usp=sharing'
methods=json.loads((docs/'methods.json').read_text())
charts=json.loads((docs/'chart-data.json').read_text())
replays={p['id']:json.loads((docs/'replay'/f'{p["id"]}.json').read_text()) for p in ps}
boards=json.loads((docs/'leaderboard-audit.json').read_text())
assert len(replays)==22 and all(a['status']=='replayed' for a in replays.values())
vectors=sum(a['vectors'] for a in replays.values())
def link(href,txt,cls=''):
    return f'<a href="{E(href)}"'+(f' class="{cls}"' if cls else '')+'>'+E(txt)+'</a>'
def shell(title,body,base=''):
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="A reproducible research record of AI-generated approaches to ESA Space Optimization Competition problems."><title>{E(title)} | SpOC AI</title><link rel="stylesheet" href="{base}style.css"></head>
<body><header><a class="brand" href="{base}index.html"><abbr title="Space Optimization Competition">SpOC</abbr> / <abbr title="Artificial intelligence">AI</abbr></a><nav aria-label="Main navigation"><a href="{base}index.html#benchmark">Benchmark</a><a href="{base}index.html#results">Results</a><a href="{base}index.html#timing">Timing</a><a href="{base}index.html#reproducibility">Reproducibility</a></nav></header><main>{body}</main><footer>Independent project exploring ESA’s Space Optimization Competition. No ESA affiliation or endorsement implied. Leaderboard comparison date 18 December 2026.</footer></body></html>'''
def scorecell(v):
    # Secondary details belong on their own line.
    parts=re.split(r";\s*|(?=\s+\([^()]+(?:set|vectors)\))",v,maxsplit=1)
    if len(parts)==1:return E(v)
    return '<span class="score">'+E(parts[0])+'</span><small>'+E(parts[1].strip().strip('()'))+'</small>'
def constraint_cell(p):
    n=p["equalities"]+p["inequalities"]
    return f'<span title="Number of explicit equality plus inequality residuals">{n:,}</span><small>{p["equalities"]:,} eq / {p["inequalities"]:,} ineq</small>'
def result_table(items,detail=False,base=''):
    rows=[]
    for p in items:
        name=p['label'].split(' — ')[-1] if detail else p['label']
        rows.append(f'<tr class="result" data-year="{p["year"]}" data-comparison="{p["comparison"]}" data-search="{E(p["label"].lower())}"><td>{link(p["url"] if detail else base+url(p),name)}<small>{E(p["type"])}</small></td><td class="num">{p["dimensions"]:,}</td><td class="num">{p["objectives"]}</td><td class="num">{constraint_cell(p)}</td><td class="num scorecell">{scorecell(p["local"])}</td><td class="num">{E(p["public"])}</td><td><span class="tag {p["comparison"]}">{labels[p["comparison"]]}</span><small>{E(p["rank"])}</small></td></tr>')
    return '<div class="tablewrap"><table class="resultstable"><thead><tr><th>Problem</th><th>Variables</th><th>Objectives</th><th>Explicit<br>constraints</th><th>Local score<br>(replayed)</th><th>Public best*</th><th>Comparison</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'
def timing(t):
    return f'{t["milestone"]}'
times={r['name']:r for r in d['times']}
time_alias={'Mine the Belt':'Mine the Belt','TRAPPIST Tour':'TRAPPIST Tour'}
def minutes(s):return f'{float(s)/60:.1f} min'
def gettime(p):
    return times['Keplerian Tomato TSP' if p['challenge']=='Keplerian Tomato Traveling Salesperson' else p['challenge']]
total_phase=max(t['research']+t['implementation']+t['optimization'] for t in d['times'])
hero=f'''<div class="hero"><p class="eyebrow">ESA Space Optimization Competition · Local artificial intelligence experiment</p>
<h1>A language model outperforms the public leaders in space optimization</h1>
<p class="lede">With a general prompt and the European Space Agency’s published challenge materials, ChatGPT Astra 6.3 Pro designed and ran specialized optimizers for all 12 challenges. Independent local replay confirmed scores better than the public best on 18 of 22 problems, with three ties and one below the best. Comparison based on the 18 December 2026 leaderboard snapshot; no competition submissions were made.</p>
<div class="status verified"><strong>Independent local replay: 22/22 problems.</strong> All final scores reproduced using ESA’s published scoring functions. Two application programming interface (API) compatibility adjustments and a separate hypervolume cross-check are documented in the audit. No entries were submitted to ESA.</div>
<div class="numbers"><div class="number"><strong>12</strong><span>challenges across four editions</span></div><div class="number"><strong>22</strong><span>individual scored problems</span></div><div class="number"><strong class="good">18</strong><span>scores better than archived public best</span></div><div class="number"><strong>3</strong><span>ties; one below public best</span></div></div>
<div class="links">{link('#results','Explore results','button')}{link(archive,'Full experiment archive (Google Drive)','button secondary')}</div></div>'''
edition=''.join(f'<div class="edition"><span class="year">{x["year"]}</span><div><strong>{link(x["source"],x["name"])}</strong><br>{E(x["theme"])}</div></div>' for x in d['editions'])
benchmark=f'''<section id="benchmark"><h2>The benchmark</h2><div class="split"><div><p>The Space Optimization Competition (SpOC) is a series organized by the European Space Agency’s (ESA) Advanced Concepts Team with the Genetic and Evolutionary Computation Conference (GECCO). Its challenges use fictional space missions to pose hard algorithmic design and optimization tasks. The studied editions cover trajectory design, routing, scheduling, graph decomposition, orbital and robotic assembly, network design, and controller optimization.</p><p><strong>20 to 200,001</strong> decision-vector entries across instances, including padding. Five scored instances use two objectives and a set-based hypervolume score; the other seventeen have a scalar objective. Variables span continuous, discrete and mixed encodings. Constraint handling ranges from permutation and assignment validity to simulated orbital feasibility and collision checks.</p><p><strong>Public evaluation model.</strong> ESA provides Python evaluation code and required problem data. These are white-box benchmarks in the sense of inspectable local objectives and constraints. Additional server-side checks or undisclosed validation conditions have not been independently ruled out. Problem specifications are linked below.</p></div><div class="editions">{edition}</div></div><details><summary>Terminology used in the results</summary><dl class="glossary"><dt>TRAPPIST</dt><dd>Transiting Planets and Planetesimals Small Telescope, after which the TRAPPIST-1 planetary system is named. See <a href="https://science.nasa.gov/universe/10-things-all-about-trappist-1/">system overview</a>.</dd><dt>ISS</dt><dd>International Space Station.</dd><dt>JWST</dt><dd>James Webb Space Telescope.</dd><dt>DRO</dt><dd>Distant retrograde orbit.</dd><dt>TSP</dt><dd>Traveling salesperson problem.</dd><dt>MSE</dt><dd>Mean squared error.</dd><dt>CSV</dt><dd>Comma-separated values.</dd><dt>API</dt><dd>Application programming interface.</dd><dt>UTC</dt><dd>Coordinated Universal Time.</dd><dt>Hypervolume</dt><dd>The volume of objective space dominated by a feasible nondominated set relative to a fixed reference point. In two dimensions it is an area; larger is better, while ESA uses a negative score for minimization.</dd></dl></details></section>'''
results='<section id="results"><h2>Results</h2><p class="meta">Individual problem comparisons only. Lower scores are better; the advertising criterion is spacecraft count after passing the mean squared error (MSE) threshold. *Public best scores are from the supplied 18 December snapshot, and preserved official problem metadata. Full archived score lists were independently recounted for 11 problems. The others use the original reports or summary snapshots, not a fresh live query.</p><div class="filters"><label for="year-filter">Edition</label><select id="year-filter"><option value="">All editions</option>'+''.join(f'<option>{y}</option>' for y in (2022,2023,2024,2026))+'</select><label for="comparison-filter">Comparison</label><select id="comparison-filter"><option value="">All outcomes</option>'+''.join(f'<option value="{k}">{v}</option>' for k,v in labels.items())+'</select><label for="query">Find</label><input id="query" type="search" placeholder="Challenge or problem"><span id="visible-count" class="meta" aria-live="polite">22 problems</span></div>'+result_table(ps)
results+='<p class="meta"><strong>Constraint counts.</strong> The numbers are equality (eq) and inequality (ineq) residuals returned by the official evaluator. Variable bounds and constraints enforced within the encoding or scalar fitness are excluded. Therefore zero explicit residuals does not mean the problem is unconstrained.</p><p class="meta">Estimated placements are reproduced as reported. The scheduling advantage is approximately 0.00000572; precision and server-side ranking matter. Matching I is a tie at the precision supplied. The tiny distant retrograde orbit (DRO) observatory ties seven existing entries; the exact ordering of tied solutions depends on ESA’s ranking convention. The small Keplerian Tomato Traveling Salesperson problem is the only reported individual score below the public best.</p><details><summary>Reported combined challenge standings (points)</summary><div class="tablewrap"><table><thead><tr><th>Challenge</th><th>Projected points</th><th>Comparison</th><th>Reported estimate</th></tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{E(v.replace("**",""))}</td>' for v in (r['label'],r['local'],r['public'],r['rank']))+'</tr>' for r in d['combined'])+'</tbody></table></div><p class="meta">Combined standings depend on rank weights and how other scores shift after insertion. These are the original projected combined standings, not official placements.</p></details></section>'
timings='<section id="timing"><h2>Measured time by challenge</h2><p>Recorded research, initial implementation and optimization intervals. Final verification, packaging and response delivery are not consistently measured.</p><div class="legend">'+''.join(f'<span><i class="dot" style="background:var(--{k})"></i>{lab}</span>' for k,lab in [('research','Research/setup'),('impl','Implementation'),('opt','Optimization/search')])+'</div><div class="timelines">'
for t in d['times']:
    phases=[t[k] for k in ('research','implementation','optimization')]
    timings+='<div class="timeline"><span>'+E(t['name'])+'</span><div class="track" role="img" aria-label="'+E(', '.join(f'{k} {v:.3f} seconds' for k,v in zip(('Research','Implementation','Optimization'),phases)))+'">'+''.join(f'<span title="{k}: {v:.3f} seconds" style="width:{v/total_phase*100:.5f}%;background:var(--{k})"></span>' for k,v in zip(('research','impl','opt'),phases))+'</div><span class="timelabel">'+minutes(sum(phases))+'</span></div>'
timings+='</div><p class="meta">Durations show the sum of the three named phases using a common linear scale. These are not uniformly total task-to-delivery times. Exact figures and latest measured milestone definitions are available in the table below.</p><details><summary>Timing evidence and milestone definitions</summary><div class="tablewrap"><table><thead><tr><th>Challenge</th><th>Research (s)</th><th>Implementation (s)</th><th>Search (s)</th><th>Latest measured milestone</th><th>Other measured work</th></tr></thead><tbody>'+''.join(f'<tr><td>{E(t["name"])}</td><td class="num">{t["research"]:,.3f}</td><td class="num">{t["implementation"]:,.3f}</td><td class="num">{t["optimization"]:,.3f}</td><td>{E(t["milestone"])}</td><td>{E(t["other"])}</td></tr>' for t in d['times'])+'</tbody></table></div></details></section>'
prompt_texts=re.findall(r"```text\n(.*?)\n```",(docs/'prompts.md').read_text(),flags=re.S)
assert len(prompt_texts)==2
repro=f"""<section id="reproducibility"><h2>Reproducibility</h2><div class="split"><div><h3>Prompt and experimental protocol</h3><p>The project owner used ChatGPT Astra 6.3 Pro for the twelve challenge tasks. Each prompt was executed independently in a new chat window, with no memory shared between executions. For a challenge with several problems, the second template requested results and deliverables separately where needed. The prompts required local optimization, prohibited consulting competitors' solution descriptions and prohibited submitting to ESA. They allowed experimentation and computational resources without setting an additional local evaluation budget. Model identity, prompt execution and the memory-isolation procedure are owner-reported; the independent audit verifies the numeric results.</p></div><div><h3>Independent verification</h3><p>All {vectors} saved decision vectors across 22 problems reproduced the reported local scores. The replay matched the official evaluator source hashes and checked bounds and returned constraints. The 22 convergence plots and five final Pareto fronts are based on the matching experiment; the fronts use independently replayed objective values.</p><div class="links">{link('verification.html','Independent verification','button secondary')}{link(archive,'Full experiment archive','button secondary')}{link('reported-results.md','Original reported results','button secondary')}</div></div></div><h3>Exact prompts used</h3><p>The challenge name and URL were changed for each task. .</p><details class="prompt" open><summary>Single-problem challenge</summary><pre>{E(prompt_texts[0])}</pre></details><details class="prompt"><summary>Challenge with multiple problems</summary><pre>{E(prompt_texts[1])}</pre></details><p class="meta">{link('prompts.md','Both prompts in Markdown')}</p></section>"""
script='''<script>(()=>{const y=document.getElementById("year-filter"),c=document.getElementById("comparison-filter"),q=document.getElementById("query"),n=document.getElementById("visible-count"),rs=[...document.querySelectorAll("tr.result")];function f(){let k=0;for(const r of rs){const ok=(!y.value||r.dataset.year===y.value)&&(!c.value||r.dataset.comparison===c.value)&&(!q.value||r.dataset.search.includes(q.value.trim().toLowerCase()));r.hidden=!ok;if(ok)k++;}n.textContent=k+" problem"+(k===1?"":"s");}y.addEventListener("change",f);c.addEventListener("change",f);q.addEventListener("input",f);})();</script>'''
(docs/'index.html').write_text(shell('A language model outperforms the public leaders in space optimization',hero+benchmark+results+timings+repro+script),encoding='utf-8')
def scorefmt(v):
    return f"{v:,.12g}"
def timefmt(s):
    if s>=60:return f"{int(s//60)}m {s%60:.2f}s"
    return f"{s:.3f}s"
def auditlabel(x):
    a=replays[x["id"]]
    return f'{a["vectors"]} vector'+("s" if a["vectors"]!=1 else "")+' · official replay '+scorefmt(a["score"])
def phase_name(v):
    if '.csv' in v:
        tag=v.split('/')[0]
        return {'iss_search':'ISS search','meet':'Bidirectional matching','reverse':'Reverse search','polish':'Path shortening','campaign':'Final assembly campaign'}.get(tag,tag.replace('_',' ').capitalize())
    if v.startswith('lp'):
        seed=re.search(r'seed(\d+)',v)
        return 'Linear-programming window search'+(f' (seed {seed.group(1)})' if seed else '')
    if v.startswith('subset_dp_station'):return 'Subset dynamic programming (station 7, material C)'
    if v.startswith('subset-dp'):return 'Subset dynamic programming'
    if v.startswith('DP '):return v.replace('DP ','Dynamic programming ',1)
    if v.startswith('beam-r'):return 'Beam search'
    if v.startswith('hybrid-'):return 'Hybrid phase sweep'
    if v.startswith('retime'):return 'Transfer-time refinement'
    if v.startswith('dro_'):return 'Distant retrograde orbit search '+v.split('_')[-1]
    if v.startswith('halo_'):return 'Halo-orbit search '+v.split('_')[-1]
    if v.startswith('paired/'):return 'Paired route exchanges'
    if v.startswith('sweep/'):return 'Route sweep and timing refinement'
    return v.replace('finalpolish','Final polishing').replace('routecheck','Route check').replace('beamcheck','Beam-search check').replace('deepcheck','Deeper search check').replace('transfercheck','Final route replacement check').replace('fill2','Fill 2').replace('fill3','Fill 3').replace('fill4','Fill 4')
def problem_properties(x):
    lim=f'<div><dt>Maximum set size</dt><dd>{x["set_limit"]} solutions</dd></div>' if "set_limit" in x else ''
    note=f'<p class="meta">{E(x.get("encoding_note",""))}</p>' if x.get("encoding_note") else ''
    return f"""<article class="problem-spec" id="spec-{x['id']}"><h3>{E(x['label'])}</h3><dl class="props"><div><dt>Decision variables</dt><dd>{x['dimensions']:,}</dd></div><div><dt>Objectives</dt><dd>{x['objectives']}</dd></div><div><dt>Equality constraints</dt><dd>{x['equalities']:,}</dd></div><div><dt>Inequality constraints</dt><dd>{x['inequalities']:,}</dd></div>{lim}<div><dt>Problem type</dt><dd>{E(x['type'])}</dd></div></dl><p><strong>Encoding.</strong> {E(x['encoding'])}</p><p><strong>Objective{'s' if x['objectives']>1 else ''}.</strong> {E(x['objective_description'])}</p><p>{E(x['description'])}</p><p><strong>Constraint handling.</strong> {E(x['constraints'])}</p>{note}<p class="meta">{link(x['source'],'Official evaluator')} · {link(x['url'],'Official problem and leaderboard')}</p></article>"""
def chart_html(x):
    c=charts[x["id"]]; a=replays[x["id"]]
    title=x["label"].split(" — ")[-1]
    kind=c["kind"]
    if x["id"]=="quantum-communications-constellations":
        heading="Convergence and final Pareto front"
        note=f'Initial official validation finished at evaluation {c["first_best_evaluation"]:,}, {timefmt(c["first_best_seconds"])} from optimization start; the separate replay finished at 604.902 s. Screening has its own capped hypervolume curve.'
    else:
        heading="Convergence and final Pareto front" if x["objectives"]==2 else "Convergence"
        note=f'Best shown at evaluation {c["first_best_evaluation"]:,}, elapsed {timefmt(c["first_best_seconds"])} from the original search timer’s start. '
        note+=c.get("best_time_kind","The first occurrence in this plotted evaluation stream.")
    mt=""
    stagehtml=""
    if c.get("stage_scores"):
        stagehtml='<details><summary>Convergence by recorded search stage</summary><div class="tablewrap"><table><thead><tr><th>Logged stage</th><th>Stage evaluations</th><th>Last evaluation</th><th>Elapsed search time</th><th>Capped score</th></tr></thead><tbody>'
        for r in c["stage_scores"]:
            stagehtml+=f'<tr><td>{E(phase_name(r["phase"]))}</td><td class="num">{c["phase_counts"][r["phase"]]:,}</td><td class="num">{r["last_evaluation"]:,}</td><td>{timefmt(r["elapsed_s"])}</td><td class="num">{scorefmt(r["capped_score"])}</td></tr>'
        stagehtml+='</tbody></table></div><p class="meta">Stage-end scores are computed from the cumulative feasible archive. For Quantum they are screen scores, with official full-set validation shown separately.</p></details>'
    front=""
    if c.get("front_plot"):
        front=f'<figure class="front-figure"><img class="plot" src="../../charts/{E(c["front_plot"])}" alt="Final Pareto front for {E(x["label"])}" loading="lazy"><figcaption><strong>Final Pareto front.</strong> All {c["front_count"]} independently replayed nondominated solutions are shown. Both objectives are minimized; connecting segments are a visual guide only. The official hypervolume reference point is {E(tuple(c["front_reference"]))}.</figcaption></figure>' 
    if c["milestones"]:
        mt='<div class="tablewrap milestones"><table><thead><tr><th>Mark</th><th>Evaluation</th><th>Elapsed search time</th><th>Running score</th><th>Logged method / stage</th></tr></thead><tbody>'
        for i,r in enumerate(c["milestones"],1):
            mt+=f'<tr><td>{i}</td><td class="num">{r["evaluation"]:,}</td><td>{timefmt(r["elapsed_s"])}</td><td class="num">{scorefmt(r["score"])}</td><td class="mono">{E(phase_name(r["phase"]))}</td></tr>'
        mt+='</tbody></table></div>'
    caveat=a.get("compatibility","")
    return f"""<article class="problemchart" id="{x['id']}"><h3>{E(title)} · {heading}</h3><figure><img class="plot" src="../../charts/{E(c['plot'])}" alt="{E(heading)} for {E(x['label'])}" loading="lazy"><figcaption>{E(kind)}</figcaption></figure><p><strong>{E(note)}</strong></p>{mt}{stagehtml}{front}<p class="meta">{int(c["points"]):,} evaluation records represented. Chart markers correspond to recorded or reconstructed checkpoints. Elapsed search time is measured from the timer used by the original optimizer, typically the start of its search. It is not the total task duration or processor time and may include gaps between search stages. Timer origins can vary by problem.</p><div class="auditbox"><strong>Independent replay passed</strong><p>{E(auditlabel(x))}. All checked bounds and returned constraints pass. {E(caveat)} {E(a.get('aggregate',''))}</p>{link('../../replay/'+x['id']+'.json','Full replay record')} · {link(x['url'],'Official problem and leaderboard')}</div></article>"""
for folder in groups:
    p=[p for p in ps if p['folder']==folder]
    name=p[0]['challenge']; t=gettime(p[0]); dirname=docs/'challenges'/slug(folder);dirname.mkdir(parents=True,exist_ok=True)
    m=methods[folder[:2]]
    spec='<p class="meta">Numbers below count explicit residuals only (coordinate bounds and logical validity checks are separate).</p>'+''.join(problem_properties(x) for x in p)
    sr=m["source_review"]
    source_review='<details><summary>Implementation evidence</summary><p class="meta">Relevant source files inspected in the full experiment archive (relative to this challenge’s folder). '+E(sr["report"])+' provides the reported run chronology and milestone outcomes. Source review confirms the algorithmic mechanisms; it does not establish that every code branch was executed or independently reconstruct the original search.</p><ul>'+''.join('<li>'+E(v)+'</li>' for v in sr["implementation"])+'</ul></details>'
    methodhtml='<p>'+E(m["summary"])+'</p><ol class="methodsteps">'+''.join(f'<li><strong>{E(k)}</strong><p>{E(v)}</p></li>' for k,v in m["steps"])+'</ol><div class="callout"><strong>Interpretation</strong><p>'+E(m["note"])+'</p></div>'
    page=f"""<a class="back" href="../../index.html#results">← All challenges</a><div class="hero" style="padding-top:8px"><p class="eyebrow">ESA Space Optimization Competition · {p[0]["year"]}</p><h1>{E(name)}</h1><p class="lede">{E(m['summary'])}</p><div class="status verified"><strong>Independent replay passed.</strong> {sum(replays[x['id']]['vectors'] for x in p)} final decision vector(s) checked.</div></div><section><h2>Problem specification</h2>{spec}</section><section><h2>Scores</h2>{result_table(p,True)}<p class="meta">Local displayed values retain the report's precision. Comparison snapshot 18 December 2026; no submissions.</p></section><section><h2>Algorithm and refinements</h2>{methodhtml}{source_review}<p class="meta">The approach is reconstructed from the original report and cross-checked against the archived optimizer source. Reported run chronology and timing have not been independently reconstructed from execution traces.</p></section><section><h2>Search history</h2>{''.join(chart_html(x) for x in p)}</section><section><h2>Measured task timing</h2><dl><dt>Research/setup</dt><dd>{t["research"]:,.3f} s</dd><dt>Implementation</dt><dd>{t["implementation"]:,.3f} s</dd><dt>Optimization/search</dt><dd>{t["optimization"]:,.3f} s</dd><dt>Latest measured milestone</dt><dd>{E(t["milestone"])}</dd></dl><p>{E(t["other"])}</p><p class="meta">These measured task phases refer to the overall task, whereas the convergence times use the original search timer. Overlapping work is not summed.</p></section><section><h2>Files and evidence</h2><p>{link("README.md","Challenge README")} · {link("../../verification.html","Independent verification")} · {link(archive,"Full experiment archive and original code")}</p></section>"""
    (dirname/'index.html').write_text(shell(name,page,'../../'),encoding='utf-8')
    md=f'# {name}\n\nESA Space Optimization Competition {p[0]["year"]}. **Independent local replay passed.**\n\n{m["summary"]}\n\n'
    md+='## Problem specification\n\n'
    for x in p:
        md+=f'### {x["label"]}\n\n{x["description"]}\n\n- **Decision variables:** {x["dimensions"]:,} ({x["encoding"]})\n- **Problem type:** {x["type"]}\n- **Objectives:** {x["objectives"]}. {x["objective_description"]}\n- **Explicit constraints:** {x["equalities"]:,} equality, {x["inequalities"]:,} inequality. {x["constraints"]}\n'
        if x.get("set_limit"):md+=f'- **Maximum set size:** {x["set_limit"]}.\n'
        if x.get("encoding_note"):md+=f'- {x["encoding_note"]}\n'
        md+=f'- [Official problem and leaderboard]({x["url"]}) · [Official evaluator]({x["source"]}).\n\n'

    md+='## Outcomes (18 December 2026)\n\n| Problem | Local | Public best | Estimated rank |\n|---|---:|---:|---|\n'+''.join(f'| {x["label"]} | {x["local"]} | {x["public"]} | {x["rank"]} |\n' for x in p)
    md+='\n## Approach and refinements\n\n'+''.join(f'- **{k}.** {v}\n' for k,v in m["steps"])+'\n'+m["note"]+'\n\n'
    md+='### Implementation evidence\n\nThe relevant source files below were inspected in the full experiment archive, relative to this challenge’s folder. The original report ('+sr["report"]+') provides the reported chronology and milestone outcomes. This was a targeted source-code cross-check, not an independent rerun of the original optimization.\n\n'+''.join('- '+v+'\n' for v in sr["implementation"])+'\n'
    md+='## Convergence and verification\n\n'
    for x in p:
        c=charts[x["id"]];a=replays[x["id"]]
        md+=f'### {x["label"]}\n\n![Search history or final frontier](../../charts/{c["plot"]})\n\n{c["kind"]}\n\n'
        if c.get("front_plot"):md+=f'![Final Pareto front](../../charts/{c["front_plot"]})\n\nAll {c["front_count"]} independently replayed objective pairs on the final nondominated set, both objectives minimized. Connecting segments are a guide to the eye.\n\n'
        if c.get("first_best_evaluation"):md+=f'Best shown at evaluation {c["first_best_evaluation"]:,}, elapsed search time {timefmt(c["first_best_seconds"])}. {c.get("best_time_kind","First occurrence in the plotted stream.")}\n\n'
        if c["milestones"]:
            md+='| Mark | Evaluation | Elapsed search time | Score | Logged stage |\n|---|---:|---:|---:|---|\n'+''.join(f'| {i} | {r["evaluation"]:,} | {timefmt(r["elapsed_s"])} | {scorefmt(r["score"])} | {phase_name(r["phase"])} |\n' for i,r in enumerate(c["milestones"],1))+'\n'
        if c.get("stage_scores"):
            md+="| Stage | Evaluations in stage | Last evaluation | Elapsed search time | Capped score |\n|---|---:|---:|---:|---:|\n"+''.join(f'| {phase_name(r["phase"])} | {c["phase_counts"][r["phase"]]:,} | {r["last_evaluation"]:,} | {timefmt(r["elapsed_s"])} | {scorefmt(r["capped_score"])} |\n' for r in c["stage_scores"])+"\n"
        md+=f'**{auditlabel(x)}.** {a.get("compatibility","")} {a.get("aggregate","")} [Detailed replay](../../replay/{x["id"]}.json).\n\n'
    md+=f'## Timing\n\nResearch/setup {t["research"]:,.3f} s, implementation {t["implementation"]:,.3f} s and optimization/search {t["optimization"]:,.3f} s. Latest recorded milestone {t["milestone"]}. {t["other"]}.\n\n## Files\n\n[Full external archive]({archive}) (original optimizer, final vectors, method report and available histories). The complete source report is in the archive. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.\n'
    (dirname/'README.md').write_text(md,encoding='utf-8')
# Human-readable verification page (site-local links)
auditrows=''.join(f'<tr><td>{link(url(p),p["label"])}</td><td class="num">{replays[p["id"]]["vectors"]}</td><td class="num">{E(format(replays[p["id"]]["score"],".15g"))}</td><td class="num">{replays[p["id"]]["delta"]:.3g}</td><td><span class="tag better">Pass</span> {link("replay/"+p["id"]+".json","Record")}</td><td>{("Full score list checked" if p["id"] in boards else "Reported snapshot")}</td></tr>' for p in ps)
auditbody=f"""<a class="back" href="index.html#reproducibility">← Overview</a><div class="hero"><p class="eyebrow">Independent verification · 19 December 2026</p><h1>All 22 scores reproduced</h1><p class="lede">The saved final {vectors} vectors were evaluated locally using the official scoring functions. The final vectors, numeric results, Secure Hash Algorithm 256-bit (SHA-256) digests and constraint checks are independently recorded.</p></div><section><h2>Replay results</h2><div class="tablewrap"><table><thead><tr><th>Problem</th><th>Vectors</th><th>Replay score</th><th>Δ vs report</th><th>Replay</th><th>Leaderboard evidence</th></tr></thead><tbody>{auditrows}</tbody></table></div><p class="meta">A small nonzero delta arises from the report's decimal rounding or floating-point arithmetic. All comparisons use the same sign and scale as the official evaluator.</p></section><section><h2>What was independently checked</h2><ul><li>All 22 evaluator source hashes match separate official downloads.</li><li>39 unique archived inputs matched the public downloads byte for byte; the missing Wormhole database and scoring module were obtained from the independently downloaded public files.</li><li>Length, finiteness, bounds, integer fields (where specified), and returned equality and inequality residuals, plus selected permutation, matching and typed-layout checks.</li><li>100 TRAPPIST, 100 Quantum, and 56 Torso vector fitness calls, alongside 17 scalar instances. Hypervolume was cross-checked by nonoverlapping rectangle integration and PyGMO.</li><li>Full archived public score lists for 11 problem boards. For the other 11, the reported snapshots remain the source of the public score comparison.</li></ul></section><section><h2>Compatibility and limitations</h2><p>The European Space Agency (ESA) source files were not edited. Trajectory Matching used an older heyoka application programming interface (API) with an explicit zero initial state, subsequently overwritten as in ESA's code. Morphing Rovers required an angle cast to Python float for torchvision. Torso objective pairs were scored using ESA's Torch evaluator, aggregated independently and checked with PyGMO in a separate environment. All three reproduce the reported scores.</p><p>Only final vectors were replayed in this independent audit. The original complete logs are not claimed to have been independently replayed, nor is the no-competitor-solutions instruction independently provable. All recorded search histories are distributed in the complete external archive. The five final Pareto fronts show independently replayed objective pairs, rather than approximations from the search. The challenge descriptions are cross-checked against the original optimizer implementations; the reported chronology is not an independently reconstructed execution trace. The scheduling advantage is solely order-sensitive floating-point arithmetic. The canonical ordering exactly matches the public leader. The rover policy specializes to the known instances. No server-side acceptance or unseen scenarios were tested. Rankings are historic, hypothetical comparisons with public results, not competition records.</p><div class="links">{link('verification.md','Detailed audit and reproduction instructions','button secondary')}{link('independent-verification.csv','Replay results CSV','button secondary')}{link('input-hashes.json','Input digests','button secondary')}{link('leaderboard-audit.json','Archived score-list audit','button secondary')}{link(archive,'External archive','button')}</div></section>"""
(docs/'verification.html').write_text(shell("Independent verification",auditbody),encoding="utf-8")
with (docs/'reported-problems.csv').open('w',newline='',encoding='utf-8') as f:
    fields=['year','challenge','label','dimensions','objectives','equalities','inequalities','encoding','objective_description','local_numeric','public_numeric','difference','comparison','rank','constraints','source','source_sha256','url','report']
    w=csv.DictWriter(f,fields,extrasaction='ignore');w.writeheader();w.writerows(ps)
print('Built',len(groups),'challenge pages and',len(ps),'problem records.')
