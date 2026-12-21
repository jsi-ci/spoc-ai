# Medium (181 tomatoes): approach

Same foundation as Small: a strict Lambert solver, earliest-arrival tables, and greedy earliest-arrival timing, which is optimal for a fixed order. The order is too large to enumerate, so it is searched in three layers.

1. **Wide beam search** (`src/bigbeam.py`, up to 300,000 partial tours per step). It sweeps the inclinations from 0° to 180°, visits each low-altitude cluster in one go, and never lets an unvisited tomato fall out of reach behind the front. Unvisited tomatoes are priced by how hard they are to reach. Settings and noise are randomised for every run.
2. **Simulated annealing** (`src/lsearch.py`) from each beam result: segment moves, reversals, swaps and block exchanges chosen from near neighbours. Every order is timed exactly on the tables, and spare exceptions are placed optimally.
3. **Window re-optimisation** (`src/lns.py`). Windows of 15-55 consecutive tomatoes are re-ordered by a small beam search. Complete windows are ranked by their effect on the final finish time through a "cost-to-go" function of the untouched tail.

The best orders are rescheduled exactly and scored with the official evaluator.

**Result: 144.705559 days.** Several different starting tours converged to this value, also after regular flights were extended from 5 to 12 days. That makes it a strong local optimum, but it is not proven optimal.
