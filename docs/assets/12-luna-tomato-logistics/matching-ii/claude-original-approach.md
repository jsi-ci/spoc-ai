# Matching II (`matching-ii`): approach

**Instance:** 92,103 weighted triples over 3 × 10,000 nodes. Node degrees vary from 1 to 22. Same weighted 3-D matching problem as Matching I.

**Result:** official fitness **−73,865.754**. The current leader is at −73,805.59 (anonymous1561), so this is 60.2 better and would rank 1st.

## Method
The same pipeline as Matching I (see MATCHING_I.md), with temperature parameters tuned for this instance:
- **LP relaxation** (PDLP, 15 s): bound 75,360.0. Used for diagnostics only; BP works best on all triples.
- **Reinforced BP** (AVX-512): sum-product with exact leave-one-out sums, reinforcement rate 1e-5, temperature ramp 0.6 → 1.0, noise 0.02. About 35–45 s per run on the full triple set, mean ≈ 73,838, best 73,850.04. With the LP reduced-cost filter (cut −2.5) runs were faster but worse (≈ 73,815).
- **Backbone evolution** (shared parent triples fixed, BP on the core, partition-crossover polish, exact union-MIP with a parent): 73,827.47 on the filtered set.
- **Incumbent-biased BP** (ε = 0.004–0.015 on an elite's triples, noise 0.05–0.2, union-MIP recombination with elites): 73,850.04 → 73,865.54 → **73,865.754**.

Earlier methods for comparison: compound-move annealing reached 73,442 in 100 s, and the tree-block Gibbs sampler 73,551 in 500 s. BP was the step change: 73,773 after 34 s on its very first trial.

## Reproduce
`python solve_matching.py --problem ii --seconds 1800`. In testing, a 107-second run from scratch with the earlier filtered setting already reached 73,807.39, above the current leader.
