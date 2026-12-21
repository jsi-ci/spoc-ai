# Large (1,051 tomatoes): approach

Same foundation as the other two: a strict Lambert solver, earliest-arrival tables, and greedy earliest-arrival timing. The tables cover only the time windows in which each region is visited (3.5 GB in total).

**Structure used.** The tomatoes form six dense clusters (low and high altitude at 0°, 90° and 180° inclination) joined by two chains of high orbits. Altitude changes need the 600 m/s exceptions. The tour is: low 0° → high 0° → chain → high 90° with a detour to low 90° → chain → high 180° → low 180°. That uses four exceptions; the fifth is placed where it helps most.

1. **Phase-sweep beam** (`src/ringbeam.py`). Inside a cluster the tomatoes sit around a ring, so the beam sweeps the ring once and may not leave anyone far behind. Unvisited tomatoes are priced with Held-Karp node potentials.
2. **Staged construction** (`src/large_stage_a.py`, `_b.py`, `_c.py`): first half, splice in the 90° low cluster, then the second half.
3. **Fast annealing** (`src/lsbig.py`). Moves are screened with a cost-to-go function (finish time as a function of the arrival time at each position), and accepted moves are re-timed exactly. About 0.4 million moves per second per core.
4. **Window re-optimisation** (`src/lns.py`): windows of 12-50 tomatoes, and occasionally 60-120 with a wide beam.
5. **Re-sweeps and chain rebuilds** (`src/solve_large.py`, `src/chain2_large.py`, `src/chain1_large.py`). A whole cluster or chain is rebuilt from a random cut many times; the best results are refined. This gave the largest gains (263.2 → 254.2 → 243.2 → 238.1 days).

**Result: 238.095718 days.** Not proven optimal; it was still improving slowly at the end, so more computing time would probably help. The opposite sweep direction (180° → 0°) was not tried, and regular flights were capped at 4.5 days in the chains and about 1 day inside clusters, so better tours may exist outside those limits.
