# TRAPPIST Tour

The saved set scored **−5,906,932.478** using ESA’s original Python evaluator. It would rank **first** against the 20 entries visible on the [public leaderboard](https://optimize.esa.int/challenge/spoc-trappist-tour/p/trappist-tour) on 18 December 2026. The leading score was −5,870,436.818. The difference is 36,495.660 points, or 0.622% more dominated area. Nothing was submitted.

## How the search works

1. **Start with a fast capture.** I fixed the first two encounters to b and c. Their high orbital speeds make gravity assists effective at shortening the return orbit. I sampled an entry speed, arrival angle and orbital tilt at b, then propagated the incoming hyperbola backward to the 10 AU starting sphere.
2. **Spend fuel early.** The search divides the fuel budget between faster entry and braking near the first stellar periapsis, where the spacecraft is moving fastest. It delays braking when required by the minimum maneuver time. Subsequent legs target zero additional burn.
3. **Match encounters directly.** A Python search calls a C++17 routine for the orbital calculations. It varies outgoing energy and the velocity component perpendicular to the flyby plane until arrival time and latitude match the next planet. A beam search retains promising partial routes, testing both inward and outward crossings. SciPy SLSQP then reduces fuel on selected routes while keeping the same encounter cycles.
4. **Select the set.** Every complete candidate goes through ESA’s `udp.fitness`. After filtering, an exact two-dimensional dynamic program selects up to 100 tours maximizing area relative to (2,500 m/s, 4,000 days). ESA’s `combine_scores` returns the negative of that area. The discrete selection is exact for the candidates found. The trajectory search is heuristic.

## Checks and records

All 100 saved vectors passed the bounds, permutation and stellar-distance checks after reloading the JSON. They use 27 visit orders. The fastest takes 1,512.002 days at 2,478.124 m/s. The least fuel-intensive takes 1,803.665 days at about 0.000002 m/s. An independent sum of nonoverlapping rectangles agreed with ESA’s combined score.

The log contains **192,718** official evaluations, including 484 pilot replays and 100 final checks. Each row gives the elapsed seconds since the first search started, the complete 34-number vector, both objectives, both constraint residuals and the one-tour score. Partial paths and failed equation solves produce no complete candidate. The milestones file gives cumulative set scores. The last row uses the reloaded JSON.

Sources include the [challenge description](https://optimize.esa.int/challenge/spoc-trappist-tour/About), [dependencies](https://optimize.esa.int/challenge/spoc-trappist-tour/Dependencies), [official evaluator](https://api.optimize.esa.int/media/problems/spoc-trappist-tour-trappist-tour-1679042673855.py) and [SpOC rules](https://act.esa.int/projects/gecco-2022-competition/). The 2022 contest has ended. The estimate concerns the continuing public leaderboard.
