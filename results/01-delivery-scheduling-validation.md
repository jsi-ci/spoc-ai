# Pilot validation record

All checks below are **post-experiment** and do not alter original experiment outcomes or timing. Authoring environment: Linux, NumPy 2.3.5, matplotlib 3.10.8, SciPy 1.17.0, g++ available. `highspy` was not installed; an attempt to install the reported ChatGPT pin in the restricted environment could not resolve a distribution. No different solver was substituted. macOS command execution has not been tested here.

| Test | Result |
| --- | --- |
| Source SHA-256 integrity and archive-normalized decision-vector sequence | Passed |
| Both final vectors, official evaluator and exact physical objective | Passed, both feasible and stored scores identical |
| Unit tests for source integrity, saved solutions, rounding effect, cross-model agreement | 4/4 passed |
| Full external dataset assembly from all supplied archives | Passed |
| ChatGPT complete-schedule log reconciliation | 296/296; exact score and residual match, 113 distinct vectors |
| Claude complete-schedule log reconciliation | 659/659; six-decimal score agreement, 659 distinct vectors |
| Claude outer-search continuity | 9,352,580 consecutive IDs, 7,321,809 LP values, 2,030,771 upper bounds |
| Recovered load-pool file digests | 7/7 match checksum list |
| Recovered pool keys | 983,363 raw load rows; 959,032 distinct canonical sorted opportunity-index keys (128-bit digest count) |
| Winning Claude pattern | `modesA.txt` index 1, exact cuts and order as retrospective |
| ChatGPT `--prepare-only` | Passed |
| ChatGPT original subset DP on archived canonical vector | Passed, exact delivered vector sequence and fitness -9.593937873840332; not a full decisive MILP rerun |
| Claude `--prepare-only` | Passed, source compiled; C++ loader reads 13,920 opportunities |
| ChatGPT decisive MILP and Claude decisive branch-and-price master LP | **Not executed** (missing `highspy`); runnable commands prepared, remain to be tested by experimenter |
| From-scratch rediscovery | Intentionally out of scope |

Claude's original historical branch-and-price source revision and precise command were not recovered. The replay uses the delivered final code, verified recovered pool inputs, recovered winning pattern, and recorded 9.5935 target. The wrapper's 300-second per-pattern time limit is a reproduction choice, not a measured original parameter. The ChatGPT 140-second MILP time limit is historical. New optimization results should be separately identified; never append them to historical logs.
