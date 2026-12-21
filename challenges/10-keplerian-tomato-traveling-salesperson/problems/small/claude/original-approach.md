# Small (49 tomatoes): approach

**Idea.** Waiting at a tomato is free, so arriving earlier can never hurt. For a fixed visiting order, the best schedule is therefore "always take the earliest possible arrival". The problem reduces to choosing the order and which five legs use the 600 m/s exception.

1. **Transfer solver** (`src/kernel.py`). Vectorised Lambert solver (Izzo's method). A root counts only if it satisfies the flight-time equation, so every accepted transfer is a real trajectory.
2. **Earliest-arrival tables** (`src/build_small.py`, `src/tables.py`). For every usable pair and every departure time (0.01 d grid for high orbits, 0.0025 d for low ones): the earliest arrival with ΔV ≤ 100 m/s, and separately ≤ 600 m/s. Regular flights are searched up to the evaluator's 20-revolution limit (38 days on high orbits, 4.6 days on low ones).
3. **Exhaustive label search** (`src/solve_small.py`, `src/beam.py`). Labels are (visited set, last tomato, exceptions used) with the earliest time. Keeping only the earliest time per label loses nothing. A label is discarded only if the remaining tomatoes would need more exceptions than are left, or if it is already past day 120. The beam limit was never reached, so nothing else was dropped.
4. **Exact polish** (`src/common.py`). The winning order is rescheduled with continuous times to about 1e-11 d and scored by the official evaluator.

**Result: 111.756015 days.** No label was dropped, so this is the optimum for real transfers at the table resolution. Two checks support it: adding multi-revolution exception flights did not change it, and neither did treating every window edge optimistically. Four leaderboard entries show the same 111.756.

**A correction along the way.** My first tables capped regular flights at 6 days, which gave 114.915 and looked just as "exhaustive". A late check with longer flights exposed the error. The cap, not the search, was the limit.

**Why five entries are still lower (101.2-110.9).** The official evaluator accepts some transfers that do not reach their target (see `evidence/false_transfer_demo.py`), and long, slow hops like the ones in this instance gain most from them. That would explain scores below the real-transfer optimum, but I have not seen those solutions and cannot confirm it.
