# Wormhole Transportation Network — validation

## Original artifacts and evaluation

The two delivered ESA evaluator copies are identical, SHA-256 `2fbe1dd506a3d5989c97c05bc8533f5390b356820d158ce69927412d94ead098`. The freshly downloaded official network database matches the original ChatGPT resource pin `e256666a761b0f76234d43170196ab32901083382dbacdb4f8ea82b8e875f900`. Claude reports that its source database was recompressed from user-supplied arrays; it is not byte-identical to ESA's archive. All recorded official fitness and constraint values match when replayed using the actual SHA-pinned ESA database.

| | ChatGPT | Claude |
|---|---:|---:|
| Official fitness | 273.2498964815022 | 273.3218664798187 |
| Origin violations | 0 | 0 |
| Path violations | 0 | 0 |
| Arrival-window residual | −0.000019073486328125 | −0.0000015497207641601562 |
| Distinct departure nodes | 1286 | 1289 |
| Total reported task seconds | 852.070 | 19855 |

Both are feasible and below the December 18 displayed public best (273.335). Claude's original documentation additionally gives the leader's full-precision score as 273.3348211950215; the same displayed benchmark is used for both.

The newly supplied ChatGPT archive has the identical SHA-256 digest as the previously processed archive. The earlier exact fresh-run verification is retained. Claude's original submission JSON and NPY chromosome are identical. Its final CSV and duplicate final-run CSV are byte-identical; 28 final calls are all feasible. All 61 retained merged CSV calls were independently re-scored with exact objective, equality and inequality constraint matches. The merged history contains final, development, smoke-test and interrupted-attempt rows. Two smoke-test calls and extra verification calls are missing according to the original retrospective; internal surrogate computations are excluded. The first occurrence of the best Claude fleet is final-run evaluation 16 at 954.709 seconds on that run's clock.

See the [study-wide reproduction assessment](../docs/reproduce/index.html#status) for the status of independently repeated algorithms. Detailed run outputs remain local.
