# Experiment record

The archived CSV combines concurrent processes. Row numbers are assigned under a file lock at scoring time, so interleaving can vary. Every row includes the exact proposed route. To repeat an exploratory branch, use the historical input file where shown. Run these optional commands from the archive root. The full exploration needs extra disk space for the raw transfer lists.

## Graph sweeps

```bash
python edges.py
python shrink.py
python initial.py
python sweep.py
python reduce_arcs.py --limits 18 25 21 --slack 0.1 --output wide.bin
python sweep.py --net wide.bin --seed 100 --runs 66 --jobs 6 --nout 4
python reverse.py wide.bin rev.bin
python sweep.py --net rev.bin --seed 200 --mode 1 --runs 50 --jobs 6 --nout 4
python dense.py --jobs 7
python reverse.py dense.bin dense_rev.bin
python sweep.py --net dense.bin --seed 300 --runs 42 --jobs 6 --nout 6
python join.py
python dense.py --jobs 6 --limits 20 27.5 22 --mass .29 --minfuel .16 --price .00415 --output large.bin
python reverse.py large.bin large_rev.bin
```

The initial graph and the wider graph used even flight durations. The denser variants selected a low-cost whole-day duration for each viable destination and departure. The bidirectional join experiment grew routes from each end to a random meeting date. One of its 32 parameter settings returned no terminal candidate.

## Local search

These commands read parent IDs from the saved CSV. Each method seeds its generator by adding the source evaluation number to its seed argument. The selected-branch driver instead preserves the same generator seeds across new evaluation numbers.

```bash
python reroute.py --source evaluations.csv --ids 782 --rounds 4 --width 60 --depth 9 --attempts 120 --budget 48
python reroute.py --source evaluations.csv --ids 1563 1606 1782 --rounds 8 --width 150 --depth 12 --attempts 150 --budget 64
python reroute.py --source evaluations.csv --ids 2079 3383 3660 --seed 1119 --width 180 --depth 14 --budget 64 --rounds 7
python paired.py --source evaluations.csv --ids 2778 2204 --rounds 4
python reroute.py --source evaluations.csv --ids 5730 --seed 452 --width 150 --depth 12 --budget 80 --rounds 4
python paired.py --source evaluations.csv --ids 5730 --seed 44 --width 100 --depth 10 --rounds 5
python reroute.py --source evaluations.csv --ids 6493 6080 --net large.bin --back large_rev.bin --seed 9711 --width 180 --depth 12 --budget 95 --attempts 180 --rounds 6
python paired.py --source evaluations.csv --ids 7598 6261 --net large.bin --back large_rev.bin --seed 2376 --width 180 --depth 12 --budget 140 --attempts 220 --rounds 6
python reroute.py --source evaluations.csv --ids 9523 --net large.bin --back large_rev.bin --seed 4211 --width 180 --depth 12 --budget 80 --attempts 150 --rounds 4
python paired.py --source evaluations.csv --ids 9523 --net large.bin --back large_rev.bin --seed 852 --width 130 --depth 10 --budget 110 --attempts 175 --rounds 4
```

The log also contains a quick reproduction, a full reproduction and final verification. The graph arrays were reused. The winning branch progressed through evaluations 1606, 2558, 2562, 2651, 2778, 5878, 6080, 7445, 7529, 7598, 9431 and 9523.
