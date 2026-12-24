# spoc-ai research-data conventions

A **challenge** is the unit of independent prompting. A **problem** is an optimization instance within a challenge. Each challenge has a `challenge.json` manifest containing its stable challenge ID, title, prompt path, official URL and ordered list of problems, with stable problem IDs, titles, objective type, fitness direction, status and adapter. Single-problem challenges use `main`.

Canonical storage is `challenges/<challenge>/problems/<problem>/`. The two model directories and shared official instance files live inside each problem directory. The challenge-level prompt and any shared timings, code or evidence belong at challenge level, with explicit references from the applicable problems. Where timings apply to the entire challenge, report them once at challenge level rather than counting them for every problem. Use problem IDs in result tables, plots, data and run reports. Model IDs are `chatgpt` and `claude`; full model labels are recorded as given by the experimenter.

A challenge report on the website links to individual problem reports when there is more than one problem; a single-problem report is shown directly on its challenge page. Adapters define problem-specific decision representations and evaluation. Each audited challenge has its own evaluator/execution adapter. A problem with partial model availability has status `partial` and lists the available model IDs.

## Files

- `solution.json`: plain JSON decision vector in its **original exact order** for this single-objective challenge. A multi-objective problem may use `solutions.json`. Trappist Tour preserves the exact original ESA submission wrapper and decision-vector set; `front.csv` contains independently evaluated member-level objectives and constraints, and `front-original.csv` preserves the supplied objective table. Record official set fitness separately from per-solution objective values and use the competition's sign convention, including for hypervolume-based fitness. Define the exact adapter with the problem.
- `metadata.json`: schema version, model label, independently evaluated result, constraints and feasibility, score direction, original timing values plus timestamp semantics and provenance, retained historical leaderboard baseline, explicit reproducibility scope and status.
- `explanations.md`: original retrospective from the model, with its uncertainty labels; subsequent audit corrections appear in challenge documentation, not edits to that report.
- `provenance-manifest.json`: source archive hashes and file mapping. Delivered algorithm files are byte-identical: original paths are retained inside `algorithm/`; the shared official evaluator and data are deduplicated and restored to the expected paths in a new run directory. For Delivery Scheduling, Claude's delivered wrapper is normalized to the exact decision-vector sequence. For Trappist Tour both original submission wrappers are retained. Mine the Belt preserves the compact ChatGPT itinerary and the original Claude submission wrapper; the canonical solution is the exact padded 30,000-entry decision vector.
- `data-manifest.json`: expected bytes/hashes of full logs and the recovered pool ZIP; pool entry digests and winning pattern. The source archives remain immutable.
- `results/summary.csv`: one row per model and problem (challenge ID and problem ID). Separate measured official fitness from exact physical value, and recorded elapsed time from total elapsed time. For multi-problem challenges the per-problem total is blank; use the challenge-level timing record and `results/challenge-timing.csv` (one row per challenge and model) to avoid double counting.

## Original fitness claims

Each available model/problem has a `reported-result.json` containing a normalized decimal string `reported_fitness`, its precision (`full_precision`, `rounded_decimal`, or `integer`), decimal places when rounded, and a source record. The source record identifies the preserved original file, original archive member, SHA-256, literal and line number or JSON pointer. It does not derive the claim from independently evaluated metadata. `results/fitness-claims.csv` joins these claims to the independent score in `metadata.json` and records the comparison status. `results/summary.csv` continues to use the independently verified official fitness, not the original report.

`python tools/build_fitness_claims.py` extracts the claims from the declared evidence locations and checks each source digest against its provenance manifest. When adding a model/problem, include the original source and its declared provenance.

## Normalized complete-schedule logs

External `data/<challenge>/<problem>/<model>/normalized/complete_schedules.csv.gz` holds the fields below. The source CSVs remain intact in `raw/`.

| Field | Semantics |
|---|---|
| `model`, `record_id`, `stage`, `run_id` | Original record identity and model-specific stage or worker/run |
| `elapsed_seconds`, `clock_origin`, `timestamp_semantics` | Reported time, reference clock, and meaning; never inferred as exact discovery time |
| `record_kind` | `recorded_complete_evaluation`, `verification_replay`, or `retained_run_best` |
| `official_fitness_reported`, `official_fitness_recomputed` | Original value and local independent full-precision evaluation |
| `exact_min_material` | Exact order-independent decimal minimum across 36 station-material totals |
| `feasible`, `eq_asteroids`, `eq_opportunities`, `ineq_gap`, `ineq_arrivals`, `in_bounds` | Independently verified feasibility and residuals |
| `decision_vector_json` | Complete order-preserving vector reconstructed from original recorded representation |

Outer-search LP values and upper bounds are not official complete-schedule scores. Their original gzip CSV format is already structured; retain it with `score_type=lp` or `ub`. The branch-and-price pattern log is kept as a separate diagnostic table. These three log families must not be merged as if they were equivalent evaluations. Counts describe the records that survive, not all calls or moves during the experiment. Verification replay is excluded from historical best-progress summaries.

## Reproduction outputs

`runs/<challenge>/<problem>/<model>/<run-id>/` stages a copy of the delivered implementation, restores shared problem files, and contains only *new* reproduction artifacts. `reproduction.json` records wrapper command, execution time, feasibility, whether the archived official score and physical objective match, and relevant compilation flags. Saved final vectors are not supplied to the decisive optimization procedures. Decisive-stage replay may require archived intermediate inputs and is optional. Execution via `tools/optimize.py` stages only original source and official inputs and invokes the delivered fresh-data entry point unchanged, apart from platform/path adaptation. A delivered fresh-data entry point is not necessarily the historical winning sequence. Each new execution records `run.json`, the independently evaluated `solution.json` when available, the original entry point’s output files and logs, a small derived `convergence.csv` when available, and compact `run-report.zip`; failure diagnostics are bounded. The model-specific original search budgets, environment and exploratory history need not be exactly reproducible; independent LLM rediscovery is not part of the study.

All newly generated execution reports, audit dictionaries, run logs, reproduction-only plots and diagnostics stay in the Git-ignored runs/ directory. Earlier reproduction evidence may be archived under runs/archived-evidence/. Only concise status and limitations are recorded in the public reports. The original result summaries and plot data remain under results/. The Git-ignored zenodo/ directory is reserved for local archive preparation.


## Mine the Belt itinerary and log representations

The canonical single-objective decision vector holds 10,000 arrival days, 10,000 stay lengths, and the 10,000 asteroid permutation, in the official order. `route.csv` records every active transfer and harvesting stop, including dates, material type, Δv, tank fractions and cumulative material totals independently computed from the vector. The deadline-truncated harvest is a diagnostic only; the reported official fitness always uses the unchanged evaluator. Raw archived ChatGPT records contain complete schedule representations, whereas Claude records only the order and rounded internal fitness. A repeated order is not necessarily a repeated schedule. Derived convergence distinguishes the score sources; official final fitness comes from the delivered vector.

## Quantum Communications Constellations

The `solutions.json` contains the exact original ESA wrapper and up to 100 20-variable designs, with integer structure and rover selections. `front-original.csv` retains the delivered objective/constraint table; `front.csv` contains independent official per-design objective and constraint values. Official set fitness is −10,000 × hypervolume relative to (1.2, 1.4). Intermediate convergence uses capped hypervolume from recorded screening or accepted-objective rows and is not an official re-evaluation. ChatGPT's archived geometry-only optimized seed file is evidence; the default wrapper runs the original generator to regenerate its parameter tuples. Conditional execution with archived seeds is recorded separately.

## Keplerian Tomato Traveling Salesperson

The canonical `solution.json` contains 3N−2 values: N−1 absolute departure days, N−1 transfer durations and N integer target IDs. `original-best.json` retains the source envelope, and `original-solution.sol` retains the original ESA text representation. Both official data copies are preserved in each problem's `official/` directory, with distinct minimum flight-time limits on Medium and Large. `transfers.csv` records every independently evaluated leg and `transfer-audit.json` compares these with the original transfer table. The `log-audit.json` distinguishes the original search and retiming, initial verification calls, packaged search tests and final verification calls. The convergence plot uses only original search and retiming records with their shared original clock. Combined ranking is recomputed from the archived displayed scores, with rounding uncertainty retained.

## Luna Tomato Advertising

The canonical `solution.json` contains 779 integer orbit counts (0–5) followed by 3,895 orbital phases in five slots per orbit. Unused slots contain zero. The waveform table contains the official sample times, target, clipped reconstruction and squared error. The official fitness is the number of spacecraft if MSE ≤ 0.05, otherwise the ESA penalty; MSE is also a secondary within-fleet search diagnostic. The original ledger contains orbit/phase pairs for 2,660 complete official calls. Its repetitions and historical replays are preserved, and all fields except the elapsed times were independently replayed exactly. Derived convergence tables keep the original optimization clock, without treating internal LP or graph moves as official evaluations. The stored historical LP arrays and parent proposals are explicitly conditional inputs; fresh execution regenerates them before attempting the selected refinement branch.

## Luna Tomato Logistics

Matching I and II use binary decision vectors of 25,000 and 92,103 entries, respectively. A selected triple reserves exactly one ID in each of three groups. The official fitness is negative delivered weight, or zero for conflicting selections. The original gzip journals contain packed, Base64-encoded full vectors with evaluation IDs and per-run provenance. The two concatenated gzip members of Matching I must both be read. New runs use the original differential XOR representation; the wrapper expands it to compare the incumbent and records a small convergence table.

Trajectory Matching uses 400 rows of 21 values (three assignment IDs, epoch, initial state, three impulses and two coast durations). The six complete historic evaluations reference full JSON representations. Original arithmetic-only and interrupted records remain separate. The independently checked transfer table records the physical flight duration, delta-v, available mass, delivery capacity and delivered mass, with original ESA transfer validity. The wrapper regenerates pairing and cold arc libraries from official data; the separately labeled warm run uses nine archived optimized arc/state files. Original problem clocks overlap, so the complete challenge wall time is reported once, in `timing-chatgpt.json`.


## Consolidated reproduction campaign

`results/reproduction-summary.json` contains one entry per model–problem pair,
derived from the four full-run batches. It records the selected report identifier,
report digest, platform, elapsed time when available, validated fitness, public
best, reproduced fitness (only for feasible newly evaluated results), comparison
with the validated fitness, public comparison, and concise failure notes. Exact
and roundoff-scale agreement are separate. A failed feasibility check is not a
comparable reproduced fitness; a hardware-incompatible case is not an executed
search. The most recent batch covering each pair is selected, not the best score.
The file contains no decision vectors, raw logs or full run reports. Rebuild it
with `tools/audit_reproduction_batches.py` using the local batch-report ZIPs.
