#!/usr/bin/env python3
"""Build the static spoc-ai site from the challenge registry and audited artifacts."""
from pathlib import Path
import argparse, csv, html, json, shutil, zipfile
from common import ROOT, challenge_manifest, problem_path

DOCS=ROOT/'docs'
STUDY_TITLE='AI finds better solutions to hard optimization problems'
from website_materials import prune_generated_assets, materials
from website_results import problem_results, hub_results, problem_href, problem_key, problem_label, MODELS, NAMES
from website_search_details import details as search_details
from reproduction_results import brief

def esc(value):return html.escape(str(value),quote=True)
def write(path,content):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(content,encoding='utf-8')
def code(commands):return '<div class="code-block"><button type="button" class="copy-code" hidden>Copy</button><pre><code>'+esc(commands.strip())+'</code></pre></div>'
SHARE_DESCRIPTIONS={
    'study':'Two frontier language models develop and execute optimization algorithms across 12 ESA challenges, improving or matching the public best on 21 of 22 problems.',
    'challenges':'Explore the optimization problems, AI-developed algorithms, validated results and search histories for all 12 ESA SpOC challenges.',
    'validate':'Independent validation of the AI-reported solutions, with instructions for checking their fitness and feasibility.',
    'reproduce':'Run the AI-developed optimization algorithms and compare their newly obtained results with the AI-reported fitness.',
    'data':'Access the study’s code, Zenodo archives, experimental prompts and research artifacts.'
}
def sharing_metadata(title,root,active,canonical_path=None,description=None):
    base=LINKS['website_url'].rstrip('/')+'/'
    if canonical_path is None:
        canonical_path={'study':'','challenges':'challenges/','validate':'validate/',
                        'reproduce':'reproduce/','data':'data/'}[active]
    canonical=base+canonical_path
    preview=base+'assets/social-preview.png'
    description=description or SHARE_DESCRIPTIONS[active]
    alt='Study title, two schematic convergence curves crossing a benchmark, and the number of challenges, optimization problems and validated results.'
    og={'title':title,'type':'website','description':description,'url':canonical,
        'site_name':'spoc-ai','image':preview,'image:type':'image/png',
        'image:width':'1200','image:height':'630','image:alt':alt}
    twitter={'card':'summary_large_image','title':title,'description':description,
             'image':preview,'image:alt':alt}
    return (f'<meta name="description" content="{esc(description)}">'
            f'<link rel="canonical" href="{esc(canonical)}">'
            +''.join(f'<meta property="og:{k}" content="{esc(v)}">' for k,v in og.items())
            +''.join(f'<meta name="twitter:{k}" content="{esc(v)}">' for k,v in twitter.items())
            +f'<link rel="icon" href="{root}favicon.ico" sizes="16x16 32x32 48x48 64x64">'
            +f'<link rel="icon" type="image/png" sizes="32x32" href="{root}assets/favicon-32.png">'
            +f'<link rel="apple-touch-icon" sizes="180x180" href="{root}assets/apple-touch-icon.png">')

def page(title,root,hero,body,section_links='',active='study',*,canonical_path=None,share_title=None,description=None):
    links=[('study','Study','index.html'),('challenges','Challenges','challenges/index.html'),('validate','Validate','validate/index.html'),('reproduce','Reproduce','reproduce/index.html'),('data','Data &amp; code','data/index.html')]
    browser_title=STUDY_TITLE if active=='study' else title+' · spoc-ai'
    social=sharing_metadata(share_title or browser_title,root,active,canonical_path,description)
    nav=''.join(f'<a {"aria-current=page" if key==active else ""} href="{root+path}">{label}</a>' for key,label,path in links)
    return f'''<!doctype html>
<html lang="en" prefix="og: https://ogp.me/ns#"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(browser_title)}</title>{social}<link rel="stylesheet" href="{root}assets/research.css"><script defer src="{root}assets/research.js"></script></head>
<body id="top"><a class="skip" href="#main">Skip to content</a><header><nav><a class="brand" href="{root}index.html">spoc-ai <span>· Optimization with LLMs</span></a><div class="links">{nav}</div></nav><div class="hero">{hero}</div></header>
<main id="main" class="container">{section_links}{body}</main>
<footer><div><span>spoc-ai · ESA SpOC optimization study</span><p class="authors"><strong>Tea Tušar and Jordan N. Cork</strong><br>Department of Intelligent Systems, Jožef Stefan Institute, Ljubljana, Slovenia</p></div><a href="#top">Back to top ↑</a></footer></body></html>'''
def hero(title,intro,crumb=''):
    return (f'<p class="breadcrumb">{crumb}</p>' if crumb else '')+f'<h1>{esc(title)}</h1><p>{intro}</p>'
def sect(title,content,id=''):
    anchor=f' id="{id}"' if id else ''
    return f'<section class="section"{anchor}><h2>{title}</h2>{content}</section>'
def model_name(m):return {'chatgpt':'ChatGPT 6.3 Astra Pro','claude':'Claude Opus 5.5 Extra'}[m]
def timefmt(s):
    s=round(s);h,s=divmod(s,3600);m,s=divmod(s,60)
    return f'{h} h {m:02d} min {s:02d} s' if h else f'{m} min {s:02d} s'


def section_nav(links):
    return '<nav class="section-nav" aria-label="Page contents">'+''.join(f'<a href="#{esc(i)}">{esc(t)}</a>' for i,t in links)+'</nav>'

def catalog(manifests,root):
    cards=[]
    for c in manifests:
        cid=c["challenge_id"];n=len(c["problems"]);href=f"{root}challenges/{cid}/index.html"
        desc="1 optimization problem" if n==1 else f"{n} optimization problems"
        subs=''.join(f'<a href="{problem_href(c,p,root)}">{esc(p["title"])}</a>' for p in c["problems"]) if n>1 else ''
        cards.append(f'<article class="card catalog-card"><p class="muted">{desc}</p><h3><a href="{href}">{esc(c["title"])}</a></h3><a class="report-link" href="{href}">Challenge report →</a>'+('<div class="problem-links" aria-label="Problems">'+subs+'</div>' if subs else '')+'</article>')
    return '<div class="grid catalog-grid">'+''.join(cards)+'</div>'

def optimization_prompt():
    """Present the core task and three expandable full prompt templates."""
    prompts=(ROOT/'prompts/PROMPTS.md').read_text(encoding='utf-8')
    opening="See ESA's Space Optimization Competition challenge <NAME>: <URL>"
    single=prompts.split('## OPT-SINGLE',1)[1].split('## OPT-MULTI',1)[0]
    multi=prompts.split('## OPT-MULTI',1)[1].split('## EXPLAIN',1)[0]
    explain=prompts.split('## EXPLAIN',1)[1]
    def common(section):
        return section.split('**Then use the following common instructions:**\n\n```text\n',1)[1].split('\n```',1)[0]
    single_text=common(single)
    multi_text=common(multi)
    explanation=explain.split('```text\n',1)[1].split('\n```',1)[0]
    core=single_text.split('\n\nDeliverables:',1)[0]
    paragraphs=''.join(f'<p>{esc(p)}</p>' for p in (opening,*core.split('\n\n')))
    variants=[('Optimization prompt — single-problem challenges',opening+'\n\n'+single_text),
              ('Optimization prompt — multi-problem challenges',opening+'\n\n'+multi_text),
              ('Retrospective explanation prompt',explanation)]
    details=''.join(f'<details class="prompt-details"><summary>{esc(label)}</summary><pre class="full-prompt">{esc(content)}</pre></details>' for label,content in variants)
    return ('<div class="experiment-prompt" id="experimental-prompts"><h3>Core optimization prompt</h3>'
            '<blockquote class="core-prompt">'+paragraphs+'</blockquote>'
            '<p>For multi-problem challenges, the objective was to achieve first place on all current leaderboards. '
            'The full optimization prompts below include the deliverables requested from the models. The placeholders '
            '<code>&lt;NAME&gt;</code> and <code>&lt;URL&gt;</code> were replaced with the corresponding challenge name and URL.</p>'
            +details+'</div>')

def home(manifests):
    intro='Given only a simple prompt, two frontier language models would have won all 12 challenges in ESA’s Space Optimization Competition (SpOC).'
    from study_summary import summary_sections
    body=sect('What we are investigating','''<p class="lede">Hard optimization problems often require a combination of mathematical insight, algorithm design, experimentation and substantial computing time. A language model that can perform these tasks with little guidance could change how researchers approach unfamiliar problems.</p><p>Our aim is to see what the models are capable of when they are given a clear objective and left to work out how to achieve it. The comparison between models offers useful context, but the main question is whether they can produce strong solutions independently.</p>
<div class="grid"><article class="card gpt"><h3>ChatGPT</h3><p>ChatGPT 6.3 Astra Pro</p></article><article class="card claude"><h3>Claude</h3><p>Claude Opus 5.5 Extra</p></article></div><p class="muted" style="margin-top:12px">Model names are the labels used when the experiments were conducted.</p>''','question')
    body+=summary_sections(manifests)
    body+=sect('Experimental design','''<div class="process"><article><h3>Independent sessions</h3><p>Each model was prompted separately for every challenge in a new chat, with memory disabled. Challenges with several problems were handled together in that challenge's session.</p></article><article><h3>A simple task</h3><p>The models examined the ESA challenge materials, designed and executed optimization algorithms, and were asked to improve upon the public leaderboard. They could choose their own algorithms, libraries and computational strategies.</p></article><article><h3>Deliverables</h3><p>Each model was asked for runnable Python code, a description of its approach, final solutions and scores, evaluation logs, and measured elapsed time.</p></article><article><h3>Independent assessment</h3><p>We validate the AI-reported solutions using the ESA evaluators and analyze the algorithms and recorded search histories. We also attempt to reproduce the solutions by running the AI-developed algorithms.</p></article></div>'''+optimization_prompt()+'''
<p>The public leaderboards were checked on December 18. At least one model would have placed first or shared first in every challenge, based on the December 18 standings and the estimated combined rankings for multi-problem challenges. Submissions were unavailable because of a <a href="https://github.com/esa/SpOC4/issues/14">competition website issue</a>.</p>''','design')
    with (ROOT/'results/fitness-claims.csv').open(newline='',encoding='utf-8') as f:
        claims=list(csv.DictReader(f))
    exact=sum(r['agreement']=='exact' for r in claims)
    rounded=sum(r['agreement']=='within_reported_precision' for r in claims)
    other=len(claims)-exact-rounded
    pending=sum(r['agreement']=='unavailable' for r in claims)
    extra=(f' For {pending} additional reported results, official-evaluator confirmation is pending.' if pending else '')
    if other>pending:extra+=f' A further {other-pending} comparisons have other outcomes described in the problem reports.'
    repeat_path=ROOT/'results/repeat-validation-evidence.json'
    if repeat_path.is_file():
        repeat=json.loads(repeat_path.read_text(encoding='utf-8'))
        if repeat['counts'].get('matched')==repeat['total_cases']==len(claims):
            extra+=' All results were confirmed by repeat validation on a second computer, using native macOS and Linux x86-64 in Docker.'
    body+=sect('Validation of reported fitness',f'<p>Of the {len(claims)} model–problem results, {exact} AI-reported fitness values agree exactly with independent evaluation and {rounded} agree at their recorded rounding precision.{extra} See <a href="validate/index.html">Validate</a> for the comparison and how to repeat the checks.</p>','fitness-validation')
    body+=sect('Reproduction of solutions',brief(),'reproduction')
    body+=sect('What the algorithms reveal','''<p class="lede">The models did more than select an optimizer from a library. They examined the evaluation code and the problem instances, changed representations, accelerated expensive computations and combined several search techniques.</p><div class="grid"><article class="card"><h3>Use mathematical structure</h3><p>In <a href="challenges/12-luna-tomato-logistics/index.html">Luna Tomato Logistics</a>, reinforced message passing finds compatible triples, while exact parent-union recombination improves a population of candidate matches. In <a href="challenges/09-torso-decompositions/index.html">Torso Decompositions</a>, the models exploit graph separators, eliminate weighted twin vertices or update local elimination-tree structure rather than blindly exploring permutations.</p></article><article class="card"><h3>Recover and accelerate the evaluation</h3><p>Both models built fast C++ simulators for <a href="challenges/05-morphing-rovers/index.html">Morphing Rovers</a>, then pursued different controller-search methods: task-specialized planning and direct controller optimization versus an expert planner followed by imitation. Several other challenges similarly use accelerated evaluations or equivalent structural calculations, with final scoring by the ESA evaluator. These are white-box opportunities, not a controlled black-box benchmark.</p></article><article class="card"><h3>Hybrid evolutionary search</h3><p>Population-based search, mutation, recombination and local refinement appear in multiple solutions, from the <a href="challenges/02-trappist-tour/index.html">Trappist Tour</a> trajectory search to the <a href="challenges/04-quantum-communications-constellations/index.html">Quantum Communications Constellations</a> orbital design. Claude's Logistics trajectory solver uses MAP-Elites, a quality-diversity approach: maintaining promising but different transfer families and perturbing them. These examples combine evolutionary ideas with domain-specific construction and mathematical optimization.</p></article><article class="card"><h3>Bi-objective optimization</h3><p>For Trappist Tour, Quantum Communications Constellations and Torso Decompositions, both models generate an archive of trade-off solutions using problem-specific search, including scalarizations and budget or width targets. They then use dynamic programming to select up to the permitted number of nondominated points so that their hypervolume is maximal within the archive. The competition fitness is the negative hypervolume (with the competition's scaling where applicable). See the individual problem reports for how each model generates the archive.</p></article></div>''','algorithm-insights')
    from website_packages import package_usage_section
    body+=package_usage_section(manifests)
    body+=sect('Challenge reports',catalog(manifests,''),'challenge-reports')
    links=[('question','Study aim'),('results','Results'),('timing','Timing'),('design','Experimental design'),('fitness-validation','Validation'),('reproduction','Reproduction'),('algorithm-insights','Algorithm insights'),('package-usage','Libraries'),('challenge-reports','Challenge reports')]
    nav='<nav class="section-nav" aria-label="Study page contents">'+''.join(f'<a href="#{key}">{label}</a>' for key,label in links if f'id="{key}"' in body)+'</nav>'
    return page('Study','',hero(STUDY_TITLE,intro),body,nav,active='study')


# One content registry contains only problem-specific scientific prose and the
# canonical sources of its figures. Layout, scores, model names, navigation and
# commands are shared templates, not individual challenge implementations.
CONTENT= json.loads((ROOT/'tools/website_content.json').read_text(encoding='utf-8'))
LINKS = json.loads((ROOT/'tools/website_links.json').read_text(encoding='utf-8'))

def install_assets(cid,pid,entry):
    dest=DOCS/'assets'/cid/pid
    dest.mkdir(parents=True,exist_ok=True)
    for name,source in entry['assets'].items():
        shutil.copy2(ROOT/source,dest/name)

def fragment(text,cid,pid,root,*,hub=False):
    return text.replace('@asset/',f'{root}assets/{cid}/{pid}/').replace('@root/',root).replace('@hub/','../../index.html' if not hub else 'index.html')

def problem_content(c,pid,entry,root,hub=False):
    q=entry['problem'];cid=c['challenge_id'];render=lambda s:fragment(s,cid,pid,root,hub=hub)
    facts=q['facts'][:]
    if not hub:
        p=next(x for x in c['problems'] if x['problem_id']==pid)
        spec=p.get('specification',{})
        dim=spec.get('decision_variables')
        if dim is not None and not any('decision variable' in x['label'].lower() for x in facts):
            facts.append({'label':'Decision variables','value':f'{dim:,}'})
        if not any('objective' in x['label'].lower() for x in facts):
            facts.append({'label':'Objectives','value':'2' if p['objective_type']=='multi_objective' else '1'})
    fact_html='<dl class="facts">'+''.join(f'<div><dt>{esc(x["label"])}</dt><dd>{esc(x["value"])}</dd></div>' for x in facts)+'</dl>' if facts else ''
    body=render(q['body'])
    # Some supplied scientific prose uses a lede followed by formulation details.
    # Place the consistent compact facts between them, rather than at the end.
    i=body.find('</p>')+4
    body=body[:i]+fact_html+body[i:] if facts and i>=4 else fact_html+body
    link=q.get('url') or c['official_url']
    body+='<p class="problem-source"><a href="'+esc(link)+'">ESA challenge'+(' and problem' if not hub and len(c['problems'])>1 else '')+' description ↗</a>'
    if not hub and len(c['problems'])>1:body+=' · <a href="../../index.html#problem">Shared formulation</a>'
    return body+'</p>'

def method_content(entry,cid,pid,root):
    approach=entry['approach']
    body=fragment(approach['intro'],cid,pid,root)
    cards=[]
    for model,style in [('chatgpt','gpt'),('claude','claude')]:
        m=approach['models'][model]
        cards.append(f'<article class="card method-card {style}"><h3>{NAMES[model]}</h3><h4 class="method-title">{esc(m["title"])}</h4>{fragment(m["body"],cid,pid,root)}</article>')
    return body+'<div class="grid method-grid">'+''.join(cards)+'</div>'

def problem_page(c,p,root):
    cid,pid=c['challenge_id'],p['problem_id']
    single=len(c['problems'])==1
    entry=CONTENT[cid]['problems'][pid]
    install_assets(cid,pid,entry)
    render=lambda text:fragment(text,cid,pid,root)
    title=c['title'] if single else p['title']
    crumb=f'<a href="{root}challenges/index.html">Challenges</a> / '+(esc(c['title']) if single else f'<a href="../../index.html">{esc(c["title"])}</a> / {esc(p["title"])}')
    kind='Bi-objective optimization' if p['objective_type']=='multi_objective' else 'Single-objective optimization'
    intro=kind if single else c['title']+' · '+kind
    # A predictable problem-page reading order, with only scientifically useful illustrations.
    body=sect('Problem',problem_content(c,pid,entry,root),'problem')
    results=problem_results(c,p)+'<p class="result-note">'+esc(entry['result_note'])+'</p>'
    if not single:results+='<p class="muted">Total task time is reported on the <a href="../../index.html#results">challenge overview</a>, because the problem searches share a session.</p>'
    results+=f'<p class="small-links"><a href="{root}validate/index.html?problem={problem_key(c,p)}#individual">Validate this solution</a><a href="{root}reproduce/index.html#{problem_key(c,p)}">Reproduction status</a></p>'
    body+=sect('Results',results,'results')
    body+=sect('AI-developed algorithms',method_content(entry,cid,pid,root),'methods')
    more=search_details(c,p,root)
    visuals=''.join(render(x) for x in entry['solution_figures'])
    if entry['solution_figures'] and all(x.startswith('<figure') for x in entry['solution_figures']):
        visuals='<div class="plot-grid">'+visuals+'</div>'
    if entry.get('solution_intro'):visuals='<p>'+esc(entry['solution_intro'])+'</p>'+visuals
    mo=p['objective_type']=='multi_objective'
    if mo:visuals+=more
    links=[('problem','Problem'),('results','Results'),('methods','Algorithms')]
    if visuals:
        body+=sect('Solution characteristics',visuals,'characteristics');links.append(('characteristics','Solution characteristics'))
    history='<p>'+esc(entry['history_note'])+'</p><div class="plot-grid">'+''.join(render(x) for x in entry['history_figures'])+'</div>'
    if entry.get('history_extras'):
        history+='<details class="search-details"><summary>Additional search-history visualizations</summary><div class="plot-grid">'+''.join(render(x) for x in entry['history_extras'])+'</div></details>'
    if not mo:history+=more
    body+=sect('Search progress',history,'convergence');links.append(('convergence','Search progress'))
    body+=materials(c,p,root);links.append(('materials','Solutions'))
    url_path=f'challenges/{cid}/'+('' if single else f'problems/{pid}/')
    full_title=title if single else f'{c["title"]} — {title}'
    description=f'{full_title}: AI-developed optimization algorithms, validated fitness comparisons and search histories from the ESA SpOC study.'
    return page(title,root,hero(title,intro,crumb),body,section_nav(links),active='challenges',
                canonical_path=url_path,share_title=full_title+' · spoc-ai',description=description)

# Describe fitness comparisons without assigning hypothetical individual ranks.
HUB_NOTES={
 '07':'ChatGPT improves the public best on all three problems. Claude improves Enterprise but not ISS or JWST.',
 '08':'Both models reach the Tiny DRO optimum and improve the public best on both large formations.',
 '09':'Both models improve the public best on all three graphs.',
 '10':'Both models improve the public best on Medium and Large, but not on Small.',
 '12':'Both models match the public best for Matching I and improve Matching II. ChatGPT improves Trajectory Matching; Claude’s fitness is worse than the public best.'
}
def hub_page(c,root):
    cid=c['challenge_id'];entry=CONTENT[cid]['overview']
    install_assets(cid,'overview',entry)
    body=sect('Problem',problem_content(c,'overview',entry,root,hub=True),'problem')
    body+=sect('Results',hub_results(c)+'<p>'+esc(HUB_NOTES[cid[:2]])+'</p>','results')
    links=[('problem','Problem'),('results','Results')]
    if entry.get('insight'):
        body+=sect('Shared algorithm insights',fragment(entry['insight'],cid,'overview',root,hub=True),'methods');links.append(('methods','Algorithms'))
    cards=[]
    for p in c['problems']:
        cards.append(f'<article class="card catalog-card"><h3>{esc(p["title"])}</h3><a href="problems/{esc(p["problem_id"])}/index.html">Read problem report →</a></article>')
    body+=sect('Problems','<div class="grid problem-grid">'+''.join(cards)+'</div>','problems');links.append(('problems','Problems'))
    return page(c['title'],root,hero(c['title'],f'{len(c["problems"])} optimization problems',f'<a href="{root}challenges/index.html">Challenges</a> / {esc(c["title"])}'),body,section_nav(links),active='challenges',
                canonical_path=f'challenges/{cid}/',
                description=f'{c["title"]}: validated results and AI-developed optimization approaches for all {len(c["problems"])} problems in this ESA SpOC challenge.')

def data_page():
    github=LINKS['github_url'];zenodo=LINKS['zenodo_url']
    gh='<a class="button" href="'+esc(github)+'">GitHub repository ↗</a>' if github else '<p>TODO: GitHub repository URL</p>'
    za='<a class="button" href="'+esc(zenodo)+'">Zenodo record ↗</a>' if zenodo else '<p class="muted">TODO: insert Zenodo DOI</p>'
    body=sect('Research artifacts',f'''<div class="grid"><article class="card"><h3>Code and solutions</h3><p>The spoc-ai repository contains the AI-developed algorithms, saved solutions, ESA evaluation code and problem data where redistribution is possible, scripts for validation and reproduction, compact plot data, and this website.</p>{gh}</article><article class="card"><h3>AI experiment outputs</h3><p>A single Zenodo record contains the ZIP archives for each model and challenge. Each archive preserves the model’s files, including its code, solutions, timing reports, available evaluation logs and retrospective explanation (<code>explanations.md</code>). The Zenodo record also includes the prompts used for the optimization experiments and for gathering the retrospective explanations. Together, these files document the experimental inputs and outputs.</p>{za}</article></div>''','artifacts')
    arxiv=LINKS.get('arxiv_url');title=LINKS['paper_title']
    paper_link=f'<a href="{esc(arxiv)}">Read the preprint on arXiv</a>' if arxiv else '<span class="muted">arXiv identifier pending</span>'
    body+=sect('Citation',f'<p>Tea Tušar and Jordan N. Cork. <i>{esc(title)}</i>. 2026. {paper_link}.</p>','citation')
    body+=sect('Using the repository','''<p>The repository is organized by challenge, problem and model. The same interface supports every problem: <a href="../validate/index.html">Validate</a> checks the saved solutions, and <a href="../reproduce/index.html">Reproduce</a> reruns the algorithms. Newly generated runs remain in the Git-ignored <code>runs/</code> folder. Large files from Zenodo can be used locally when needed; instructions are in <code>DATA.md</code>.</p><p>Our independent validation and analysis are distinct from the AI models’ own reports. The full fitness comparison is in <a href="../assets/fitness-claims.csv">fitness-claims.csv</a>; its provenance fields identify the source of each AI-reported fitness. <a href="../assets/public-best-evidence.json">Public best evidence</a> records the leaderboard references for all 22 problems.</p>''','organization')
    body+=sect('Understanding the plots','''<p>Fitness always uses the competition’s minimization convention. For the bi-objective problems, set quality is measured by negative hypervolume; candidate objectives are shown separately in objective space. Convergence uses the available recorded elapsed optimization time, with right-continuous steps at improvements. Both models appear on the same comparison axes. Where a common elapsed clock is unavailable, the problem page describes the specific recorded stage or full-fleet sequence used. Approximation sets are shown as step fronts through the validated objective pairs. Teal circles identify ChatGPT, orange squares identify Claude, and a gray dashed line marks the public best where a scalar benchmark is relevant. A star marks the first recorded candidate if the plotted search begins from an already optimized state. Different clocks, hardware and evaluation scopes mean these plots are not controlled speed comparisons.</p><p>Detailed search-history panels show recorded non-improving candidates where available. Dense data are shown with hexagonal counts. Evaluation-count plots are used only when a fresh start and complete meaningful evaluation history are established. Small plot-ready data and scripts are included in the repository; the full evaluation logs are in the Zenodo archives.</p>''','plots')
    body+=sect('Experimental prompts','<p>We used a challenge-specific opening sentence and one of two common instruction sets, for single- or multi-problem challenges. A separate follow-up asked the models for a factual retrospective without further optimization. <a href="../index.html#experimental-prompts">Read the three prompt templates</a>; the exact challenge-specific wording is retained in the Zenodo archives.</p>','prompts')
    shutil.copy2(ROOT/'LICENSE',DOCS/'assets/LICENSE.txt')
    body+=sect('License','<p>The project’s own source code is released under the <a href="../assets/LICENSE.txt">Mozilla Public License, version 2.0 (MPL-2.0)</a>, unless otherwise noted. ESA and other third-party code and data retain their applicable licenses and notices, including MPL-2.0 and GPL-3.0 where specified.</p>','license')
    body+=sect('Acknowledgments and AI disclosure','''<p>We acknowledge financial support from the Slovenian Research and Innovation Agency (young researchers program and research core funding No. P2-0209, and project No. GC-0001 “Artificial Intelligence for Science”).</p><p>ChatGPT 6.3 Astra Pro and Claude Opus 5.5 Extra were used to develop and execute the optimization algorithms and retrospectively document their own results. ChatGPT 6.2 Sol High was used for the subsequent audit and validation, repository and website preparation, analysis, figures and tables, and manuscript preparation. The authors retain responsibility for the scientific claims and final manuscript.</p>''','acknowledgments')
    return page('Data and code','../',hero('Data & code','Access the research artifacts, experimental prompts and plot data.'),body,section_nav([('artifacts','Artifacts'),('citation','Citation'),('organization','Repository'),('plots','Plots'),('prompts','Prompts'),('license','License'),('acknowledgments','Acknowledgments and AI disclosure')]),active='data')

def build_challenge(c):
    cid=c['challenge_id'];target=DOCS/'challenges'/cid
    if len(c['problems'])==1:
        write(target/'index.html',problem_page(c,c['problems'][0],'../../'))
    else:
        write(target/'index.html',hub_page(c,'../../'))
        for p in c['problems']:
            write(target/'problems'/p['problem_id']/'index.html',problem_page(c,p,'../../../../'))

from website_guides import validate_page,reproduce_page

def main():
    a=argparse.ArgumentParser(description=__doc__);a.parse_args()
    manifests=[json.loads(path.read_text(encoding='utf-8')) for path in sorted((ROOT/'challenges').glob('*/challenge.json'))]
    shutil.copy2(ROOT/'results/fitness-claims.csv',DOCS/'assets/fitness-claims.csv')
    shutil.copy2(ROOT/'results/public-best-evidence.json',DOCS/'assets/public-best-evidence.json')
    for name in ('repeat-validation.csv','repeat-validation-evidence.json'):
        source=ROOT/'results'/name
        if source.is_file():shutil.copy2(source,DOCS/'assets'/name)
    (DOCS/'assets/package-usage.csv').unlink(missing_ok=True)
    (DOCS/'assets/prompts.md').unlink(missing_ok=True)
    write(DOCS/'index.html',home(manifests))
    write(DOCS/'challenges/index.html',page('Challenges','../',hero('Challenge reports','Explore the 12 ESA challenges and their 22 optimization problems.'),sect('All challenges',catalog(manifests,'../'),'reports'),active='challenges'))
    write(DOCS/'validate/index.html',validate_page(manifests))
    write(DOCS/'reproduce/index.html',reproduce_page(manifests))
    write(DOCS/'data/index.html',data_page())
    for c in manifests:build_challenge(c)
    prune_generated_assets(DOCS,[c['challenge_id'] for c in manifests])
    (DOCS/'.nojekyll').touch()
    print(f'Generated spoc-ai website for {len(manifests)} challenge(s) in {DOCS}')

if __name__=='__main__':main()
