# spoc-ai

**Results of LLMs on the Space Optimization Competition challenges by ESA**

Summary of the 12 ESA challenge results preserved in this repository. Scores and rank estimates use public leaderboard snapshots from **18 December 2026**. No solution was submitted to ESA. Rankings are unofficial estimates, and the public boards may since have changed.

Scores below are the local results reported by the challenge evaluators. Lower is better unless the row describes leaderboard points. “Public best” is the best score shown in the cited snapshot. Reports linked in the first column describe the method, validation, and source data.

## Scores and estimated rankings

| Challenge / problem | Local result | Public best | Estimated placement |
|---|---:|---:|---|
| [Delivery Scheduling](<results-chatgpt/01 Delivery Scheduling/approach.md>) | −9.593937873840332 | −9.593932151794434 | 1st of 20 |
| [TRAPPIST Tour](<results-chatgpt/02 Trappist Tour/approach.md>) | −5,906,932.47783245 (100-tour set) | −5,870,436.818 | 1st of 20 |
| [Mine the Belt](<results-chatgpt/03 Mining/approach.md>) | −11.046300325581022 | −10.82479917043413 | 1st of 34 |
| [Quantum Communications Constellations](<results-chatgpt/04 Quantum Communications Constellations/approach.md>) | −6,484.75753784174 (100-design set) | −6,466.645 | Estimated 1st |
| [Morphing Rovers](<results-chatgpt/05 Morphing Rovers/approach.md>) | 1.364320993423462; all 30 missions recovered | 1.8563424348831177 | 1st of 19 |
| [Wormhole Transportation Network](<results-chatgpt/06 Wormhole Transportation Network/approach.md>) | 273.2498964815022 | 273.335 | Estimated 1st |
| [Programmable Cubes — ISS](<results-chatgpt/07 Programmable Cubes/Approach.md>) | −0.992452087008; 148/148 cubes | −0.991190476190 | 1st of 8 |
| [Programmable Cubes — JWST](<results-chatgpt/07 Programmable Cubes/Approach.md>) | −0.990902740741; 643/643 cubes | −0.981553044444 | 1st of 8 |
| [Programmable Cubes — Enterprise](<results-chatgpt/07 Programmable Cubes/Approach.md>) | −0.994376338028; 1,472/1,472 cubes | −0.986096338028 | 1st of 8 |
| [Programmable Cubes — combined](<results-chatgpt/07 Programmable Cubes/Approach.md>) | **41.1111 points** | 36.0000 points | Projected 1st overall |
| [Interferometric Mission — Tiny DRO](<results-chatgpt/08 Interferometric Mission/Interferometric-Mission.md>) | −0.14285714285714285 | −0.14285714285714285 | Tied best score; likely 8th by tie order |
| [Interferometric Mission — Large DRO](<results-chatgpt/08 Interferometric Mission/Interferometric-Mission.md>) | −1.9851279000594886 | −1.9232599643069601 | 1st |
| [Interferometric Mission — Large HALO](<results-chatgpt/08 Interferometric Mission/Interferometric-Mission.md>) | −1.7209994051160025 | −1.5960737656157051 | 1st |
| [Interferometric Mission — combined](<results-chatgpt/08 Interferometric Mission/Interferometric-Mission.md>) | **34.1111 points** | 33.4444 points for next entrant after insertion | Projected 1st |
| [Torso Decompositions — Small](<results-chatgpt/09 Torso Decompositions/Approach.md>) | −1,829,923; 16 vectors | −1,829,919 | 1st of 15 |
| [Torso Decompositions — Medium](<results-chatgpt/09 Torso Decompositions/Approach.md>) | −1,755,492; 20 vectors | −1,745,122 | 1st of 11 |
| [Torso Decompositions — Large](<results-chatgpt/09 Torso Decompositions/Approach.md>) | −5,503,437; 20 vectors | −5,493,062 | 1st of 12 |
| [Torso Decompositions — combined](<results-chatgpt/09 Torso Decompositions/Approach.md>) | **41.1111 points** | 38.4444 points | Projected 1st |
| [Keplerian Tomato TSP — Small](<results-chatgpt/10 Keplerian Tomato Traveling Salesperson/Results.md>) | 111.756014773 days | 101.209 days | 6th–10th |
| [Keplerian Tomato TSP — Medium](<results-chatgpt/10 Keplerian Tomato Traveling Salesperson/Results.md>) | 146.064118716 days | 146.402 days | 1st |
| [Keplerian Tomato TSP — Large](<results-chatgpt/10 Keplerian Tomato Traveling Salesperson/Results.md>) | 240.959267982 days | 272.712 days | 1st |
| [Keplerian Tomato TSP — combined](<results-chatgpt/10 Keplerian Tomato Traveling Salesperson/Results.md>) | **32.1111–36.1111 points** | 32.5556 points before insertion | Projected 1st after reranking |
| [Luna Tomato Advertising](<results-chatgpt/11 Luna Tomato Advertising/Approach.md>) | 28 spacecraft; MSE 0.0492619926333055 | 28 spacecraft | Tied best score |
| [Luna Tomato Logistics — Matching I](<results-chatgpt/12 Luna Tomato Logistics/REPORT.md>) | −33,567.564 | −33,567.564 | Tied best score; conservatively placed 2nd |
| [Luna Tomato Logistics — Matching II](<results-chatgpt/12 Luna Tomato Logistics/REPORT.md>) | −73,815.847 | −73,805.590 | 1st of 16 |
| [Luna Tomato Logistics — Trajectory Matching](<results-chatgpt/12 Luna Tomato Logistics/REPORT.md>) | −526,064.320449 | −522,821.534733 | 1st of 12 |
| [Luna Tomato Logistics — combined](<results-chatgpt/12 Luna Tomato Logistics/REPORT.md>) | **36.7778 points** | 36.0000 points | Projected 1st |

For Luna Tomato Advertising, the public board is a tie-breaker scored by spacecraft count; the local MSE is the secondary quality measure. For Interferometric Mission Tiny DRO, the score ties seven existing entries; the projected row assumes the new tie is placed after them. For Luna Tomato Logistics Matching I, the combined estimate conservatively assumes the same tie order. The per-challenge reports explain these assumptions and the relevant scoring rules.

## Measured wall-clock times

All figures are measured seconds from the challenge records, rounded to the nearest millisecond. Phase columns are research/setup, initial implementation, and optimization/search. “Other” is additional recorded validation, replay, or packaging work. The last column is the latest milestone with a measured elapsed time—not necessarily completion of the final response or delivery.

| Challenge | Research / setup | Implementation | Optimization / search | Other measured work | Elapsed to latest recorded milestone |
|---|---:|---:|---:|---|---:|
| Delivery Scheduling | 106.859 | 102.965 | 993.280 | Final replay and packaging not timed in the preserved report | 1,203.103 s; search stopped |
| TRAPPIST Tour | 249.709 | 165.672 | 442.168 | 46.717 s replay, verification, and CSV assembly | 904.266 s; initial CSV assembly |
| Mine the Belt | 112.926 | 255.719 | 538.071 | Optimization interval includes the completed transfer audit | 906.716 s; transfer audit |
| Quantum Communications Constellations | 141.716 | 108.857 | 506.165 | 32.679 s selection/validation + 66.069 s packaging/replay | 855.486 s; packaged replay |
| Morphing Rovers | 144.719 | 42.092 | 634.946 | Full replay finished after 938.804 s from the first clock; later delivery not timed | 938.804 s; last replay |
| Wormhole Transportation Network | 115.252 | 130.237 | 582.383 | Optimization interval includes experiments and verification | 827.872 s; last fitness call |
| Programmable Cubes | 164.928 | 95.375 | 439.776 | Subsequent delivery time not recorded | 700.079 s; last search evaluation |
| Interferometric Mission | 148.389 | 407.798 | 106.159 | 95.624 s official replay; 63.297 s clean reproduction (separate, partly overlapping work) | 662.346 s; original search ended |
| Torso Decompositions | 248.782 | 41.955 | 494.140 | 265.924 s final verification, packaging, replay, and audit/documentation | 1,050.801 s; documentation complete |
| Keplerian Tomato TSP | 96.269 | 149.661 | 722.130 | 296.227 s verification, reruns, and packaging | 1,264.287 s; package checkpoint |
| Luna Tomato Advertising | 153.673 | 219.557 | 901.648 | Delivery time not recorded | 1,274.878 s; last official score |
| Luna Tomato Logistics | 68.477 | 85.936 | 1,247.653 | Optimization interval includes verification; delivery time not recorded | 1,402.066 s; last official evaluation |

These are not a uniform set of end-to-end “task-to-delivery” totals: several original records explicitly leave final packaging or delivery time to an accompanying response, and that response timing is not preserved here. Where verification/replay overlapped search work, it is identified separately and must not be added to the elapsed total. Challenge-specific timing records give timestamps and phase definitions.

Some recorded best-discovery times, where available: Delivery Scheduling evaluation 145 at 895.239 s into optimization; Mine the Belt evaluation 9,523 at 456.117 s; Wormhole evaluation 2 at 199.308 s; Programmable Cubes best evaluations at 360.633 s (ISS), 366.044 s (JWST), and 410.535 s (Enterprise).

## Curation

This repository keeps the final optimizer code, final vectors, run instructions, score/rank/time evidence, and runtime inputs or seeds needed by the retained workflows. Historical evaluation logs and most exploratory outputs were intentionally omitted, so optional replay or audit commands described in individual READMEs may need files not included here.
