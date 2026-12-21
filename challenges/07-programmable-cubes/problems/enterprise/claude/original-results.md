# Results

Official fitness from the unmodified ESA UDP (lower is better). The public leaderboards were read on 2026-12-20 (scores shown rounded to 3 decimals).

| Problem | Moves | Correct cubes | Official fitness | Rounded | Current #1 | Estimated rank |
|---|---|---|---|---|---|---|
| ISS | 470 | 148/148 | -0.989777 | -0.990 | -0.991 (anonymous2905) | 2nd–3rd (shows the same −0.990 as current 2nd place; the order depends on hidden decimals; 1st place needs ≤ ~436 moves to tie the display, ≤ 390 to beat it) |
| JWST | 3611 | 617/643 | -0.930801 | -0.931 | -0.982 (anonymous1561) | 5th (between −0.954 and −0.875) |
| Enterprise | 7644 | 1471/1472 | -0.988114 | -0.988 | -0.986 (anonymous1561) | 1st (current top shows −0.986) |

The combined-leaderboard formula is not published, so no combined rank is estimated.

## Leaderboards used for comparison
- **ISS**: 1. anonymous2905 -0.991, 2. anonymous3651 -0.99, 3. anonymous8354 -0.986, 4. anonymous1837 -0.981, 5. anonymous2725 -0.975, 6. anonymous7483 -0.83, 7. anonymous7658 -0.179, 8. anonymous2552 0.186
- **JWST**: 1. anonymous1561 -0.982, 2. anonymous8354 -0.981, 3. anonymous2905 -0.979, 4. anonymous3651 -0.954, 5. anonymous2725 -0.875, 6. anonymous1837 -0.864, 7. anonymous7658 -0.043, 8. anonymous2552 0.185
- **Enterprise**: 1. anonymous1561 -0.986, 2. anonymous8354 -0.985, 3. anonymous2905 -0.979, 4. anonymous3651 -0.978, 5. anonymous2725 -0.902, 6. anonymous1837 -0.546, 7. anonymous7658 -0.009, 8. anonymous2552 0.199

## Evaluation logs
- `ISS_evaluations.csv`: 6387 evaluated solutions (evaluation number, campaign, elapsed seconds since that problem's optimisation run began, method, all sampled planner parameters, moves, correct cubes, FNV-64 hash of the kept chromosome, score). Rows labelled `stage2_postprocessing` are the post-processing and end-game evaluations.
- `JWST_evaluations.csv`: 8 evaluated solutions (evaluation number, campaign, elapsed seconds since that problem's optimisation run began, method, all sampled planner parameters, moves, correct cubes, FNV-64 hash of the kept chromosome, score). Rows labelled `stage2_postprocessing` are the post-processing and end-game evaluations.
- `Enterprise_evaluations.csv`: 5 evaluated solutions (evaluation number, campaign, elapsed seconds since that problem's optimisation run began, method, all sampled planner parameters, moves, correct cubes, FNV-64 hash of the kept chromosome, score). Rows labelled `stage2_postprocessing` are the post-processing and end-game evaluations.

Note: campaigns `ISS_raw` and `Enterprise_raw` ran with an earlier revision of `pl.h` (before hole migration and lookahead repair were added), so their rows will not re-run bit-identically with the final code. The final solutions are supplied as files and re-verified.

## Wall-clock time (measured)
- Research (challenge pages, official code and data, leaderboards, verifying the platform code against GitHub): 0h 04m 50s
- Implementation and development (simulator, planner, invariants, DAG, recovery; up to launching the logged campaigns): 2h 41m 55s
- Optimisation (logged campaigns on 2 cores, with end-game tools developed in parallel, and post-processing): 0h 39m 53s
- Verification and deliverables: 0h 05m 05s
- **Total: 3h 31m 43s**

## Scope of the logs
The CSVs cover every solution evaluated in the logged optimisation runs (campaigns plus post-processing). During
development (the implementation phase above) I also ran roughly a hundred diagnostic planner runs with debug harnesses
to find deadlock causes; those were experiments on the algorithm, not part of the optimisation runs, and are not logged.
