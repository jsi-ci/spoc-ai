# Claude — Luna Tomato Advertising

The archived solution independently achieves official fitness 28; the MSE is 0.04981549815498155 (135 out of 2,710 samples wrong). It ties the December 18 public best. Both representations and the orbit/phase list agree.

The original final optimizer `algorithm/luna_opt.py` is unchanged. The full run starts from official inputs, regenerates every search pool, searches with parallel tempering, and progressively reduces the fleet size. The original fresh winning run did not load the earlier prototype solution. The separate historical C++ prototypes and restricted lower-bound investigation are retained for inspection; their complete development history cannot be repeated from the delivered files. The no-27 certificate covers only the restricted surrogate, not the complete official problem.

See the [problem README](../README.md) and [website report](../../../../../docs/challenges/11-luna-tomato-advertising/index.html) for environment, verification and execution commands. A reduced-budget independent fresh run returned a feasible 29-spacecraft fleet; full reproduction is pending.

Original `evaluations.csv` (54,705 rows) and `final_run_evaluations.csv` (2,916 rows) are in the external original archive. The final log exactly matches the corresponding merged rows apart from clock and row numbering. All final-run scores/MSEs were independently reproduced at CSV precision; the merged log was sampled, not exhaustively replayed.
