#!/usr/bin/env python3
"""Verify stored solutions using byte-identical official evaluator and candidate database."""
import argparse, json, sys
from pathlib import Path
from common import CHALLENGE, MODELS, challenge_path, load_json, problem_path as get_problem_path
from delivery_scheduling import audit_vector as delivery_audit
from fitness_claims import comparison_fields

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('challenge',nargs='?',choices=[CHALLENGE,'02-trappist-tour','03-mining','04-quantum-communications-constellations','05-morphing-rovers','06-wormhole-transportation-network','07-programmable-cubes','08-interferometric-mission','09-torso-decompositions','10-keplerian-tomato-traveling-salesperson','11-luna-tomato-advertising','12-luna-tomato-logistics'],default=CHALLENGE);p.add_argument('--problem',default=None,help='Problem ID (all available problems if omitted)');p.add_argument('--model',choices=(*MODELS,'both'),default='both');p.add_argument('--vector',type=Path,help='Optional replacement vector (requires --model chatgpt or claude)');a=p.parse_args()
    if a.vector and a.model=='both':p.error('--vector requires a single model')
    def record(pid,model,r):
        nonlocal ok
        fields=comparison_fields(a.challenge,pid,model,r['official_fitness'],replacement=bool(a.vector))
        if not a.vector:
            pending = fields['independently_verified_fitness'] is None and load_json(get_problem_path(a.challenge,pid)/model/'metadata.json')['result'].get('verification_status')=='official_verification_pending'
            ok &= fields['matches_reported_fitness'] is True and (fields['matches_independently_verified_fitness'] is True or pending)
        return dict(challenge=a.challenge,problem_id=pid,model=model,**fields,**r)

    if a.challenge=='12-luna-tomato-logistics':
        from logistics import IDS,audit_vector,summary,comparison
        from common import problem_path
        if a.problem is not None and a.problem not in IDS:p.error('Choose one of: '+', '.join(IDS))
        if a.vector and a.problem is None:p.error('--vector requires --problem')
        results=[];ok=True
        for pid in (IDS if a.problem is None else (a.problem,)):
            c=problem_path(a.challenge,pid)
            for model in MODELS if a.model=='both' else (a.model,):
                x=load_json(a.vector or c/model/'solution.json')
                try:r=summary(audit_vector(c,pid,x))
                except ImportError as e:
                    p.exit(2, f'Cannot load the Logistics evaluator for {pid}: {e}. Use the matching NumPy or the pinned Linux trajectory environment described on the problem page.\n')
                if not a.vector:r.update(comparison(c,pid,r,x,model))
                ok=ok and r['feasible'] and r['arithmetic_agrees'] and (a.vector is not None or r['fitness_within_1e_8'] is not False)
                results.append(record(pid,model,r))
        print(json.dumps(results[0] if len(results)==1 else results,indent=2))
        return 0 if ok else 1
    if a.challenge=='11-luna-tomato-advertising':
        from advertising import audit_vector,summary,comparison,official
        from common import problem_path
        if a.problem not in (None,'main'):p.error('Choose main.')
        c=problem_path(a.challenge,'main');udp=official(c);results=[];ok=True
        for model in MODELS if a.model=='both' else (a.model,):
            x=load_json(a.vector or c/model/'solution.json');r=summary(audit_vector(c,x,udp))
            if not a.vector:r.update(comparison(c,r,x,model))
            ok &= r['feasible'] and r['score_agrees'] and r['mse_agrees'] and r['fleet_count_matches'] and (a.vector is not None or (r['same_official_fitness'] and r['same_mse']))
            results.append(record('main',model,r))
        print(json.dumps(results[0] if len(results)==1 else results,indent=2))
        return 0 if ok else 1
    if a.challenge=='10-keplerian-tomato-traveling-salesperson':
        from kttsp import IDS,audit_vector,summary,comparison
        from kttsp_physical import audit as physical_audit
        from common import problem_path
        if a.problem is not None and a.problem not in IDS:p.error('Choose small, medium or large.')
        if a.vector and a.problem is None:p.error('--vector requires --problem')
        ok=True;results=[]
        for pid in (a.problem,) if a.problem else IDS:
            for model in MODELS if a.model=='both' else (a.model,):
                c=problem_path(a.challenge,pid);x=load_json(a.vector or c/model/'solution.json')
                try:r=summary(audit_vector(c,x))
                except ImportError as e:p.exit(2,'Use the KTTSP PyKEP 2.6.4 Conda environment: '+str(e)+'\n')
                phys=physical_audit(c,x);phys.pop('transfers');r['physical_verification']=phys
                if not a.vector:r.update(comparison(c,r,x,model))
                results.append(record(pid,model,r))
                ok &= r['feasible'] and phys['physical_feasible'] and (a.vector is not None or r['same_official_fitness'])
        print(json.dumps(results[0] if len(results)==1 else results,indent=2))
        return 0 if ok else 1
    if a.challenge=='09-torso-decompositions':
        from torso import IDS,audit_set,comparison
        from common import problem_path
        if a.problem is not None and a.problem not in IDS:p.error('Choose small, medium or large.')
        if a.vector and a.problem is None:p.error('--vector requires --problem')
        ok=True
        for pid in (a.problem,) if a.problem else IDS:
            for model in MODELS if a.model=='both' else (a.model,):
                c=problem_path(a.challenge,pid);x=load_json(a.vector or c/model/'solutions.json');r=audit_set(c,x)
                if not a.vector:r.update(comparison(c,r,x,model))
                print(json.dumps(record(pid,model,r),indent=2))
                ok &= r['feasible'] and r['aggregation_matches'] and (a.vector is not None or (r['same_official_fitness'] and r['same_ordered_fitness_pairs']))
        return 0 if ok else 1
    if a.challenge=='08-interferometric-mission':
        from interferometric import IDS,audit_vector,comparison
        from common import problem_path
        if a.problem is not None and a.problem not in IDS:p.error('Choose tiny, dro or halo.')
        if a.vector and a.problem is None:p.error('--vector requires --problem')
        ok=True
        for pid in (a.problem,) if a.problem else IDS:
            for model in MODELS if a.model=='both' else (a.model,):
                c=problem_path(a.challenge,pid);x=load_json(a.vector or c/model/'solution.json');r=audit_vector(c,x)
                if not a.vector:r.update(comparison(c,r,x,model))
                print(json.dumps(record(pid,model,r),indent=2))
                ok &= r['feasible'] and r['aggregation_matches'] and (a.vector is not None or (r['same_official_fitness'] and r['same_grid']))
        return 0 if ok else 1
    if a.challenge=='07-programmable-cubes':
        from programmable_cubes import NAMES,audit_vector,comparison
        from common import problem_path
        if a.problem is not None and a.problem not in NAMES:p.error('Choose iss, jwst or enterprise.')
        if a.vector and a.problem is None:p.error('--vector requires --problem')
        ok=True
        for pid in (a.problem,) if a.problem else NAMES:
            for model in MODELS if a.model=='both' else (a.model,):
                c=problem_path(a.challenge,pid);r=audit_vector(c,load_json(a.vector or c/model/'solution.json'))
                if not a.vector:r.update(comparison(c,r,model))
                print(json.dumps(record(pid,model,r),indent=2))
                ok &= r['feasible'] and r['aggregation_matches'] and (a.vector is not None or r['same_official_fitness'])
        return 0 if ok else 1
    a.problem=a.problem or 'main'
    if a.problem!='main':p.error('Choose main for this challenge.')
    if a.challenge=='06-wormhole-transportation-network':
        from wormhole import audit_vector
        from wormhole_execute import comparison
        from common import problem_path
        c=problem_path(a.challenge,a.problem);ok=True
        for model in MODELS if a.model=='both' else (a.model,):
            r=audit_vector(c,load_json(a.vector or c/model/'solution.json'))
            if not a.vector:r.update(comparison(c,r,model))
            print(json.dumps(record(a.problem,model,r),indent=2))
            ok=ok and r['feasible'] and (a.vector is not None or r['same_official_fitness'])
        return 0 if ok else 1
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
            print(json.dumps(record(a.problem,model,brief),indent=2))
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
            print(json.dumps(record(a.problem,model,brief),indent=2))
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
            print(json.dumps(record(a.problem,model,brief),indent=2))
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
            print(json.dumps(record(a.problem,model,summary),indent=2))
        return 0 if ok else 1
    c=challenge_path(a.challenge,a.problem); ok=True
    for model in MODELS if a.model=='both' else (a.model,):
        x=load_json(a.vector or c/model/'solution.json'); r=delivery_audit(c,x)
        if not a.vector:
            meta=load_json(c/model/'metadata.json'); r['matches_saved_official_fitness']=r['official_fitness']==meta['result']['official_fitness']; r['matches_saved_exact_min_material']=r['exact_min_material']==meta['result']['exact_min_material']; ok &= r['matches_saved_official_fitness'] and r['matches_saved_exact_min_material']
            if model=='chatgpt':
                canon=delivery_audit(c,load_json(c/model/'canonical.json')); r['canonical_official_fitness']=canon['official_fitness']
        ok &= r['feasible']; print(json.dumps(record(a.problem,model,r),indent=2))
    return 0 if ok else 1
if __name__=='__main__':sys.exit(main())
