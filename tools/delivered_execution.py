"""Non-algorithmic staging and compiler compatibility for delivered source."""
import os,shutil,sys,json
from pathlib import Path
from common import load_json,check_sha
from reproduce import staged_problem

SOURCE_EXTENSIONS={'.py','.cpp','.hpp','.h'}

def clean_stage(c,model,out):
    """Stage verified source and official instance only."""
    work=out/'work';work.mkdir();staged=[]
    prefix=model+'/algorithm/'
    for entry in load_json(c/'provenance-manifest.json')['files']:
        rel=entry['repository_path']
        if not rel.startswith(prefix) or Path(rel).suffix not in SOURCE_EXTENSIONS:continue
        src=c/rel;check_sha(src,entry['sha256'])
        dest=work/rel[len(prefix):];dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src,dest);staged.append({'path':dest.relative_to(work).as_posix(),'sha256':entry['sha256']})
    if model=='chatgpt':staged_problem(c,work,'esa.py')
    else:
        (work/'official').mkdir(exist_ok=True);staged_problem(c,work/'official','udp_official.py')
    return work,staged

def compiler_environment(out,compiler='g++'):
    """Only platform-specific compiler adaptation; original program owns algorithm parameters."""
    exe=shutil.which(compiler)
    if not exe:raise FileNotFoundError(f'C++ compiler not found: {compiler}')
    exe=str(Path(exe).absolute());folder=out/'compiler-bin';folder.mkdir()
    compat=folder/'include'/'bits';compat.mkdir(parents=True)
    (compat/'stdc++.h').write_text('#pragma once\n'+''.join(f'#include <{x}>\n' for x in ('algorithm','array','cassert','chrono','cmath','cstdint','cstdio','cstdlib','cstring','fstream','functional','iomanip','iostream','limits','map','memory','numeric','random','set','sstream','string','tuple','unordered_map','unordered_set','utility','vector','ctime')))
    script=folder/'g++'
    script.write_text('''#!/usr/bin/env python3
import os,sys,json,subprocess
original=sys.argv[1:]
args=list(original)
if sys.platform=='darwin':
 args=['-dynamiclib' if a=='-shared' else a for a in args if a!='-march=native']
 args+=['-I',os.environ['SPOC_COMPAT_INCLUDE']]
with open(os.environ['SPOC_COMPILER_LOG'],'a') as f:
 f.write(json.dumps({'requested':original,'executed':args})+'\\n')
sys.exit(subprocess.call([os.environ['SPOC_COMPILER'],*args]))
''')
    script.chmod(0o755)
    env=os.environ.copy();env.update(PATH=str(folder)+os.pathsep+env.get('PATH',''),SPOC_COMPILER=exe,SPOC_COMPAT_INCLUDE=str(compat.parent),SPOC_COMPILER_LOG=str(out/'compiler.jsonl'),MPLBACKEND='Agg')
    return env,{'compiler':Path(exe).name,'platform':sys.platform,'portability_changes':['omit -march=native','translate -shared to -dynamiclib','provide standard-header compatibility include'] if sys.platform=='darwin' else []}
