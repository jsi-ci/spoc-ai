# Luna Tomato Logistics · local results

**Estimated first overall on the Luna Tomato Logistics leaderboard.** The locally verified scores beat two public leaders and equal the third. The public snapshot is from 18 December 2026 at 22:05:40 UTC. No entry was submitted. These are comparisons with the live boards, not official competition placements.

| Problem | Local score | Public best | Advantage in delivered weight | Estimated position | Current entrants |
| --- | ---: | ---: | ---: | --- | ---: |
| [Matching I](https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/p/matching-i) | −33,567.564 | −33,567.564 | 0.000 | Tied for first on score | 18 |
| [Matching II](https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/p/matching-ii) | −73,815.847 | −73,805.590 | 10.257 | First | 16 |
| [Trajectory Matching](https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/p/trajectory-matching) | −526,064.320449 | −522,821.534733 | 3,242.785716 kg | First | 12 |

ESA minimizes negative delivered weight. Matching I equals the public best even before rounding. I could not verify how the live server would order a new exact tie. For a conservative estimate I placed it second, after the existing entry. This gives **36.777778 points** from 9 + 10 + 160/9, ahead of the current combined leader's 36.000000. Recomputing all positions after insertion puts that entrant at 33.222222. First position in the tie would give 37.777778 points. The rank estimate covers [Luna Tomato Logistics](https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/About) only. ESA's [competition rules](https://github.com/esa/SpOC4#timeline) distinguish the June 30 contest cutoff from the continuing public leaderboards.

## What worked

- **Matching I.** A Python search controller and C++ kernels estimate the value of each competing transfer. Penalizing recently repeated choices and updating each vertex class in turn produced a new candidate. Three exact minimum-cut recombinations with earlier candidates closed the remaining gap. The compact replay uses the search population preceding the winning evaluation.
- **Matching II.** Pool the selected edges from 106 exploratory searches, rerun message passing on that restricted set, recombine two parents by minimum cut and improve by alternating exchanges. The compact replay reproduced this score from scratch.
- **Trajectory Matching.** Integrate backward from lunar periapses, fit promising paths to real orbit pairs and minimize the impulses while preserving continuity. Use short flights for bottleneck destinations. Solve a linear assignment using each candidate's delivered mass after rate caps. The final plan uses 400 distinct triples, including 325 flights lasting over 15 days. Longer flights save propellant when the destination can still receive the full payload. ESA's original Python code validated every transfer in the final plan.

## Evaluation record

| Problem | Completed fitness calls | First best call | Selected transfers | Elapsed from first run to last score |
| --- | ---: | ---: | ---: | ---: |
| Matching I | 7,155 | 5,895 | 4,483 | 1,247.653 s |
| Matching II | 633 | 522 | 9,184 | 702.643 s |
| Trajectory Matching | 6 | 6 | 400 | 1,030.861 s |

The three CSV journals cover all **7,794 completed official fitness calls**, including duplicate results. Each row has an evaluation number, elapsed time, exact representation or path, and score. Matching vectors are packed into Base64. Trajectory vectors are stored as named JSON files. The archive also preserves arithmetic-only checks, interrupted attempts and individual transfer diagnostics separately. Three interrupted scoring attempts returned no score. Both affected inputs were successfully rescored. The first two trajectory designs used the wrong order for delivery rates during construction. Their original ESA scores remain in the journal. All subsequent designs used explicit route IDs. No mathematical bound establishes global optimality.

## Measured wall time

The timer started with the first clock reading at 21:41:35.172 UTC. The final official evaluation finished at 22:04:57.238 UTC. The intervals below partition wall time. Research, implementation and experiments continued in parallel after the first run started, so the per-problem durations above overlap.

| Interval | Seconds |
| --- | ---: |
| Initial research through retrieval of all evaluator and input files | 68.477 |
| Setup and initial implementation through the first optimization start | 85.936 |
| Optimization and verification through the last official score | 1,247.653 |
| Through last score | 1,402.066 |

The accompanying delivery message gives the total through packaging and file verification. Detailed timestamps are in `timing.json`. The [official problem description and inputs](https://github.com/esa/SpOC4/tree/main/Challenge%201%20Luna%20Tomato%20Logistics), the three ESA evaluator downloads and the read-only public score metadata were used. All five input files matched the GitHub copies byte for byte. The code used the evaluator's constants where the prose differed. No competitor solutions, implementations or published solution descriptions were consulted.
