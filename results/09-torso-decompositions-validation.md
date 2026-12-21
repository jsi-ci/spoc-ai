# Torso Decompositions — validation

All three of Claude's original evaluator files, corresponding graph files and licence are byte-identical to the shared copies already verified for ChatGPT. All 112 delivered decision vectors (56 per model), their ordered objective pairs and official negative hypervolume were independently evaluated. All are feasible.

| Problem | Public best (December 18) | ChatGPT | Claude | Claude fresh clean-copy trial |
|---|---:|---:|---:|---:|
| Small | -1,829,919 | -1,829,923 | -1,829,923 | -1,829,923 |
| Medium | -1,745,122 | -1,755,492 | -1,753,548 | -1,740,365 |
| Large | -5,493,062 | -5,503,437 | -5,501,442 | -5,494,989 |

All 16 Small objective pairs coincide, with no identical decision vectors between models. The Small result is not proven optimal.

## Original evaluation history

An independent rank-coordinate bitset elimination implementation and a dynamic program for selecting up to 20 points reproduced all 292 recorded order profiles and scores (185 distinct orders), all per-lineage archive transitions, and final archive threshold and order arrays. The logs report 24,212,212,853 forward rotations, plus 6,988 re-rooting candidates counted but not individually logged. These counts do not represent fully stored candidate vectors or original ESA fitness calls.

## Fresh execution

The unchanged delivered Claude program ran from fresh official data with no archived optimized orders. On each problem, the original 60-second clean-copy trial returned the same four vertex orders and single-order/lineage archive scores as the first four lineage-2 records. Small reproduced all 16 historical winning decision vectors. Medium and Large returned their original clean-copy trial scores, not the final campaign's scores. The driver checks the wall-clock budget between fixed-iteration batches; it may overrun 60 seconds. Full 3,600-second final-driver runs remain pending. The historical Medium/Large campaigns used earlier source versions, unrecorded starting trees, rounded settings and concurrent updates; exact reconstruction is not established.

The original retrospective reports Python 3.13 and newer dependencies than the tested pinned Python 3.12 environment. The exact clean-copy match was obtained in the latter. Original source was not modified.

Run report and row comparison evidence: `results/reproductions/09-torso-decompositions/<problem>/claude/`.
