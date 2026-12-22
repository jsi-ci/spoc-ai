# Recorded-point plotting data

The original archived model output remains the authority for decision vectors, timestamps,
record types and the complete unmodified logs. This directory contains lossless numeric
projections for regenerating the new detailed figures, not full evaluation ledgers.
Each model/problem with available input has a `plot-points.csv.gz`, a `plot.json`
manifest describing its source and coverage, and a figure. The CSV schema is:

| Column | Meaning |
|---|---|
| x | Elapsed seconds on the recorded optimization clock (single-objective), or objective 1 (multi-objective) |
| y | Recorded fitness within the stated scope (single-objective), or objective 2 (multi-objective) |
| phase | Original phase, method or run identifier where available |
| scope | Meaning of the plotted scores or objective pairs |

Points retain the numeric values needed for rendering, including non-improvements and
repeated candidate records; representations and unrelated columns are deliberately
excluded. Verification-only replays, partial objectives, bounds and other incompatible
records are separated or excluded as described by the challenge reports. For Torso
Decompositions, Claude's background points are derived feasible objective-space profile
breakpoints for the logged elimination orders, not independent pair evaluations. For
Interferometric Mission, Claude's recorded current scores represent sampled trace events.
For certain archived cases, only an audited subset or the audit's preserved full-call
records are available.

Time is the primary abscissa. Use the original score and clock, not normalized elapsed time
or invented evaluation counts. Stars mark first logged scored points of demonstrably
warm-started scopes and, where marked within a campaign, first logged candidates of known
warm restarts. They do not reconstruct the objective or timestamp at initialization.
Restart markers require explicit run provenance. A cold-start and complete, comparable
evaluation ledger is required to add an evaluation-count figure. The original Tiny DRO
ChatGPT run's seven directly evaluated formations meet this criterion. Counts of retained
candidates are not equal to counts of solver-internal proposals.

The `--extract` command streams the original log paths documented by the per-challenge data
and audit manifests, checking SHA-256 where available, and writes the compact tables. If a
source is missing, its plot manifest records that status and existing derived data remain
available. Use [the data assembly instructions](../../data/README.md) to restore the
original paths. No original data are changed. All currently bundled point tables can be
redrawn without downloading the larger logs:

```sh
python tools/plot_website.py  # convergence and approximation-set figures
python tools/plot_search_details.py
python tools/build_website.py
```

For a single challenge (for example 7), use `--challenge 7`. After restoring logs use
`python tools/plot_search_details.py --extract --challenge 7` to recreate the associated
tables before rebuilding the site. These commands apply to macOS/Linux and Windows
with the repository's Conda environment. 

If your unchanged archives or extracted experiment folders are already organized under
`results_all/chatgpt/` and `results_all/claude/`, the optional command

    python tools/plot_search_details.py --extract --originals results_all

can stage the required files directly under the ignored `data/` hierarchy. It searches
for matching names and validates each candidate against the historical SHA-256 digest
before installing it. It does not alter original files or replace an existing staged file.
