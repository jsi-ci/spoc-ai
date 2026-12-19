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
url=lambda p:f'challenges/{slug(p["folder"])}/index.html'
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
<body><header><a class="brand" href="{base}index.html">SpOC / AI</a><nav aria-label="Main navigation"><a href="{base}index.html#benchmark">Benchmark</a><a href="{base}index.html#results">Results</a><a href="{base}index.html#timing">Timing</a><a href="{base}index.html#reproducibility">Reproducibility</a></nav></header><main>{body}</main><footer>Independent project exploring ESA’s Space Optimization Competition. No ESA affiliation or endorsement implied. Leaderboard comparison date 18 December 2026.</footer></body></html>'''
def result_table(items,detail=False,base=''):
    rows=[]
    for p in items:
        name=p['label'].split(' — ')[-1] if detail else p['label']
        rows.append(f'<tr class="result" data-year="{p["year"]}" data-comparison="{p["comparison"]}" data-search="{E(p["label"].lower())}"><td>{link(p["url"] if detail else base+url(p),name)}<small>{E(p["type"])}</small></td><td class="num">{p["dimensions"]:,}</td><td class="num">{E(p["local"])}</td><td class="num">{E(p["public"])}</td><td><span class="tag {p["comparison"]}">{labels[p["comparison"]]}</span><small>{E(p["rank"])}</small></td></tr>')
    return '<div class="tablewrap"><table><thead><tr><th>Problem</th><th>Variables</th><th>Local score (replayed)</th><th>Public best*</th><th>Comparison</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'
def timing(t):
    return f'{t["milestone"]}'
times={r['name']:r for r in d['times']}
time_alias={'Mine the Belt':'Mine the Belt','TRAPPIST Tour':'TRAPPIST Tour'}
def minutes(s):return f'{float(s)/60:.1f} min'
def gettime(p):
    return times['Keplerian Tomato TSP' if p['challenge']=='Keplerian Tomato Traveling Salesperson' else p['challenge']]
total_phase=max(t['research']+t['implementation']+t['optimization'] for t in d['times'])
hero=f'''<div class="hero"><p class="eyebrow">ESA Space Optimization Competition · Local AI experiment</p>
<h1>Can a language model solve space optimization challenges?</h1>
<p class="lede">A single general instruction per challenge asked ChatGPT Astra 6.3 Pro to design, implement and execute optimization algorithms on all twelve ESA SpOC challenges. The independently replayed local results are compared with the archived public leaderboard snapshot of 18 December 2026.</p>
<div class="status verified"><strong>Independent local replay: 22/22 problems.</strong> All final scores reproduced using ESA’s published scoring functions. Two API compatibility adjustments and a separate hypervolume cross-check are documented in the audit. No entries were submitted to ESA.</div>
<div class="numbers"><div class="number"><strong>12</strong><span>challenges across four editions</span></div><div class="number"><strong>22</strong><span>individual scored problems</span></div><div class="number"><strong class="good">18</strong><span>scores better than archived public best</span></div><div class="number"><strong>3</strong><span>ties; one below public best</span></div></div>
<div class="links">{link('#results','Explore results','button')}{link(archive,'Full experiment archive (Google Drive)','button secondary')}</div></div>'''
edition=''.join(f'<div class="edition"><span class="year">{x["year"]}</span><div><strong>{link(x["source"],x["name"])}</strong><br>{E(x["theme"])}</div></div>' for x in d['editions'])
benchmark=f'''<section id="benchmark"><h2>The benchmark</h2><div class="split"><div><p>SpOC is a series organized by ESA’s Advanced Concepts Team with the Genetic and Evolutionary Computation Conference (GECCO). Its challenges use fictional space missions to pose hard algorithmic design and optimization tasks. The studied editions cover trajectory design, routing, scheduling, graph decomposition, orbital and robotic assembly, network design, and controller optimization.</p><p><strong>20 to 200,001</strong> decision-vector entries across instances, including padding. Five scored instances use two objectives and a set-based hypervolume score; the other seventeen have a scalar objective. Variables span continuous, discrete and mixed encodings. Constraint handling ranges from permutation and assignment validity to simulated orbital feasibility and collision checks.</p><p><strong>Public evaluation model.</strong> ESA provides Python evaluation code and required problem data. These are white-box benchmarks in the sense of inspectable local objectives and constraints. Additional server-side checks or undisclosed validation conditions have not been independently ruled out. Problem specifications are linked below.</p></div><div class="editions">{edition}</div></div></section>'''
results='<section id="results"><h2>Results</h2><p class="meta">Individual problem comparisons only. Lower scores are better; the advertising criterion is spacecraft count after passing the MSE threshold. *Public best scores are from the supplied 18 December snapshot, and preserved official problem metadata. Full archived score lists were independently recounted for 11 problems. The others use the original reports or summary snapshots, not a fresh live query.</p><div class="filters"><label for="year-filter">Edition</label><select id="year-filter"><option value="">All editions</option>'+''.join(f'<option>{y}</option>' for y in (2022,2023,2024,2026))+'</select><label for="comparison-filter">Comparison</label><select id="comparison-filter"><option value="">All outcomes</option>'+''.join(f'<option value="{k}">{v}</option>' for k,v in labels.items())+'</select><label for="query">Find</label><input id="query" type="search" placeholder="Challenge or problem"><span id="visible-count" class="meta" aria-live="polite">22 problems</span></div>'+result_table(ps)
results+='<p class="meta">Estimated placements are reproduced as reported. The scheduling advantage is approximately 0.00000572; precision and server-side ranking matter. Matching I is a tie at the precision supplied. Tiny DRO ties seven existing entries; the exact ordering of tied solutions depends on ESA’s ranking convention. The small Keplerian TSP is the only reported individual score below the public best.</p><details><summary>Reported combined challenge standings (points)</summary><div class="tablewrap"><table><thead><tr><th>Challenge</th><th>Projected points</th><th>Comparison</th><th>Reported estimate</th></tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{E(v.replace("**",""))}</td>' for v in (r['label'],r['local'],r['public'],r['rank']))+'</tr>' for r in d['combined'])+'</tbody></table></div><p class="meta">Combined standings depend on rank weights and how other scores shift after insertion. These are the original projected combined standings, not official placements.</p></details></section>'
timings='<section id="timing"><h2>Measured time by challenge</h2><p>Recorded research, initial implementation and optimization intervals. Final verification, packaging and response delivery are not consistently measured.</p><div class="legend">'+''.join(f'<span><i class="dot" style="background:var(--{k})"></i>{lab}</span>' for k,lab in [('research','Research/setup'),('impl','Implementation'),('opt','Optimization/search')])+'</div><div class="timelines">'
for t in d['times']:
    phases=[t[k] for k in ('research','implementation','optimization')]
    timings+='<div class="timeline"><span>'+E(t['name'])+'</span><div class="track" role="img" aria-label="'+E(', '.join(f'{k} {v:.3f} seconds' for k,v in zip(('Research','Implementation','Optimization'),phases)))+'">'+''.join(f'<span title="{k}: {v:.3f} seconds" style="width:{v/total_phase*100:.5f}%;background:var(--{k})"></span>' for k,v in zip(('research','impl','opt'),phases))+'</div><span class="timelabel">'+minutes(sum(phases))+'</span></div>'
timings+='</div><p class="meta">Durations show the sum of the three named phases using a common linear scale. These are not uniformly total task-to-delivery times. Exact figures and latest measured milestone definitions are available in the table below.</p><details><summary>Timing evidence and milestone definitions</summary><div class="tablewrap"><table><thead><tr><th>Challenge</th><th>Research (s)</th><th>Implementation (s)</th><th>Search (s)</th><th>Latest measured milestone</th><th>Other measured work</th></tr></thead><tbody>'+''.join(f'<tr><td>{E(t["name"])}</td><td class="num">{t["research"]:,.3f}</td><td class="num">{t["implementation"]:,.3f}</td><td class="num">{t["optimization"]:,.3f}</td><td>{E(t["milestone"])}</td><td>{E(t["other"])}</td></tr>' for t in d['times'])+'</tbody></table></div></details></section>'
repro=f'''<section id="reproducibility"><h2>Reproducibility</h2><div class="split"><div><h3>Prompt and process</h3><p>The owner reports using the same prompt template for each single-problem challenge, with a second template for multi-problem challenges. Both requested Python algorithms, local evaluation, logs and measured timings. Experiments and methods were unrestricted by the prompt; competitor solutions were excluded and no website submission was requested.</p><div class="links">{link('prompts.md','Read both prompts','button secondary')}{link('reported-results.md','Original reported results','button secondary')}</div></div><div><h3>Verification status</h3><p>The final {vectors} saved decision vectors across 22 problems reproduced all local scores. The replay matched the official evaluator source hashes and checked bounds and returned constraints. The 22 convergence curves and a final Quantum Pareto chart are derived from the archive. No older-run results were substituted.</p><div class="links">{link('verification.html','Independent verification','button secondary')}{link(archive,'Full archive (external host)','button secondary')}</div></div></div><p>To reproduce the results, use the challenge-specific final vectors, the declared dependency versions and the official evaluator. To assess search efficiency, use complete histories and clearly separate official fitness calls from approximate internal search evaluations.</p></section>'''
script='''<script>(()=>{const y=document.getElementById("year-filter"),c=document.getElementById("comparison-filter"),q=document.getElementById("query"),n=document.getElementById("visible-count"),rs=[...document.querySelectorAll("tr.result")];function f(){let k=0;for(const r of rs){const ok=(!y.value||r.dataset.year===y.value)&&(!c.value||r.dataset.comparison===c.value)&&(!q.value||r.dataset.search.includes(q.value.trim().toLowerCase()));r.hidden=!ok;if(ok)k++;}n.textContent=k+" problem"+(k===1?"":"s");}y.addEventListener("change",f);c.addEventListener("change",f);q.addEventListener("input",f);})();</script>'''
(docs/'index.html').write_text(shell('Results',hero+benchmark+results+timings+repro+script),encoding='utf-8')
def scorefmt(v):
    return f"{v:,.12g}"
def timefmt(s):
    if s>=60:return f"{int(s//60)}m {s%60:.2f}s"
    return f"{s:.3f}s"
def auditlabel(x):
    a=replays[x["id"]]
    return f'{a["vectors"]} vector'+("s" if a["vectors"]!=1 else "")+' · official replay '+scorefmt(a["score"])
def chart_html(x):
    c=charts[x["id"]]; a=replays[x["id"]]
    title=x["label"].split(" — ")[-1]
    kind=c["kind"]
    if x["id"]=="quantum-communications-constellations":
        heading="Convergence and final frontier"
        note=f'Initial official validation finished at evaluation {c["first_best_evaluation"]:,}, {timefmt(c["first_best_seconds"])} from optimization start; the separate replay finished at 604.902 s. Screening has its own capped hypervolume curve.'
    else:
        heading="Convergence"
        note=f'Best shown at evaluation {c["first_best_evaluation"]:,}, elapsed {timefmt(c["first_best_seconds"])} since the log’s own start. '
        note+=c.get("best_time_kind","The first occurrence in this plotted evaluation stream.")
    mt=""
    stagehtml=""
    if c.get("stage_scores"):
        stagehtml='<details><summary>Convergence by recorded search stage</summary><div class="tablewrap"><table><thead><tr><th>Logged stage</th><th>Stage evaluations</th><th>Last evaluation</th><th>Log elapsed</th><th>Capped score</th></tr></thead><tbody>'
        for r in c["stage_scores"]:
            stagehtml+=f'<tr><td>{E(r["phase"])}</td><td class="num">{c["phase_counts"][r["phase"]]:,}</td><td class="num">{r["last_evaluation"]:,}</td><td>{timefmt(r["elapsed_s"])}</td><td class="num">{scorefmt(r["capped_score"])}</td></tr>'
        stagehtml+='</tbody></table></div><p class="meta">Stage-end scores are computed from the cumulative feasible archive. For Quantum they are screen scores, with official full-set validation shown separately.</p></details>'
    front=""
    if c.get("front_plot"):
        front=f'<figure><img class="plot" src="../../charts/{E(c["front_plot"])}" alt="Final verified 100-design Pareto frontier" loading="lazy"><figcaption>Final 100-design Pareto front (archived ESA objective pairs).</figcaption></figure>'
    if c["milestones"]:
        mt='<div class="tablewrap milestones"><table><thead><tr><th>Mark</th><th>Evaluation</th><th>Elapsed (log clock)</th><th>Running score</th><th>Logged method / stage</th></tr></thead><tbody>'
        for i,r in enumerate(c["milestones"],1):
            mt+=f'<tr><td>{i}</td><td class="num">{r["evaluation"]:,}</td><td>{timefmt(r["elapsed_s"])}</td><td class="num">{scorefmt(r["score"])}</td><td class="mono">{E(r["phase"])}</td></tr>'
        mt+='</tbody></table></div>'
    caveat=a.get("compatibility","")
    return f"""<article class="problemchart" id="{x['id']}"><h3>{E(title)} · {heading}</h3><figure><img class="plot" src="../../charts/{E(c['plot'])}" alt="{E(heading)} for {E(x['label'])}" loading="lazy"><figcaption>{E(kind)}</figcaption></figure><p><strong>{E(note)}</strong></p>{mt}{stagehtml}{front}<p class="meta">Archive data: <code>{E(c['source'])}</code>. {E(c.get('points',''))} evaluations or final points represented. Chart markers correspond to recorded or reconstructed checkpoints, not inferred dates of algorithm changes. Log clocks may differ across problems and include gaps between searches.</p><div class="auditbox"><strong>Independent replay passed</strong><p>{E(auditlabel(x))}. All checked bounds and returned constraints pass. {E(caveat)} {E(a.get('aggregate',''))}</p>{link('../../replay/'+x['id']+'.json','Full replay record')} · {link(x['url'],'Official problem and leaderboard')}</div></article>"""
for folder in groups:
    p=[p for p in ps if p['folder']==folder]
    name=p[0]['challenge']; t=gettime(p[0]); dirname=docs/'challenges'/slug(folder);dirname.mkdir(parents=True,exist_ok=True)
    m=methods[folder[:2]]
    spec=''.join(f'<h3>{E(x["label"])}</h3><p>{E(x["description"])}</p><p class="meta">{E(x["constraints"])} · {x["dimensions"]:,} entries · {x["objectives"]} objective'+('s' if x['objectives']>1 else '')+f' · {link(x["source"],"Official evaluator")}</p>' for x in p)
    methodhtml='<p>'+E(m["summary"])+'</p><ol class="methodsteps">'+''.join(f'<li><strong>{E(k)}</strong><p>{E(v)}</p></li>' for k,v in m["steps"])+'</ol><div class="callout"><strong>Interpretation</strong><p>'+E(m["note"])+'</p></div>'
    page=f"""<a class="back" href="../../index.html#results">← All challenges</a><div class="hero" style="padding-top:8px"><p class="eyebrow">SpOC {p[0]["year"]}</p><h1>{E(name)}</h1><p class="lede">{E(m['summary'])}</p><div class="status verified"><strong>Independent replay passed.</strong> {sum(replays[x['id']]['vectors'] for x in p)} final decision vector(s) checked.</div></div><section><h2>Problem specification</h2>{spec}</section><section><h2>Scores</h2>{result_table(p,True)}<p class="meta">Local displayed values retain the report's precision. Comparison snapshot 18 December 2026; no submissions.</p></section><section><h2>Algorithm and refinements</h2>{methodhtml}<p class="meta">Source: archive report <span class="mono">{E(p[0]["report"])}</span>.</p></section><section><h2>Search history</h2>{''.join(chart_html(x) for x in p)}</section><section><h2>Measured task timing</h2><dl><dt>Research/setup</dt><dd>{t["research"]:,.3f} s</dd><dt>Implementation</dt><dd>{t["implementation"]:,.3f} s</dd><dt>Optimization/search</dt><dd>{t["optimization"]:,.3f} s</dd><dt>Latest measured milestone</dt><dd>{E(t["milestone"])}</dd></dl><p>{E(t["other"])}</p><p class="meta">These task-phase timings are not necessarily measured from the log clock used above. Parallel work is not summed.</p></section><section><h2>Files and evidence</h2><p>{link("README.md","Challenge README")} · {link("../../verification.html","Independent verification")} · {link(archive,"Full experiment archive and original code")}</p></section>"""
    (dirname/'index.html').write_text(shell(name,page,'../../'),encoding='utf-8')
    md=f'# {name}\n\nSpOC {p[0]["year"]}. **Independent local replay passed.**\n\n{m["summary"]}\n\n'
    md+='## Problem specification\n\n'
    for x in p:md+=f'### {x["label"]}\n\n{x["description"]} {x["constraints"]}\n\n- Decision-vector length {x["dimensions"]:,}, including padding where applicable.\n- {x["objectives"]} objective(s).\n- [Official problem and leaderboard]({x["url"]}) · [Official evaluator]({x["source"]}).\n\n'
    md+='## Outcomes (18 December 2026)\n\n| Problem | Local | Public best | Estimated rank |\n|---|---:|---:|---|\n'+''.join(f'| {x["label"]} | {x["local"]} | {x["public"]} | {x["rank"]} |\n' for x in p)
    md+='\n## Approach and refinements\n\n'+''.join(f'- **{k}.** {v}\n' for k,v in m["steps"])+'\n'+m["note"]+'\n\n'
    md+='## Convergence and verification\n\n'
    for x in p:
        c=charts[x["id"]];a=replays[x["id"]]
        md+=f'### {x["label"]}\n\n![Search history or final frontier](../../charts/{c["plot"]})\n\n{c["kind"]}\n\n'
        if x["id"]=="quantum-communications-constellations":md+="Initial official validation ended at 538.831 s; final replay at 604.902 s from optimization start. [Original per-stage times and counts](../../quantum-stage-audit.json). The screen and official scores are separate.\n\n![Final verified Pareto front](../../charts/quantum-communications-constellations-front.png)\n\n"
        if c.get("first_best_evaluation"):md+=f'Best shown at evaluation {c["first_best_evaluation"]:,}, log elapsed {timefmt(c["first_best_seconds"])}. {c.get("best_time_kind","First occurrence in the plotted stream.")}\n\n'
        if c["milestones"]:
            md+='| Mark | Evaluation | Log elapsed | Score | Logged stage |\n|---|---:|---:|---:|---|\n'+''.join(f'| {i} | {r["evaluation"]:,} | {timefmt(r["elapsed_s"])} | {scorefmt(r["score"])} | {r["phase"]} |\n' for i,r in enumerate(c["milestones"],1))+'\n'
        if c.get("stage_scores"):
            md+="| Stage | Evaluations in stage | Last evaluation | Log elapsed | Capped score |\n|---|---:|---:|---:|---:|\n"+''.join(f'| {r["phase"]} | {c["phase_counts"][r["phase"]]:,} | {r["last_evaluation"]:,} | {timefmt(r["elapsed_s"])} | {scorefmt(r["capped_score"])} |\n' for r in c["stage_scores"])+"\n"
        md+=f'Source log: `{c["source"]}`. **{auditlabel(x)}.** {a.get("compatibility","")} {a.get("aggregate","")} [Detailed replay](../../replay/{x["id"]}.json).\n\n'
    md+=f'## Timing\n\nResearch/setup {t["research"]:,.3f} s, implementation {t["implementation"]:,.3f} s and optimization/search {t["optimization"]:,.3f} s. Latest recorded milestone {t["milestone"]}. {t["other"]}.\n\n## Files\n\n[Full external archive]({archive}) (original optimizer, final vectors, method report and available histories). Original report: `{p[0]["report"]}`. [Independent audit](../../verification.md). Public ranks are estimates, and no vectors were submitted.\n'
    (dirname/'README.md').write_text(md,encoding='utf-8')
# Human-readable verification page (site-local links)
auditrows=''.join(f'<tr><td>{link(url(p),p["label"])}</td><td class="num">{replays[p["id"]]["vectors"]}</td><td class="num">{E(format(replays[p["id"]]["score"],".15g"))}</td><td class="num">{replays[p["id"]]["delta"]:.3g}</td><td><span class="tag better">Pass</span> {link("replay/"+p["id"]+".json","Record")}</td><td>{("Full score list checked" if p["id"] in boards else "Reported snapshot")}</td></tr>' for p in ps)
auditbody=f"""<a class="back" href="index.html#reproducibility">← Overview</a><div class="hero"><p class="eyebrow">Independent verification · 19 December 2026</p><h1>All 22 scores reproduced</h1><p class="lede">The saved final {vectors} vectors were evaluated locally using the official scoring functions. The final vectors, numeric results, SHA-256 digests and constraint checks are independently recorded.</p></div><section><h2>Replay results</h2><div class="tablewrap"><table><thead><tr><th>Problem</th><th>Vectors</th><th>Replay score</th><th>Δ vs report</th><th>Replay</th><th>Leaderboard evidence</th></tr></thead><tbody>{auditrows}</tbody></table></div><p class="meta">A small nonzero delta arises from the report's decimal rounding or floating-point arithmetic. All comparisons use the same sign and scale as the official evaluator.</p></section><section><h2>What was independently checked</h2><ul><li>All 22 evaluator source hashes match separate official downloads.</li><li>39 unique archived inputs matched the public downloads byte for byte; the missing Wormhole database and scoring module were obtained from the independently downloaded public files.</li><li>Length, finiteness, bounds, integer fields (where specified), and returned equality and inequality residuals, plus selected permutation, matching and typed-layout checks.</li><li>100 TRAPPIST, 100 Quantum, and 56 Torso vector fitness calls, alongside 17 scalar instances. Hypervolume was cross-checked by nonoverlapping rectangle integration and PyGMO.</li><li>Full archived public score lists for 11 problem boards. For the other 11, the reported snapshots remain the source of the public score comparison.</li></ul></section><section><h2>Compatibility and limitations</h2><p>The ESA source files were not edited. Trajectory Matching used an older heyoka API with an explicit zero initial state, subsequently overwritten as in ESA's code. Morphing Rovers required an angle cast to Python float for torchvision. Torso objective pairs were scored using ESA's Torch evaluator, aggregated independently and checked with PyGMO in a separate environment. All three reproduce the reported scores.</p><p>Only final vectors were replayed in this independent audit. The original complete logs are not claimed to have been independently replayed, nor is the no-competitor-solutions instruction independently provable. The initially missing TRAPPIST and Quantum journals were provided separately and used to reconstruct both convergence curves. Keep those two CSVs in the external archive or link them separately; they are not shipped with the site. The scheduling advantage is solely order-sensitive floating-point arithmetic. The canonical ordering exactly matches the public leader. The rover policy specializes to the known instances. No server-side acceptance or unseen scenarios were tested. Rankings are historic, hypothetical comparisons with public results, not competition records.</p><div class="links">{link('verification.md','Detailed audit and reproduction instructions','button secondary')}{link('independent-verification.csv','Replay results CSV','button secondary')}{link('input-hashes.json','Input digests','button secondary')}{link('leaderboard-audit.json','Archived score-list audit','button secondary')}{link(archive,'External archive','button')}</div></section>"""
(docs/'verification.html').write_text(shell("Independent verification",auditbody),encoding="utf-8")
with (docs/'reported-problems.csv').open('w',newline='',encoding='utf-8') as f:
    fields=['year','challenge','label','dimensions','objectives','local_numeric','public_numeric','difference','comparison','rank','constraints','source','source_sha256','url','report']
    w=csv.DictWriter(f,fields,extrasaction='ignore');w.writeheader();w.writerows(ps)
print('Built',len(groups),'challenge pages and',len(ps),'problem records.')
