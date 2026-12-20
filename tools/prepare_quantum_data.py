"""Extract and hash-check the two original Quantum Communications Constellations evaluation logs into data/."""
import argparse,hashlib,zipfile,os
from pathlib import Path
from common import ROOT,problem_path,load_json,check_sha
from quantum_constellations import CHALLENGE
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--chatgpt-zip',type=Path,required=True);p.add_argument('--claude-zip',type=Path,required=True);a=p.parse_args()
    for entry in load_json(problem_path(CHALLENGE)/'data-manifest.json')['files']:
        model=entry['model'];dest=ROOT/entry['repository_path'];dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists():
            check_sha(dest,entry['sha256']);print('Existing verified:',dest.relative_to(ROOT));continue
        tmp=dest.with_name(dest.name+'.partial')
        if tmp.exists():raise FileExistsError(f'Partial file already exists: {tmp}')
        try:
            with zipfile.ZipFile(getattr(a,model+'_zip')) as z,z.open(entry['archive_member']) as f,tmp.open('xb') as out:
                h=hashlib.sha256();n=0
                for b in iter(lambda:f.read(1024*1024),b''):h.update(b);out.write(b);n+=len(b)
            if h.hexdigest()!=entry['sha256'] or n!=entry['bytes']:raise ValueError('Log digest or size mismatch')
            os.replace(tmp,dest);print('Extracted:',dest.relative_to(ROOT))
        except BaseException:
            if tmp.is_file():tmp.unlink()
            raise
if __name__=='__main__':main()
