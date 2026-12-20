# Direct transfer generator

Run these commands from the package root in the trajectory environment. Use a fresh output name to preserve the measured run.

```bash
python trajectory/pairs.py
python -m direct.solve --output direct/reproduction
```

This stage creates a fallback for every Earth–Moon pair. Each row of `direct.txt` is a 21-element transport **before destination assignment**. Its third entry is a placeholder, so the file alone is not a valid challenge vector. The downstream solver selects a unique destination for each row and checks the assembled vector with ESA's evaluator.

## Method

The departure and arrival states are constructed exactly at their respective periapses. A Hohmann-like ellipse ending at the Moon and a hyperbolic lunar approach provide initial directions. Both arcs use ESA's bicircular dynamics. The solver propagates forward from Earth and backward from the Moon to a point 0.24 nondimensional time units before arrival. SciPy SLSQP minimizes the sum of the two impulse magnitudes subject to continuity in all six state coordinates there. A least-squares Newton correction tightens the match. The mid-course impulse is zero.

The nine design variables in column `x` are the reference apogee, Earth node offset, Earth periapsis angle offset, lunar hyperbolic excess speed parameter, lunar node, lunar periapsis angle, total flight time, and two scaled rotations of the tangential velocities about the radius. The generator uses nondimensional units and radians. `Transfer.build` converts them to a row. Orbital elements are checked again after a forward coast. Full collision detection runs when the assembled vector is evaluated.

## Diagnostics

Each CSV row here describes an **individual transfer design**, separate from the complete solution evaluation log. The elapsed time is measured from that file's run start. The delta-v is in m/s. SLSQP trial points inside the nonlinear subproblem are neither assembled nor scored as competition solutions.

- `trials.csv` records 20 initial solver probes before Newton refinement, with epoch zero and the default positive branch. Its `t0` is the run's Unix start time.
- `partial.csv` records ten completed transfer checks in an interrupted run using the official single-transfer validator.
- `direct.csv` records the full run with a reused Taylor integrator and an endpoint screen. `converged` is SLSQP's status before correction. `valid` reports the screen after correction. All 400 pairs passed. Flight times range from 4.55 to 8.26 days.

## Time-limited routes

For low-throughput destinations, shortening flight time can raise the delivered amount. Run `python -m direct.fast --pairs PAIRS.txt --output direct/reproduction_fast` with integer Earth and Moon IDs, one pair per line. This variant minimizes flight time while retaining at least 696 kg before the surface transport limit, with a 1 g buffer. The flag `--kg` changes the mass floor.

A scalar solve sets the initial conic energy from the available impulse budget. Its time of flight is integrated in radius using a square-root substitution at periapsis. This gives a seed even for trajectories on hyperbolic Earth departure orbits. The first design coordinate now denotes squared speed at unit Earth distance on the reference conic, and the matching point is 0.11 normalized time units before arrival. The other coordinates and CSV conventions are unchanged. `fast_probes.csv` contains a separate smoke test on the first 50 original pairs.
