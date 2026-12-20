# Delivery Scheduling — reproducibility assessment

All original delivered solutions and complete-schedule records were independently evaluated using the unmodified official evaluator and checked against the exact physical objective as documented in the historical validation record.

| Check | ChatGPT | Claude |
| --- | --- | --- |
| Original solution | Verified feasible; official fitness -9.593937873840332 | Verified feasible; official fitness -9.593932151794434 |
| Original source and official data integrity | Verified | Verified |
| Original fresh-data entry point | `solve.py fresh`; source-only staging passed | `run.py`; source-only staging passed; original retrospective reports quick test (467 s, physical score 9.526191) only |
| Faithful historical full reconstruction | Not established | Not established |
| Original window generator, saved intermediate pool | **320/320 rows byte-identical** | Not independently replayed |
| Final solver-stage replay | Fixed original windows, parameters and source prepared; HiGHS-dependent execution pending | Original pools and pattern recovered; final source revision prepared, but winning version overwritten |

The [ChatGPT window replay](reproductions/01-delivery-scheduling/main/chatgpt/window-replay/README.md) preserves the exact regenerated 320-row stream, log and digest comparison. The ten initial proposals match rows in the archived 411-row LP pool. The full upstream generation and selection history is not available, so this is a conditional replay.

ChatGPT's and Claude's original delivered fresh-data programs exist and are accessible through the standardized wrapper, which changes no search logic. Neither has been independently executed end-to-end by this revised wrapper in the authoring environment (HiGHS unavailable). Claude's retrospective specifically states the final consolidated pipeline was not run at full length and differs from the original winning process. Its historical exact winning source revision is not available.

For transparency, the prior investigator-assembled pipeline and full-run report are preserved under [exploratory reconstruction](exploratory-reconstruction/README.md), separately from the study's original results and faithful reproduction evidence. No claim about historical full execution is based on that experiment.
