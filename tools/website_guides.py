"""Central Validate and Reproduce pages; all command snippets live here."""
from html import escape
from common import ROOT,load_json
from website_results import record,score,AGREEMENT,VALIDATED,REPORTED,REPRODUCED,problem_href,problem_label,problem_key,MODELS
from website_execution import status_table, overview
from batch_environments import recipes

def selector(manifests,mode,code):
    """Progressively enhanced command generator, plus a copyable no-JS example."""
    options=[]
    for c in manifests:
        for p in c['problems']:
            cid,pid=c['challenge_id'],p['problem_id']
            phase='verify' if mode=='verify' else 'execute'
            linux={m:str(recipes(cid,pid,m,phase,False).linux_only).lower() for m in MODELS}
            options.append(f'<option data-linux-chatgpt="{linux["chatgpt"]}" data-linux-claude="{linux["claude"]}" value="{problem_key(c,p)}" data-challenge="{cid[:2]}" data-problem="{escape(pid)}">{escape(problem_label(c,p))}</option>')
    initial='python tools/batch_reproduce.py --mode '+mode+' --challenge 01 --model chatgpt --problem main'
    return f'''<div class="command-picker" data-command-mode="{mode}"><div class="picker-fields"><label>Problem<select name="problem">{''.join(options)}</select></label><label>Model<select name="model"><option value="chatgpt">ChatGPT</option><option value="claude">Claude</option><option value="both">Both models</option></select></label><label>Environment<select name="platform"><option value="native">Native Conda / Linux / WSL 2</option><option value="docker">Linux in Docker</option></select></label></div><p class="muted command-message" aria-live="polite"></p>{code(initial)}<noscript><p>Change the challenge number, model and problem ID in the example command to select another result.</p></noscript></div>'''

def setup(code):
    return '<p>Download or clone the repository from <a href="../data/index.html">Data &amp; code</a>. Open a terminal in its root directory. Install Conda if needed, then create and activate this controller environment once:</p>'+code('conda create -n spoc-ai python=3.12 -y\nconda activate spoc-ai')+'<p>The batch script installs or reuses the appropriate isolated environments. It does not install dependencies into the controller environment.</p>'

def linux_notes(code,mode):
    if mode=='verify':
        return '<p>On macOS, most checks can be attempted natively. The pinned evaluator environments for Interferometric Mission and Logistics Trajectory Matching require Linux x86-64. The native batch reports these as unsupported. If Docker is installed and working, run:</p>'+code('bash tools/run_linux_batch.sh')+'<p>Alternatively, on a Linux x86-64 host or Windows WSL 2 with Conda installed there:</p>'+code('python tools/batch_reproduce.py --mode verify --challenge 08 12 --problem tiny dro halo trajectory-matching')+'<p>If a native dependency fails, or the fitness differs from the reference, repeat the affected check on Linux. For Morphing Rovers, a small numerical difference was observed in the native macOS evaluation; Linux is the reference.</p>'
    return '<p>Use Linux x86-64 (or Windows WSL 2 with Conda in Ubuntu) for compiled algorithms and legacy dependencies. On Linux, install the compiler and support utilities once:</p>'+code('sudo apt install build-essential zlib1g-dev curl unzip zstd')+'<p>On macOS, a working Docker install provides a Linux environment; for expensive searches, a physical x86-64 Linux host is preferable. Claude’s Logistics solvers need AVX-512, GNU C++ and glibc libmvec, so use a compatible Linux x86-64 CPU rather than assuming Apple Silicon emulation supports those instructions.</p>'

def validate_page(manifests):
    from build_website import page,hero,sect,code,section_nav
    entries=[];exact=rounded=other=feasible=0
    for c in manifests:
        for p in c['problems']:
            vals=[]
            for m in MODELS:
                r,meta,f=record(c,p,m)
                status=f['reported_fitness_agreement']
                exact+=status=='exact';rounded+=status=='within_reported_precision';other+=status not in ('exact','within_reported_precision')
                feasible+=bool(meta['result']['feasible'])
                vals.append('<td>'+score(r['official_fitness'],9)+'<small>'+escape(AGREEMENT[status])+'</small></td>')
            entries.append(f'<tr><th scope="row"><a href="{problem_href(c,p,"../")}#results">{escape(problem_label(c,p))}</a></th>'+''.join(vals)+'</tr>')
    total=exact+rounded+other
    body=sect('What we validated',f'''<p class="lede">Validation checks the solutions reported by the two AI models, not the optimization algorithms used to obtain them. We recomputed the competition fitness and checked solution feasibility using ESA’s evaluation code and problem data.</p><div class="bigstats study-stats"><div><b>{feasible}/{total}</b><span>Feasible results</span></div><div><b>{exact}</b><span>Exact fitness matches</span></div><div><b>{rounded}</b><span>Matches at reported precision</span></div></div><p>All {total} model–problem results agree with the reported fitness at its stated precision. For a bi-objective problem, validation evaluates the complete delivered set and computes its negative hypervolume. The <a href="../challenges/index.html">problem reports</a> show the public best, {REPORTED}, {VALIDATED}, agreement and solution properties.</p><p>Programmable Cubes is a special case: Claude’s saved vectors contained invalid unused padding. The repository normalizes only the ignored slots, without changing the active command sequences or fitness. Delivery Scheduling also has a small floating-point summation-order effect; its physical objective is unchanged.</p>''','assessment')
    body+=sect('Validation results','''<p>The values below are validated fitness; agreement is with the AI-reported fitness. Select a problem for the full comparison.</p><div class="scroll"><table class="validation-table"><thead><tr><th scope="col">Problem</th><th scope="col" class="gpt-heading">ChatGPT</th><th scope="col" class="claude-heading">Claude</th></tr></thead><tbody>'''+''.join(entries)+'</tbody></table></div><p><a href="../assets/fitness-claims.csv">Download the full comparison (CSV)</a>.</p>','results')
    nav=[('assessment','Our validation'),('results','Results')]
    evidence_path=ROOT/'results/repeat-validation-evidence.json'
    if evidence_path.is_file():
        evidence=load_json(evidence_path);counts=evidence['counts'];matched=counts.get('matched',0)
        discrepancy=counts.get('evaluated_without_match',0);failed=counts.get('setup_failed',0)
        import csv
        with (ROOT/'results/repeat-validation.csv').open(newline='',encoding='utf-8') as f:
            attempts=list(csv.DictReader(f))
        repeat_text=f'<p>We repeated the saved-solution checks on a second computer, using native macOS and Linux x86-64 in Docker. <strong>{matched} of {evidence["total_cases"]}</strong> model–problem results matched on at least one of the tested platforms.'
        from decimal import Decimal
        exact_cases={(r['challenge'],r['problem_id'],r['model']) for r in attempts if r['status']=='passed' and Decimal(r['current_fitness'])==Decimal(r['validated_fitness'])}
        if matched:
            repeat_text+=f' {len(exact_cases)} matched the reference fitness exactly'
            if matched>len(exact_cases):repeat_text+=f'; {matched-len(exact_cases)} matched within the documented evaluator tolerance'
            repeat_text+='.'
        if discrepancy:repeat_text+=f' {discrepancy} returned a different fitness without a matching repeat check yet.'
        if failed:repeat_text+=f' {failed} could not yet be evaluated because environment installation failed.'
        repeat_text+='</p>'
        if evidence['all_evaluated_attempts_feasible']:repeat_text+='<p>Every solution evaluated in these repeat checks was feasible.</p>'
        rover=next((r for r in attempts if r['challenge']=='05-morphing-rovers' and r['model']=='chatgpt' and r['platform']=='macOS arm64' and r['status']=='failed'),None)
        if rover:
            rover_linux_matches={r['model'] for r in attempts if r['challenge']=='05-morphing-rovers' and r['platform'].startswith('Linux') and r['status']=='passed'}
            resolved=' Both models’ Morphing Rovers results matched the reference fitness exactly on Linux.' if rover_linux_matches==set(MODELS) else ' The reference computation used Linux.'
            repeat_text+=f'<p>ChatGPT’s Morphing Rovers solution returned {score(float(rover["current_fitness"]),9)} on macOS, compared with the reference {score(float(rover["validated_fitness"]),9)}. It still improves on the public best.{resolved}</p>'
        if any(r['status']=='setup_failed' and 'libtbb.so.12' in r['note'] for r in attempts):
            if failed:repeat_text+='<p>The remaining checks are for Interferometric Mission, where a missing runtime library prevented evaluator initialization on Linux. These attempts did not evaluate the solutions.</p>'
        repeat_text+='<p><a href="../assets/repeat-validation.csv">Repeat-validation results (CSV)</a> · <a href="../assets/repeat-validation-evidence.json">Batch provenance (JSON)</a>. These checks are kept separate from the reference validation above.</p>'
        body+=sect('Repeat validation',repeat_text,'repeat-results');nav.append(('repeat-results','Repeat validation'))
    body+=sect('Validate on your computer',setup(code)+'<h3>All solutions</h3>'+code('python tools/batch_reproduce.py --mode verify')+'<p>No optimizer execution or Zenodo archive is needed. The script prepares ESA data where necessary. '+ 'It writes a concise <code>summary.csv</code> comparison and the full result dictionaries to a compact <code>batch-report.zip</code> under <code>runs/batches/</code>.</p><h3 id="individual">A particular solution</h3>'+selector(manifests,'verify',code)+ '<h3>Platform requirements</h3>'+linux_notes(code,'verify'),'run')
    body+=sect('Understand the result','''<p>In the summary, look at the current fitness, feasibility and whether it matches the AI-reported fitness and our validated fitness. Both agreement flags should be true for a successful repeat validation. A rounded report is compared at its stated precision, not as though all digits were reported.</p><p>A successful validation is evidence that the solution achieves its fitness. It does not show that rerunning the algorithm finds that solution. For the latter, see <a href="../reproduce/index.html">Reproduce</a>.</p>''','interpret')
    return page('Validate','../',hero('Validate the solutions','Check the fitness and feasibility of the AI-reported solutions using the ESA evaluators.'),body,section_nav(nav+[('run','Validate yourself'),('interpret','Interpretation')]),active='validate')

def reproduce_page(manifests):
    from build_website import page,hero,sect,code,section_nav
    body=sect('What reproduction means','''<p class="lede">Reproduction starts the AI-developed algorithm from the ESA problem data and evaluates the new solution it returns. A reproduced solution can have the same fitness without being identical to the AI-reported solution.</p><p>We added a common execution interface and environment setup around the AI-developed algorithms, retaining their search methods and settings. Some experiments involved several development stages, previously optimized inputs, missing code revisions or time-limited searches. Repeating the available algorithm may therefore return a different solution, or may not recover the reported best. We record these outcomes rather than redesigning the algorithms to obtain a match.</p><p>Repeating a final stage from an already optimized state is a useful diagnostic but is not a reproduction from problem data. A fresh, independent LLM experiment is outside the scope of this study.</p>''','protocol')
    body+=sect('Reproduction results','<p>The four full-run batches were executed on an Apple Silicon Mac, natively where supported and in Linux x86-64 Docker. For repeated cases, the most recent batch result is shown, rather than the best of several attempts. Quick tests, conditional replays from optimized inputs, and earlier development tests are excluded. The execution receipts record that no historical optimized search inputs or saved final solutions were used. This does not establish that the models’ complete historical search sequences were reconstructed.</p><p>A result is successful when an independently evaluated new solution or approximation set is feasible, irrespective of whether its fitness matches the validated fitness. Three Claude Logistics programs require AVX-512 CPU instructions that are unavailable on the tested hardware; these are not failed optimization runs. Fitness agreement allows roundoff-scale differences in the Keplerian Tomato TSP (at most 10<sup>−10</sup> days). The original saved solutions remain validated independently of these outcomes.</p>'+overview()+status_table(manifests),'status')
    body+=sect('Reproduce on your computer',setup(code)+'<h3>All algorithms (batch)</h3><p>Full execution can take days and substantial disk space. It may not reproduce the AI-reported solutions, particularly when necessary historical inputs or revisions are unavailable. Preview the work without running anything:</p>'+code('python tools/batch_reproduce.py --plan --mode full')+'<p>Then start the complete batch:</p>'+code('python tools/batch_reproduce.py --mode full')+'<h3 id="individual">A particular algorithm</h3><p>Select a problem and model. The same batch controller creates the required execution environment and runs the selected algorithm.</p>'+selector(manifests,'full',code)+'<p>Use <code>--mode quick</code> for a shorter test where supported. Quick mode is not full reproduction.</p><h3>Platform requirements</h3>'+linux_notes(code,'full')+'<p>All new runs stay under the Git-ignored <code>runs/</code> directory. Ctrl+C produces a partial batch report; you can resume with the command printed by the script.</p>','run')
    body+=sect('Check a reproduced solution','''<p>The batch script evaluates the new solution and creates a compact <code>batch-report.zip</code>, including a concise <code>summary.csv</code>. Compare the reproduced fitness with the new run’s reported fitness, the validated AI-reported fitness and the public best. A feasible new solution with a different fitness is a valid result, but not a match to the AI-reported fitness.</p><p>For individual executions, the optimizer prints the exact report-validation command. Use it to validate the newly returned solution; detailed diagnostics remain in the JSON report. Saved-solution checks are on the <a href="../validate/index.html">Validate</a> page.</p>''','reports')
    return page('Reproduce','../',hero('Reproduce the solutions','Run the AI-developed algorithms and compare their newly obtained solutions with the reported results.'),body,section_nav([('protocol','Meaning'),('status','Results'),('run','Reproduce yourself'),('reports','Check a new result')]),active='reproduce')
