# Matching I (`matching-i`): approach

**Instance:** 25,000 weighted triples over 3 × 5,000 nodes. Every node is in exactly 5 triples. A solution picks node-disjoint triples to maximise total weight. This is weighted 3-dimensional matching, which is NP-hard.

**Result:** official fitness **−33,567.564**. That is identical to the current top score on the leaderboard (anonymous1561, −33,567.564).

## What did not work well enough
- The LP relaxation (PDLP, 3 s) gives a bound of 34,120.6. Odd-set (blossom-type) cutting planes only lowered it to 34,110. The integrality gap is about 550, so exact MIP on the full problem is hopeless; HiGHS made no progress in 7 minutes.
- Single-move annealing, compound-move annealing, MIP-based large-neighbourhood search (exact sub-problems of up to 13,000 free triples), parallel tempering, partition crossover and backbone memetics all plateaued between 33,520 and 33,541. The landscape is glassy: two good solutions differ by about 1,300 triples in one giant component, and the exact optimum of the region between them is just the better parent.
- A tree-block Gibbs sampler (a random spanning hyperforest is resampled exactly by dynamic programming) was the best annealer, reaching 33,537 after polishing.

## What worked: reinforced belief propagation (BP)
1. **Reinforced sum-product BP** on the factor graph (triples are variables, nodes are "at most one" constraints), with leave-one-out sums computed exactly by prefix/suffix accumulation. A reinforcement field `F_t = w_t + (1-(1-r)^k) H_t`, with r = 1e-5, slowly forces convergence to a configuration. The temperature ramps from 0.3 to 0.8 during the first half of reinforcement, and a small weight noise (0.02) diversifies runs. The final assignment is decoded greedily by marginal field. The kernel is AVX-512, with nodes grouped by degree and gathers for the triple side: about 10 s per run, mean 33,556, best single run 33,566.66.
2. **Backbone evolution.** For several parents, fix the triples they all share, re-run BP on the rest, polish with partition-crossover annealing, then recombine exactly with a parent (HiGHS on the union of both solutions).
3. **Incumbent-biased BP (the decisive step).** Add a tiny bonus ε (0.004–0.015) to the triples of an elite solution, add noise, re-solve globally with BP, then recombine exactly with up to 4 elites. With ε ≥ 0.02 BP returns the incumbent unchanged; with ε around 0.01 it lands in neighbouring deep valleys. This found 33,567.322, then 33,567.564, independently in two processes.

**Important detail:** do *not* filter triples by LP reduced cost for BP. A cut at −1.0 cost 30 units of quality compared with using all triples.

## Reproduce
`python solve_matching.py --problem i --seconds 1800` (needs numpy, scipy, highspy, ortools, and g++ with AVX-512 + libmvec). A 220-second run from scratch reached 33,561.27 in testing. The submitted solution came from about 45 minutes of the same stages, run as development scripts on 2 cores.
