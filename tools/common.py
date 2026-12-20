"""Shared repository paths, integrity checks and non-destructive output helpers."""
from pathlib import Path
import hashlib, json, os, shlex, time
ROOT = Path(__file__).resolve().parents[1]
CHALLENGE = '01-delivery-scheduling'
MODELS = ('chatgpt','claude')

DEFAULT_PROBLEM = 'main'

def challenge_manifest(challenge):
    path = ROOT/'challenges'/challenge/'challenge.json'
    if Path(challenge).name != challenge or not path.is_file():
        raise ValueError(f'Unsupported challenge {challenge!r}')
    return load_json(path)

def problem_path(challenge, problem=None):
    """Resolve a registered problem. A sole problem is selected automatically."""
    manifest=challenge_manifest(challenge)
    problems=manifest['problems']
    if problem is None:
        if len(problems)!=1:
            raise ValueError(f'Select a problem in {challenge}: '+', '.join(p['problem_id'] for p in problems))
        problem=problems[0]['problem_id']
    if problem not in {p['problem_id'] for p in problems} or Path(problem).name!=problem:
        raise ValueError(f'Unknown problem {problem!r} in {challenge}')
    return ROOT/'challenges'/challenge/'problems'/problem

def challenge_path(challenge, problem=None):
    # Delivery Scheduling adapter is the currently implemented adapter.
    if challenge != CHALLENGE or problem not in (None,DEFAULT_PROBLEM):
        raise ValueError(f'No execution adapter for {challenge!r}, problem {problem!r}')
    return problem_path(challenge,problem)

def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False, ensure_ascii=False)+'\n', encoding='utf-8')

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def check_sha(path, expected):
    actual=sha256(path)
    if expected!=actual: raise ValueError(f'SHA-256 mismatch: {path}\nexpected {expected}\nactual   {actual}')

def execution_run_label(model, quick=False, through='full'):
    """Name execution directories by budget and, when applicable, partial stage."""
    label = model + ('-quick' if quick else '-full')
    return label if through == 'full' else f'{label}-{through}'

def unique_run(challenge,model,out=None,problem=DEFAULT_PROBLEM):
    path=Path(out).expanduser().resolve() if out else ROOT/'runs'/challenge/problem/model/str(time.time_ns())
    path.mkdir(parents=True,exist_ok=False)
    return path


def verification_command(report):
    """Return a paste-ready verification command for the current terminal."""
    script=ROOT/'tools/verify_run.py'
    # Keep the familiar command from the repo root, but use an absolute
    # script path if an entry point or list_runs was invoked elsewhere.
    if Path.cwd().resolve()==ROOT:
        script=script.relative_to(ROOT)
    report=Path(report).expanduser().resolve()
    if os.name=='nt':
        # Native Windows Anaconda Prompt or PowerShell, including path spaces.
        return f'python "{script}" "{report}"'
    return shlex.join(['python',str(script),str(report)])

def print_run_report(out):
    """Print the report path and the exact command, with the command last."""
    out=Path(out)
    report=out/'run-report.zip'
    print('Run report:',report,flush=True)
    if not (out/'solution.json').is_file():
        print('No returned solution in this report; verification will report its status or diagnostic error.',flush=True)
    print('Verify this report (copy and paste):',flush=True)
    print(verification_command(report),flush=True)
