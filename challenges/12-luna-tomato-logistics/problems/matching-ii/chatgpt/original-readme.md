# Matching I and Matching II

Each row of the input is one candidate transfer. I maximize the total weight subject to at most one selected row for each Earth orbit, Moon orbit and destination. The official evaluator returns the negative of that weight. A more negative score is better.

## Running locally

Use Linux with Python 3.12 and a C++17 compiler available as `g++`. I used GCC 14.2.0 on x86-64. The Python controller builds the inner loops as local shared libraries. Keep the adjacent `official` folder in place. The controller creates a data-directory symlink so the unchanged ESA modules can find their text files.

Run these commands from this directory.

```bash
python -m pip install -r requirements.txt
python solve.py i --check
python solve.py ii --check
python solve.py i --recipe
python solve.py ii --recipe
```

The check commands evaluate the supplied JSON vectors with ESA's code. The Matching I recipe repeats the decisive update and three crossovers from the exploratory population. It uses only evaluations 1–5,448, before the best vector was found. The Matching II recipe starts from scratch. The field updates use native floating-point instructions and can diverge after small numerical differences across CPUs or compilers. The supplied vectors and log retain the exact results.

A new search starts with `python solve.py i --trials 50 --seed 41`. Add `--extend` to use the logged population as parents. Replace `i` with `ii` to change instances. The scripts log every new call and save the best vector under `results/` with a fresh run identifier. No command contacts the competition site.

## Optimization

1. **Reinforced max-sum.** For each transfer, each of its three vertices quotes the best competing weight after subtracting prices at the competitor's other two vertices. A single pass finds each vertex's highest and second-highest bids. The second bid gives the price to quote to the leading bidder. Damped updates limit oscillation. I gradually reward transfers with positive residual value, sometimes using smoothed fields. I sort by final residual value and greedily accept conflict-free transfers.
2. **Restricted populations.** I vary the damping, strength, perturbations and schedule length. I also repeat the search on the union of transfers selected by previous runs. This reduces the cost per iteration. Other trials softened ties, biased weights toward or away from frequently selected transfers, and fixed common parts of promising assignments.
3. **Exact two-parent crossover.** The conflicting rows drawn from two feasible parents form a bipartite graph. I retain common rows, then solve a minimum-weight vertex cover using a flow network. Its complement gives the best feasible combination within this union. The optimization uses integer thousandths to preserve the published weights.
4. **Alternating exchanges.** A bounded depth-first search removes a chosen transfer and attempts to reuse freed vertices. Endpoint prices and bounds on cumulative loss prune the search. Some experiments also used SciPy's MILP solver on the residual subproblem after fixing agreement between parents. These partial subproblems and BP fields use internal bounds and changes in weight. Every complete candidate is scored with the official Python evaluator.

For Matching I the earlier three full-graph schedules and two crossovers gave −33,565.989. I then grouped the archive by similarity and chose up to 160 high-scoring representatives differing in at least 401 bits. Six workers ran further searches, periodically resetting a penalty on disproportionately frequent selections. The best worker updated the three classes of vertex prices in sequence, with the current values immediately available to the following class. Its decisive call happened on a penalty reset. It used the union of the representatives, a bias against frequent rows and a smaller bias toward the second representative. Three exact crossovers then reduced the score from −33,565.884 to −33,567.564. The four calls are reproducible with the Matching I recipe. To repeat a longer search, use `python diversify.py rerun 32535 85 2` in this directory. The related `exchange.py` and `fuse.py` drivers test exchanges and recombination across runs.
 
Matching II uses 106 preliminary schedules to define a support, two longer searches on that support, one crossover and one exchange search. Both recipes were run locally. Neither search certifies a global optimum.

## Reading the evaluation logs

Each gzip file contains a single CSV. The global evaluation number on that problem orders all calls by completion, including parameter sweeps, repeats and verification calls. Elapsed seconds measure wall time from the first optimization run for that problem. Separate run identifiers, run-local numbers and run-local elapsed seconds identify parallel experiments. The timestamp gives UTC. A parameter such as `slow#48` means evaluation 48 of run `slow` for the same problem.

Each row contains the entire decision vector packed most-significant bit first and encoded in Base64. To replay a particular entry use `python solve.py ii --evaluation 522`. To inspect vectors in Python, use the following loop.

```python
from solve import archive
for row, decision_vector in archive("ii"):
    print(row["evaluation"], row["score"], decision_vector.sum())
```

The equivalent standalone decoder is `np.unpackbits(np.frombuffer(base64.b64decode(value), np.uint8), count=m)`, where `m` is 25000 or 92103. The final padding bit for Matching II is discarded. New run logs use a smaller intermediate format, with space-separated zero-based rows to toggle relative to the preceding vector of that run, starting from all zeros.
