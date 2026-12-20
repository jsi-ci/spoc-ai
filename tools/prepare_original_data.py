"""Extract and hash-check a model's original archived files into ignored storage."""
import argparse,hashlib,shutil,tempfile,zipfile
from pathlib import Path
from common import ROOT,load_json,sha256,check_sha
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('challenge');p.add_argument('model',choices=['chatgpt','claude']);p.add_argument('archive',type=Path);a=p.parse_args()
    if Path(a.challenge).name!=a.challenge:p.error('Invalid challenge ID')
    manifest=load_json(ROOT/'challenges'/a.challenge/f'original-archive-manifest-{a.model}.json')
    check_sha(a.archive,manifest['sha256'])
    with zipfile.ZipFile(a.archive) as z:
        for row in manifest['files']:
            target=(ROOT/row['repository_path']).resolve()
            if not target.is_relative_to(ROOT/'data'/a.challenge):raise ValueError('Unsafe manifest path')
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():check_sha(target,row['sha256']);continue
            with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as t:
                tmp=Path(t.name)
                with z.open(row['archive_member']) as f:shutil.copyfileobj(f,t)
            try:
                check_sha(tmp,row['sha256']);tmp.replace(target)
            finally:tmp.unlink(missing_ok=True)
    print('Original archived files verified and extracted into ignored data directory.')
if __name__=='__main__':main()
