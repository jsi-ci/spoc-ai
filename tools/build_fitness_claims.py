"""Extract and preserve original reported fitness from archived model deliverables.

Declarations identify source locations, never the independent evaluator metadata.
Re-run when adding a model/problem. Original evidence files are not changed.
"""
import csv
import json
from decimal import Decimal
from common import ROOT, load_json, problem_path, sha256, write_json
from fitness_claims import comparison_fields

# Each entry: challenge number, problem, model, original source, exact locator,
# original literal (for prose), and rounded decimal places (if explicitly rounded).
SOURCES = []
def prose(n,p,m,f,line,literal,places=None):
    SOURCES.append((n,p,m,f,line,literal,places))
def machine(n,p,m,f,pointer):
    SOURCES.append((n,p,m,f,pointer,None,None))

prose(1,'main','chatgpt','provenance/original-approach.md',7,'−9.593937873840332')
prose(1,'main','claude','provenance/original-report.md',8,'-9.593932',6)
machine(2,'main','chatgpt','evidence/summary.json','/official_score')
prose(2,'main','claude','original-readme.md',3,'−5,907,097.769',3)
prose(3,'main','chatgpt','original-readme.md',3,'−11.046300325581022')
prose(3,'main','claude','original-readme.md',3,'-11.396779',6)
prose(4,'main','chatgpt','original-readme.md',24,'−6484.75753784174')
prose(4,'main','claude','original-readme.md',5,'−6533.463',3)
prose(5,'main','chatgpt','evidence/approach.md',3,'1.364320993423462')
prose(5,'main','claude','original-readme.md',3,'1.255735',6)
prose(6,'main','chatgpt','original-approach.md',14,'273.2498964815022')
machine(6,'main','claude','original-summary.json','/score')
for p,key in [('iss','ISS'),('jwst','JWST'),('enterprise','Enterprise')]:
    machine(7,p,'chatgpt','evidence/scores.json',f'/problems/{key}/score')
    machine(7,p,'claude','original-best.json','/official_fitness')
for p in ('tiny','dro','halo'):
    machine(8,p,'chatgpt','original-best.json','/score')
    machine(8,p,'claude','original-best.json','/fitness')
for p in ('small','medium','large'):
    machine(9,p,'chatgpt','original-best.json','/score')
    machine(9,p,'claude','original-best.json','/official_score')
    machine(10,p,'chatgpt','original-best.json','/score')
    machine(10,p,'claude','original-best.json','/score')
prose(11,'main','chatgpt','original-approach.md',3,'28')
machine(11,'main','claude','evidence/best_solution.json','/score')
for p in ('matching-i','matching-ii','trajectory-matching'):
    machine(12,p,'chatgpt','@evidence/chatgpt/comparison.json',f'/problems/{p}/score')
for p,line,value in [('matching-i',10,'−33,567.564'),('matching-ii',11,'−73,865.754'),('trajectory-matching',12,'−509,964.133')]:
    prose(12,p,'claude','original-readme.md',line,value,3)


def extract(c, m, f, locator, literal, places):
    if f.startswith('@'):
        base = c.parent.parent
        source = base/f[1:]
        manifest = base/'evidence'/m/'provenance.json'
    else:
        base = c
        source = c/m/f
        manifest = c/'provenance-manifest.json'
    digest = sha256(source)
    entry = next((e for e in load_json(manifest)['files'] if e['repository_path'] == source.relative_to(base).as_posix()), None)
    if entry is None or entry['sha256'] != digest:
        raise ValueError(f'Original provenance mismatch: {source}')
    orig = source.read_text(encoding='utf-8')
    if isinstance(locator, int):
        line = orig.splitlines()[locator-1]
        if literal not in line:
            raise ValueError(f'Original claim missing: {source}:{locator}: {line}')
        value = Decimal(literal.replace('−','-').replace(',',''))
        loc = {'line':locator}
    else:
        value = json.loads(orig, parse_float=Decimal, parse_int=Decimal)
        for key in locator.split('/')[1:]:
            value = value[key.replace('~1','/').replace('~0','~')]
        value = Decimal(str(value))
        literal = str(value)
        loc = {'json_pointer':locator}
    return {
        'schema_version':1,
        'reported_fitness':str(value),
        'precision':'rounded_decimal' if places is not None else ('integer' if value == value.to_integral_value() else 'full_precision'),
        'decimal_places':places,
        'source':{
            'repository_path':source.relative_to(ROOT).as_posix(),
            'archive_member':next(entry[k] for k in ('source_archive_member','source_member','archive_member','archive_path') if k in entry),
            'sha256':digest,
            'literal':literal,
            **loc,
        },
    }


def main():
    challenges = {int(p.name[:2]):p.name for p in (ROOT/'challenges').iterdir() if (p/'challenge.json').is_file()}
    rows = []
    for n,p,m,f,loc,literal,places in SOURCES:
        cid=challenges[n]
        c=problem_path(cid,p)
        claim=extract(c,m,f,loc,literal,places)
        write_json(c/m/'reported-result.json',claim)
        baseline=load_json(c/m/'metadata.json')['result']['official_fitness']
        fields=comparison_fields(cid,p,m,baseline)
        rows.append(dict(challenge=cid,problem_id=p,model=m,reported_fitness=claim['reported_fitness'],
            independently_verified_fitness=baseline,agreement=fields['reported_fitness_agreement'],
            precision=claim['precision'],rounding_absolute_tolerance=fields['reported_fitness_rounding_absolute_tolerance'],
            source=claim['source']['repository_path'],source_locator=str(loc),source_sha256=claim['source']['sha256']))
    with (ROOT/'results/fitness-claims.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    from collections import Counter
    print(len(rows),Counter(r['agreement'] for r in rows))
    for r in rows:
        if r['agreement']!='exact':print(r['challenge'],r['model'],r['reported_fitness'],r['independently_verified_fitness'],r['agreement'])

if __name__=='__main__':
    main()
