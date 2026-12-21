"""Insert expandable recorded-point diagnostics into the static problem reports."""
import html
import re
import shutil
from common import ROOT,load_json

def details(c,p,root,content):
    cid=c['challenge_id'];pid=p['problem_id']
    directory=ROOT/'results/search-details'/cid/pid
    if not directory.is_dir():return content
    num=int(cid[:2])
    names={'chatgpt':'ChatGPT','claude':'Claude'}
    mo=num in (2,4,9)
    title='Recorded candidates in objective space' if mo else 'Detailed search history'
    items=[]
    for model,name in names.items():
        folder=directory/model
        if not (folder/'plot.json').exists():continue
        info=load_json(folder/'plot.json')
        if info['status']!='available':
            items.append(f'<p><strong>{name}:</strong> The detailed candidate plot requires the original evaluation log. The repository includes the existing derived results and the extraction instructions.</p>')
            continue
        target=ROOT/'docs/assets'/cid/pid
        target.mkdir(parents=True,exist_ok=True)
        base=f'{root}assets/{cid}/{pid}/'
        for file in ('search-details.png','evaluation-count.png'):
            if (folder/file).is_file():shutil.copy2(folder/file,target/f'{model}-{file}')
        scope='Logged objective pairs and verified final sets.' if mo else 'Recorded candidate fitness and the running best within each scoring scope.'
        if num==9 and model=='claude':scope='Feasible profile breakpoints derived from logged elimination orders; verified final sets overlaid. These are not individual evaluator calls.'
        if num==8 and model=='claude':scope='Current formation scores at sampled trace events, reconstructed from counts; not an exhaustive candidate ledger.'
        if num==7 and model=='claude':scope='Accelerated formula scores and reported official milestones, shown separately.'
        if num==7 and model=='chatgpt':scope='Complete search candidates with matched official replay scores; verification-only records excluded. Stars mark first logged candidates of seeded final runs.'
        if num==8 and model=='chatgpt' and pid!='tiny':scope='Complete formations with matched ESA replay fitness. Stars mark the first logged candidates in runs initialized from earlier grids.'
        if num==5:scope='Comparable aggregate-mission scores only, split by official and accelerated evaluator. Route and single-scenario records are excluded.'
        if num==10 and model=='claude':scope='Complete tours scored in the merged logs; reported infeasible scored tours are shown separately without a running-best line. Unscheduled tours and unlogged surrogate moves are excluded.'
        if num==11 and model=='claude':scope='Recorded fleets on the merged campaign clock, including retrospectively scored prototypes. Dotted lines mark starts of recorded stages. Internal search moves are not fully logged.'
        if num==12 and pid=='trajectory-matching' and model=='chatgpt':scope='Six completed mission evaluations; interrupted attempts have no scored point.'
        if num==3 and model=='claude':scope='Rounded internal-simulator scores; official final verification is separate.'
        if num==4 and model=='claude':scope='Retained internal objective pairs and official checks, shown separately. Some internal rows lack complete vectors; their feasibility is reported rather than independently certified.'
        if info.get('warm_start'):scope+=' '+info['warm_start']+' The star marks the first logged point.'
        items.append(f'<figure><img loading="lazy" src="{base}{model}-search-details.png" alt="{name}: {html.escape(title)}"><figcaption>{name} · {info["points"]:,} plotted points. {html.escape(scope)}</figcaption></figure>')
        if info.get('evaluation_count_plot'):
            items.append(f'<figure><img loading="lazy" src="{base}{model}-evaluation-count.png" alt="{name}: fitness versus complete evaluation count"><figcaption>All seven ESA evaluations from the original fresh-start sampler, in evaluation order.</figcaption></figure>')
    if not items:return content
    intro=('Background points represent recorded (or explicitly reconstructed) candidate objective pairs, not set hypervolume. The outlined markers identify the independently evaluated final sets. ' if mo else 'Points show the recorded fitness values, including non-improvements where available. Lines track the running best within a scoring scope. ')
    intro+='Dense histories are shown as counts in hexagonal bins. Data coverage is specific to each log.'
    extra='<details class="search-details"><summary>'+title+'</summary><p>'+intro+'</p>'+''.join(items)+'<p class="muted">Plot-ready numeric data and regeneration instructions are provided in the repository under <code>results/search-details/</code> and the <a href="'+root+'data/index.html">data and code</a> page.</p></details>'
    # For torso, put objective-space diagnostics beside the trade-off figure.
    if num==9:
        match=re.search(r'<section[^>]*id="front"[^>]*>',content)
    else:
        matches=list(re.finditer(r'<section[^>]*><h2>[^<]*convergence[^<]*</h2>',content,re.I))
        match=matches[-1] if matches else None
    if not match:raise ValueError(f'No plot section in {cid}/{pid}')
    end=content.index('</section>',match.end())
    return content[:end]+extra+content[end:]
