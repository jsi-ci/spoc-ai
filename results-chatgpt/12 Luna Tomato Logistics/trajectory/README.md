# Trajectory Matching

The search trades payload against time. For each of 400 flights the useful load is the smaller of the post-burn cargo and the amount that the chosen Moon-to-depot route can move in the remaining days. All durations in the delivered vectors are positive. Each of the 400 Earth, lunar and destination IDs occurs exactly once.

## Constructing the transfers

1. **Start with direct flights.** Estimate departure and capture costs at periapsis, and pair the orbits using linear assignment. Solve two-impulse rendezvous by propagating from both ends and matching position and velocity. SLSQP minimizes the burns. A least-squares correction closes the remaining gap.
2. **Look for lower-energy captures.** Sample lunar periapses, orientation, energy and solar phase. Propagate backward under ESA's bicircular dynamics. Save Earth periapses and filter on time, energy and inclination. The three completed batches used 100,000, 220,000 and 220,000 initial conditions. These are trajectory fragments. None defines a complete competition solution.
3. **Fit those paths to prescribed orbits.** Fix the two inclinations and periapsis radii. Use the variational equations to differentiate the mismatch at the midpoint. Correct the two orientation angles and the energy at each end, plus both epochs. Eight variables satisfy six continuity constraints, leaving two local directions for reducing total impulse. Project the velocity-cost gradient into that null space, take a small step, correct again, and keep improvements that pass a forward orbit and impact screen. The middle impulse is zero.
4. **Account for route capacity.** There are 39 destinations whose best rate is at most 3.5 kg/day. Even at zero flight time they cannot accept more than 700 kg each. For these, optimize a short flight with at least 696 kg available. Another 34 destinations have best rates between 4 and 8 kg/day. Only lunar IDs 300–399 can give them rates above 3.5. Reserve suitable orbits for these groups and use slower transfers where the higher payload pays off. Given a fixed Earth–Moon pairing, build a 400 by 400 matrix using the best available flight for each possible destination. Solve the resulting linear assignment and evaluate the full 8,400-element vector.

These choices are heuristic. The last assignment is exact for its fixed pairing and arc library. The pairing and the entire continuous design space have no optimality certificate.

## Reproduction

From the repository root in the environment described in the main README, run the following.

```bash
python -m trajectory.run check
python -m trajectory.run warm --iterations 11
python -m trajectory.run cold --iterations 11
```

The check command rescales nothing. It passes the saved JSON decision vector to ESA's original fitness function. The warm command loads pre-polish arcs in `trajectory/warm/`, minimizes impulses, recomputes the assignments and runs ESA's evaluator. Use seven iterations for the earlier polished result. The cold command regenerates the arc libraries. It runs the stages serially, including the same 150,000-sample prefixes of the two larger batches used in the initial search. Low-order differences in propagation or SLSQP can change which branches converge. Use the saved vectors for an exact local score check. All three commands create new run directories. The optional `--directory` must point to a new directory.

## Evidence and limitations

- `results/trajectory/evaluations.csv` records complete designs in order of completed official scoring. The representation column names the exact JSON file beside it. Elapsed time starts at the first timed direct-transfer experiment. All times are in seconds. A separate arithmetic check log omits orbit and collision validation. Official scores take precedence.
- The designs named `001_direct.json` and `002_capture.json` used an incorrect assumption that rate rows were sorted by lunar ID and destination. They were scored by ESA's correct evaluator. Later designs read the rate dictionary by its explicit ID pair. The two early vectors are retained for audit only.
- Some parallel scoring processes ended before returning a result. The same saved inputs were re-run successfully with a smaller heyoka compilation cache. Incomplete calls are listed separately. Every completed score uses the unmodified evaluator, PyKEP 2.6.4 and heyoka 7.15.0. Some early single-flight diagnostics used PyKEP 3 with an argument adapter. No full score depends on the adapter.
- The written specification and Python evaluator differ on the nondimensional solar mass parameter. The software derives it from the SI constants and gives about 328900.56. The prose lists about 332946.05. All propagations use the evaluator's constants. Epochs use the evaluator's nondimensional units. Its capacity formula uses the two coast durations in days.
- `results/trajectory/designs/` retains intermediate arc diagnostics. `c1` is the first continuation pass, `p` and `q` are partitions of refinements, `fill` and `add` address difficult pairs, `rush` is the minimum-time search and `top` is local descent. Seed indices are local to the pools built in `run.py`. The 12 entries of a shooting state are argument of periapsis, node angle, inclination, radius and specific energy for Earth, then the same five quantities for the Moon, then the two epochs. Orbital units are nondimensional. Angles are in radians. A full flight row follows ESA's 21-field layout. SLSQP iterates, Newton residuals and partial arcs do not have a challenge score.
