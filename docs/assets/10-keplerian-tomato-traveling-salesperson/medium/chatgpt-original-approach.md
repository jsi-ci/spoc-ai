# Keplerian Tomato Traveling Salesperson

**The local routes would place first on Medium, Large and the combined KTTSP board. Small remains behind the leader.** These are projections from ESA’s public standings on 18 December 2026. No route was submitted and no existing solution was consulted.

| Problem | Targets | Best time in days | Public leader | Estimated rank | Best evaluation | Logged evaluations |
|---|---:|---:|---:|---:|---:|---:|
| [Small](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/p/small) | 49 | 111.756014773 | 101.209 | 6–10 | 99 | 118 |
| [Medium](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/p/medium) | 181 | 146.064118716 | 146.402 | 1 | 78 | 94 |
| [Large](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/p/large) | 1,051 | 240.959267982 | 272.712 | 1 | 78 | 88 |

Four Small entries display 111.756. Their underlying precision is unavailable. Under [ESA’s scoring rules](https://github.com/esa/SpOC4#scoring-and-winner-selection), first place on Medium and Large earns 31.111 points together. Small adds 1–5 points. Inserting the local results shifts the current [combined](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/Problems) leader from 32.556 to 29.444 points. Even the low end of the projected **32.111–36.111** wins that comparison. ESA’s competition deadline was 30 June 2026. The public boards remain active. This estimate covers only KTTSP.

## How the search worked

All three instances have low-altitude groups near three inclinations and a higher band between them. The selected routes begin and end in different low groups. Four exceptional maneuvers change altitude, leaving a fifth for a shortcut. Waiting is permitted, so an earlier arrival can wait for any departure available to a later arrival at the same target.

- **Small** used subset dynamic programming with a remaining-target mask, last target and exception budget. Degree and connectivity tests removed impossible continuations. A separate 49-vertex model, wider waiting windows and finer timing grids converged to the same displayed score. SciPy refined the final two transfers.
- **Medium** searched both directions in time. A forward beam could reach a dense group quickly yet leave it at a poor angle. Searching backward from selected exits and rebuilding those orders forward reduced the best time from 152.875 to 146.064 days.
- **Large** followed orbital phase in a rotating frame, updating target positions as the mission advanced. A beam search connected the dense groups through the sparse inclination bands. Varying the group boundaries let nearby targets join a phase sweep, cutting the first 313.710-day result to 240.959 days.

Python controls the search, with C++17 kernels for propagation, Lambert transfers and beam expansion. The transfer search samples launch times and flight durations, then tightens feasible boundaries. This can miss narrow windows. None of the scores has a global optimality certificate.

## Validation and logging

ESA’s unmodified Python evaluators with PyKEP 2.6.4 returned the mission time followed by four zeros for every selected route. All permutations and bounds passed, no flights overlap, and each route has exactly five burns over 100 m/s. All stay below 600 m/s. The website and repository differ on the minimum flight time for Medium and Large. The searches enforced the stricter values of 0.01 and 0.001 days respectively. All selected routes passed both copies. ESA’s linked general event news page returned HTTP 404. The challenge, scoring rules, files and public boards were accessible.

The three CSVs contain 300 complete mission evaluations, including repeated candidates and validation replays. Each row gives the sequence number, elapsed seconds, method, score, constraints and full chromosome. Individual Lambert probes and partial routes have no whole-mission score. The archive includes the Python and C++ source, dependency specifications, official data and evaluators, individual transfer tables, exact decision vectors and a replay tool. See README.md and Sources.md in the archive.

## Measured wall time

The task clock began with the first recorded tool timestamp. The optimization clock is shared by all three problems. Parallel work is counted once. The last phase includes rerunning the packaged search commands.

| Phase | Start UTC on 18 December 2026 | Seconds |
|---|---|---:|
| Initial research | 20:23:40.768 | 96.269 |
| Initial implementation and setup | 20:25:17.037 | 149.661 |
| Optimization and further development | 20:27:46.698 | 722.130 |
| Verification, reruns and packaging | 20:39:48.827 | 296.227 |
| **Total through local package checkpoint** | **20:44:45.054 finish** | **1,264.287** |

The accompanying reply includes the final elapsed time through delivery preparation. Timings are wall-clock intervals, including concurrent research and refinement within each phase.
