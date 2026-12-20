#!/usr/bin/env python3
"""Make a bounded, clearly labelled inspection bundle from one local experiment folder.
Does not change, follow symlinks from, or archive an entire source tree indiscriminately.
The resulting ZIP is NOT a substitute for the original research archive.
"""
import argparse,gzip,hashlib,json,os,zipfile
from pathlib import Path
SKIP={'.git','.venv','venv','__MACOSX','__pycache__','.DS_Store'}
CODE={'.py','.cpp','.hpp','.c','.h','.md','.json','.toml','.yaml','.yml','.txt','.sh','.ipynb'}

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--max-file-mib',type=float,default=10);p.add_argument('--max-total-mib',type=float,default=50);p.add_argument('--hash-omitted',action='store_true',help='Also hash omitted large files (reads their complete contents locally)');a=p.parse_args()
    source=a.source.expanduser().resolve(strict=True);out=a.out.expanduser().resolve()
    if not source.is_dir():p.error('Source must be a directory')
    if out==source or source in out.parents:p.error('Write the inspection ZIP outside the source directory')
    if out.exists():raise FileExistsError(out)
    if min(a.max_file_mib,a.max_total_mib)<=0:p.error('Positive limits required')
    paths=[]; skipped=[]
    for root,dirs,files in os.walk(source,followlinks=False):
        base=Path(root);keep=[]
        for name in sorted(dirs):
            child=base/name
            if name in SKIP or child.is_symlink():skipped.append({'path':child.relative_to(source).as_posix(),'reason':'administrative directory or symbolic link not traversed'})
            else:keep.append(name)
        dirs[:]=keep
        for name in files:
            child=base/name
            if name in SKIP or child.is_symlink() or not child.is_file():skipped.append({'path':child.relative_to(source).as_posix(),'reason':'administrative file, symbolic link, or non-regular file'});continue
            paths.append(child)
    paths.sort(key=lambda q:(q.suffix.lower() not in CODE,q.relative_to(source).as_posix()))
    records=[];nb=0;limit=int(a.max_total_mib*1024**2);single=int(a.max_file_mib*1024**2)
    out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for q in paths:
            rel=q.relative_to(source).as_posix();size=q.stat().st_size
            row={'path':rel,'bytes':size}
            if q.suffix.lower() in {'.zip','.tar','.7z'}:reason='nested archive omitted; retain separately'
            elif size>single:reason='per-file limit'
            elif nb+size>limit:reason='total file budget'
            else:
                z.write(q,'files/'+rel);nb+=size;reason=None;row['included']=True;row['sha256']=sha(q)
            if reason:
                row.update(included=False,reason=reason)
                if a.hash_omitted:row['sha256']=sha(q)
                if q.name.lower().endswith(('.csv','.csv.gz')):
                    opener=gzip.open if q.name.lower().endswith('.gz') else open
                    try:
                        with opener(q,'rb') as f:sample=f.read(min(65536,max(0,limit-nb)))
                        lines=sample.splitlines(keepends=True)[:11]
                        if lines:
                            data=b''.join(lines); dest='previews/'+rel+'.preview.txt';z.writestr(dest,data);nb+=len(data);row['preview']=dest;row['preview_note']='Prefix only; up to 11 lines / 64 KiB, possibly truncated. Not an original complete log.'
                    except (OSError,EOFError) as e:row['preview_error']=str(e)
            records.append(row)
        manifest={'purpose':'inspection bundle only, not the original experiment archive','source_folder':source.name,'included_file_bytes_and_previews':nb,'files':records,'skipped_entries':skipped,'warning':'Review filenames and included contents before sharing. Omitted raw files remain on your computer.'}
        z.writestr('intake-manifest.json',json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    print(f'{out}: {out.stat().st_size:,} bytes; {sum(r["included"] for r in records)} files included, {sum(not r["included"] for r in records)} omitted')
if __name__=='__main__':main()
