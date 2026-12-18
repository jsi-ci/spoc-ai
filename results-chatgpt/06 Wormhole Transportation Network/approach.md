# Wormhole Transportation Network

**Local score 273.2498964815022 · Estimated rank 1st.** On 18 December 2026 the [ESA problem leaderboard](https://optimize.esa.int/challenge/spoc-2-wormhole-transportation-network/p/wormhole-transportation-network) displayed 273.335, 273.638 and 274.129 in the first three places. The local score is 0.085104 below the displayed leader. No submission was made. This comparison concerns the public problem leaderboard. The [2023 competition](https://act.esa.int/projects/spoc-2023/) has closed.

## How the optimizer works

1. **Start with the two extreme ships.** Ships 0 and 11 begin 1.899371 time units apart. Their routes must close at least 0.899371 of that gap. I optimized their paths together, minimizing the larger variance cost. I allowed each departure node to be used once across the fleet to avoid the tenfold revisit penalty.
2. **Reduce the network.** A linear flow model prices the time gain and shared node capacity. The solver adds promising edges from the full network and adds constraints to exclude disconnected cycles. It then uses shortest walks under those prices to retain a small set of promising edges.
3. **Choose whole paths.** Branching fixes a fractional edge to zero or one and reuses the previous linear-programming basis. Each accepted pair contains two connected paths of at most 500 jumps. The edge cutoff, disjointness restriction and skipped unresolved solver branches make this a heuristic. There is no global optimality claim.
4. **Route the other ships.** I reserved the chosen nodes and used a dynamic program that tracks time, variance and visited nodes at each jump count. Ships already inside the arrival window can often use direct or very short minimum-variance paths. ESA's original Python evaluator scores every complete fleet.

## Verification

The 6,000-integer vector in `best.json` returned `[273.2498964815022, 0, 0, -0.000019073486328125]`. All 12 origins and paths pass. The arrival spread is 0.9999809265136719. Ship 0 determines the score with 346 jumps. The fleet uses 1,286 distinct departure nodes over 1,286 jumps.

The [official specification](https://optimize.esa.int/challenge/spoc-2-wormhole-transportation-network/About) defines the encoding and constraints. See `README.md` for installation, rerunning the search and replaying the CSV.

## Measured run

The clock started at 2026-12-18T18:46:58.110000Z. Initial research took 115.252 s and implementation through the first main solver launch took 130.237 s. Optimization, experiments and verification took 582.383 s through the last fitness call, beginning at 2026-12-18T18:51:03.599539Z. Work done in parallel is counted once. Packaging and delivery are timed separately in the accompanying response.

The CSV contains 25 official evaluations of 10 distinct fleets, including replays. The best was first scored at evaluation 2 after 199.308 s of optimization. A fresh default search reproduced the same vector in 175.878 s with the inputs already downloaded. HiGHS returned an unknown status on 8 branch relaxations in that run. Those branches were skipped and supplied no fleet scores.
