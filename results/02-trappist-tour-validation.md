# Trappist Tour validation

## Original sets

Independently evaluated all 200 trajectories under ESA's byte-identical evaluator (SHA-256 `8a94c049e709c5b59d98062feeeb08f4ceab25ce026561161b508fb28a2c0f7e`) using the original pinned Linux x86-64 PyKEP 2.6.4 binary, PyGMO 2.20.0 and NumPy 2.3.5. Both sets have 100 feasible, nondominated trajectories. The independently calculated negative hypervolume agrees with the evaluator to within 1e-6.

| Model | Verified original fitness | Final capped log fitness |
|---|---:|---:|
| ChatGPT | -5906932.477832450 | -5906932.477832775 |
| Claude | -5907097.769045892 | -5907097.769045893 |

Per-tour Δv and times agree with the original objective tables (maximum absolute Δv difference 0 for ChatGPT, 1.82e-12 m/s for Claude). All 100 saved vectors for each model occur in the corresponding evaluation history. The full logs were SHA-256 checked, parsed and audited. See the log audit JSON.

## New delivered-program quick executions

Both original source-only staged pipelines were executed on Linux x86-64 with no historical optimized file inputs. Full runs have not been tested.

| Model | Mode | Worker limit | Wall time (s) | New independently evaluated fitness | Feasible tours |
|---|---|---:|---:|---:|---:|
| ChatGPT | original --quick (pilot and wide) | 8 | 20.09 | -5892076.9126055725 | 100 |
| Claude | original --smoke (two focus windows and short refinements) | 2 | 158.80 | -2964041.9035641784 | 100 |

ChatGPT's quick run logs contain exactly the historical 484 pilot and 72,756 wide calls, and its score matches the original wide milestone (-5892076.9126125425) within 0.001. The 100 verification calls are additional. Claude's smoke program intentionally covers only two arrival windows, so the resulting set does not cover the historical full-run front. Its export produced 5,319 logged calls.

The quick-run reports were both checked using `tools/verify_run.py`, including source and evaluator hashes, recomputed fitness and feasibility. See `results/reproductions/02-trappist-tour/main/`. Quick runs are functional checks, not complete historical replication.

## Additional log checks and historical reconstruction

The separately supplied [Claude retrospective](../challenges/02-trappist-tour/problems/main/claude/explanations.md) distinguishes historical development sweeps from the delivered program and identifies missing seeds, job lists, early source revisions and intermediate tour archives. It also reports unlogged kernel-validation, standalone verification, export and smoke-test calls. The official-call log therefore is not an exhaustive accounting, and internal fast-kernel calls were not counted.

The full original logs were re-audited with exact numeric vector deduplication and exact 100-point hypervolume subset selection on every changing nondominated archive near the leaderboard threshold.

| Measure | ChatGPT | Claude |
|---|---:|---:|
| Distinct vectors | 192,094 | 120,104 |
| Repeated vector rows | 624 | 31,816 |
| Feasible rows outside the reference point | 0 | 9,560 |
| First leaderboard crossing (evaluation, capped) | 489 | 10,601 |
| Elapsed optimization clock at crossing (s) | 8.705563 | 984.533 |
| Capped score at crossing | -5870750.987578481 | -5870900.165500879 |

Claude's uncapped score at evaluation 10,601 is -5870901.698074741, so both versions cross the benchmark at that evaluation. The first recorded appearances of the 100 delivered Claude vectors are 95 hypervolume refinement, 3 basin hopping, and 2 trade-off arc records, agreeing with the retrospective. This identifies the last producing phase, not trajectory ancestry.

Claude's retrospective reports identical historical beam-window results in its own smoke tests (200 tours in each of two windows), but the stored historical window files are not supplied for independent verification. Its full delivered pipeline is materially different from the historical run. No additional optimization or source reconstruction followed from receiving the report, and the original algorithms remain unchanged. The exact Trappist prompt has not been supplied.
