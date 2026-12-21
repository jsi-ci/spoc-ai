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

See the [study-wide reproduction assessment](../docs/reproduce/index.html#status) for the status of independently repeated algorithms. Detailed run outputs remain local.
