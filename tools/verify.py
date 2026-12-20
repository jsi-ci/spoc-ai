#!/usr/bin/env python3
"""Verify stored solutions using byte-identical official evaluator and candidate database."""
import argparse, json, sys
from pathlib import Path
from common import CHALLENGE, MODELS, challenge_path, load_json
from delivery_scheduling import audit_vector

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('challenge',nargs='?',choices=[CHALLENGE,'02-trappist-tour','03-mining','04-quantum-communications-constellations','05-morphing-rovers'],default=CHALLENGE);p.add_argument('--problem',choices=['main'],default='main');p.add_argument('--model',choices=(*MODELS,'both'),default='both');p.add_argument('--vector',type=Path,help='Optional replacement vector (requires --model chatgpt or claude)');a=p.parse_args()
    if a.vector and a.model=='both':p.error('--vector requires a single model')
    if a.challenge=='05-morphing-rovers':
        from common import problem_path
        from morphing_rovers import audit_vector,summary,comparison
        c=problem_path(a.challenge,a.problem);ok=True
        for model in MODELS if a.model=='both' else (a.model,):
            try:r=audit_vector(c,load_json(a.vector or c/model/'solution.json'))
            except ImportError as e:p.exit(2,str(e)+'\n')
            brief=summary(r)
            if not a.vector:brief.update(comparison(r,load_json(c/model/'metadata.json')))
            ok &= r['feasible'] and r['aggregation_matches'] and (a.vector is not None or brief['same_official_fitness'])
            print(json.dumps({'challenge':a.challenge,'problem_id':a.problem,'model':model,**brief},indent=2))
        return 0 if ok else 1
    if a.challenge=='04-quantum-communications-constellations':
        from common import problem_path
        from quantum_constellations import audit_set,comparison
        c=problem_path(a.challenge,a.problem);ok=True
        for model in MODELS if a.model=='both' else (a.model,):
            try:r=audit_set(c,load_json(a.vector or c/model/'solutions.json'),workers=4)
            except ImportError as e:p.exit(2,str(e)+'\n')
            brief={k:v for k,v in r.items() if k!='members'}
            if not a.vector:brief.update(comparison(r,load_json(c/model/'metadata.json')))
            ok &= r['feasible'] and r['aggregation_matches'] and (a.vector is not None or brief['same_official_fitness'])
            print(json.dumps({'challenge':a.challenge,'problem_id':a.problem,'model':model,**brief},indent=2))
        return 0 if ok else 1
    if a.challenge=='03-mining':
        from common import problem_path
        from mine_the_belt import audit_vector as mining_audit,summary,comparison
        c=problem_path(a.challenge,a.problem);ok=True
        for model in MODELS if a.model=='both' else (a.model,):
            try:r=mining_audit(c,load_json(a.vector or c/model/'solution.json'))
            except ImportError as e:p.exit(2,str(e)+'\n')
            brief=summary(r)
            if not a.vector:brief.update(comparison(r,load_json(c/model/'metadata.json')))
            ok &= r['feasible'] and (a.vector is not None or brief['same_official_fitness'])
            print(json.dumps({'challenge':a.challenge,'problem_id':a.problem,'model':model,**brief},indent=2))
        return 0 if ok else 1
    if a.challenge=='02-trappist-tour':
        from common import problem_path
        from trappist_tour import audit_set,historical_comparison
        c=problem_path(a.challenge,a.problem);ok=True
        for model in MODELS if a.model=='both' else (a.model,):
            try:r=audit_set(c,load_json(a.vector or c/model/'solutions.json'))
            except ImportError as e:p.exit(2,str(e)+'\n')
            summary={k:v for k,v in r.items() if k!='members'}
            if not a.vector:summary.update(historical_comparison(r,load_json(c/model/'metadata.json')))
            ok &= r['feasible'] and r['aggregation_matches'] and (a.vector is not None or summary['same_official_fitness'])
            print(json.dumps({'challenge':a.challenge,'problem_id':a.problem,'model':model,**summary},indent=2))
        return 0 if ok else 1
    c=challenge_path(a.challenge,a.problem); ok=True
    for model in MODELS if a.model=='both' else (a.model,):
        x=load_json(a.vector or c/model/'solution.json'); r=audit_vector(c,x)
        if not a.vector:
            meta=load_json(c/model/'metadata.json'); r['matches_saved_official_fitness']=r['official_fitness']==meta['result']['official_fitness']; r['matches_saved_exact_min_material']=r['exact_min_material']==meta['result']['exact_min_material']; ok &= r['matches_saved_official_fitness'] and r['matches_saved_exact_min_material']
            if model=='chatgpt':
                canon=audit_vector(c,load_json(c/model/'canonical.json')); r['canonical_official_fitness']=canon['official_fitness']
        ok &= r['feasible']; print(json.dumps({'challenge':a.challenge,'problem_id':a.problem,'model':model,**r},indent=2))
    return 0 if ok else 1
if __name__=='__main__':sys.exit(main())
