# Exploratory reconstructed pipeline — ChatGPT full-01

## Verification

This was an investigator-assembled pipeline in the earlier pilot, not a faithful reconstruction of the original winning algorithm. The experimenter supplied the original compact run report (`run-report.zip`) from a full-budget execution of the repository's complete algorithm on macOS ARM64. Its SHA-256 is `f451df66576008428e1ed24a4208ddf591383764bf1e236870cc423067dce156`.

`audit.json` contains the independent re-evaluation and receipt checks. The archived solution hash, full recomputed result, official input hashes, all 24 reported algorithm-source hashes, stage-summary copy, and monotonic best-so-far records match. The compact report contains 14 best-so-far records, not all 117 complete-schedule evaluations, so only the delivered solution is independently re-evaluated in this audit. Source hashes and stage records are report evidence, not independent observation of the original execution process.

The full execution used Python 3.12.16, NumPy 2.3.5, HiGHS Python 1.16.1 and SciPy 1.18.1. The run reports seed 1100, 24 initial annealing rounds, 30 adaptive rounds, 320 three-material rounds, 10 MILP candidate solves with a 140-second per-candidate limit, and 117 recorded complete-schedule evaluations.

## Result and comparison

| Measure | Original experiment | Complete algorithm execution |
| --- | ---: | ---: |
| Official fitness | -9.593937873840332 | -9.583812713623047 |
| Exact minimum material | 9.593933 | 9.583809 |
| Feasible | Yes | Yes |
| Delivered asteroids | 314 | 314 |
| Elapsed task / execution time (seconds) | 1335.88 | 1460.919944 |
| Minimum station gap (days) | 1.011 | 1.011 |
| Bottleneck | station 7, C | station 3, C |

The independently calculated physical objective is 0.105525% below the original. The station order is identical: 2, 3, 9, 4, 10, 11, 7, 6, 1, 8, 12, 5. All 26 originally unassigned asteroids remain unassigned. Of 340 asteroid triples, 294 agree; 46 assigned asteroids change station. Four station windows are identical (1, 3, 5, 6), and eight differ. See `audit.json` for their actual endpoints.

## Where the difference arises

The new best integer assignment was found for fresh fixed-window candidate 2 at 403.439666 seconds (official fitness -9.583809852600098). Its four cut values differed from the archived winning proposal, at chronological cuts 2, 4, 5 and 9. In particular, the original assignment cannot be inserted into candidate 2's fixed windows: station 4's original final arrival is day 43.812, beyond the new cut 43.195, and station 11's original first arrival is day 49.866, before the new permitted start of day 50.731. This shows that the two fixed-window assignment problems differ.

The final reported MILP dual bound for candidate 2 is 9.60052992130823 in the maximization formulation, above the historical physical objective of 9.593933. Thus the finite-budget result has not established that the new windows preclude reaching the original objective with a different assignment. Both window selection and finite-budget integer optimization may contribute to the difference; the available evidence does not isolate a unique cause.

The subset dynamic program ran on 25 contributions to station 3, material C, yielding the last improvement at 1460.630212 seconds: an official fitness margin of 0.00000286102294921875 due to the order of summation. The physical objective remains 9.583809.

The entire execution took approximately 24 min 21 s. The MILP phase used 1362.16 s (93.24% of wall-clock time); the remaining stages include compilation, annealing, LP screening, and numerical ordering. New elapsed times refer to the algorithm execution, whereas the original reported total included the model's research, implementation and deliverable preparation.

Conclusion: the exploratory reconstruction returned a near-matching verified feasible objective and independently found the same global station order. It did not exactly reproduce the original solution or score. No search settings were changed after the run to force a match.
