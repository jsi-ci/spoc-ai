# Local research data (ignored by Git)

Restore required files from the per-model, per-challenge ZIP files in the [Zenodo record](https://zenodo.org/records/25509660). The normalized directories below are local derivatives for plotting and conditional replay, not an additional publication archive.

The following input files are expected in `--source-dir` for the pilot:

- `chatgpt 01 Delivery Scheduling.zip`
- `claude 01 Delivery Scheduling.zip`
- `schedules_log_part3.csv.gz`
- `schedules_log_part4.csv.gz`
- `load-pools.zip`

Run from the repository root:

```sh
python tools/prepare_data.py --source-dir /path/to/files
```

Optional explicit overrides: `--chatgpt-zip`, `--claude-zip`, `--part3`, `--part4`, `--pool-zip`. `--out` can select an alternate new directory. No source file is modified; no prior data directory is overwritten. `--skip-outer-scan` skips the full CSV continuity scan but never skips raw SHA-256 verification. By default complete schedules are reconstructed and re-scored and all outer log indices are checked; each raw file is validated against `challenges/01-delivery-scheduling/problems/main/data-manifest.json`.

Resulting layout:

```text
01-delivery-scheduling/main/
  chatgpt/raw/evaluations.csv
  chatgpt/normalized/complete_schedules.csv.gz
  claude/raw/solutions_log.csv
  claude/raw/patterns_log.csv
  claude/raw/schedules_log_part1.csv.gz ... part6.csv.gz
  claude/normalized/complete_schedules.csv.gz
  claude/reproduction/load-pools.zip
  convergence.csv
  assembly-verification.json
  source-manifest.json
```

`load-pools.zip` is a **reproduction input**, not a log. The solver wrapper checks all seven expected entry digests and extracts only the listed members into the new run directory. The supplied original archive checksum is checked by the assembly tool; the reproduction wrapper also checks individual member hashes, so an identical-content rezip can be used. The normalized schedule logs are generated derivatives, never presented as contemporaneous model output. Raw files preserve original bytes. Keep the as-collected model archives unchanged. The normalized tree can be regenerated locally from the published ZIP files and source manifests.


## Trappist Tour

The two original logs are kept at `data/02-trappist-tour/main/chatgpt/evaluations.csv` and `data/02-trappist-tour/main/claude/evaluation_log.csv`. The problem's `data-manifest.json` contains their exact sizes and SHA-256 digests. To assemble the data from your original archives:

```sh
python tools/prepare_trappist_data.py --chatgpt-zip "path/to/chatgpt 02 Trappist Tour.zip" --claude-zip "path/to/claude 02 Trappist Tour.zip"
python tools/plot_trappist.py
```

Alternatively run `tools/plot_trappist.py` with the same two ZIP arguments without extracting. This reconstructs sampled, capped (100-tour) negative-hypervolume convergence from the complete official-call logs and the Pareto-front figure. The full log archives are not needed to verify the delivered solution set.


## Mine the Belt

Original logs are expected at the exact paths in the [data manifest](../challenges/03-mining/problems/main/data-manifest.json). Extract the required archive members, checking their digests, and regenerate both convergence and route figures:

```sh
python tools/prepare_mining_data.py --chatgpt-zip "path/to/chatgpt 03 Mining.zip" --claude-zip "path/to/claude 03 Mining.zip"
python tools/plot_mining.py
```

Alternatively use the same ZIP options directly with `tools/plot_mining.py`. ChatGPT's log stores complete schedules and fitness from official evaluator calls; Claude's stores route order and rounded simulator scores, interspersed with seven official checks. The logs are not interchangeable and neither contains every internal search operation. They are unnecessary for independent solution verification or full delivered-optimizer execution, which consume only the bundled official evaluator, catalogue and code.


## Quantum Communications Constellations

The problem's [data manifest](../challenges/04-quantum-communications-constellations/problems/main/data-manifest.json) lists the original ZIP members, sizes, digests and destination paths. The two Claude copies of its original large log are byte-identical; retain one in the analysis archive while preserving the original delivery separately.

```sh
python tools/prepare_quantum_data.py --chatgpt-zip "path/to/chatgpt 04 Quantum Communications Constellations.zip" --claude-zip "path/to/claude 04 Quantum Communications Constellations.zip"
python tools/plot_quantum.py
```

Alternatively use the ZIP options directly with `tools/plot_quantum.py`. The curve uses capped (100-design) hypervolume from logged objective records. ChatGPT's log records accelerated complete-design and official calls; Claude's log records archive-accepted designs, including incomplete rover representations, and final official calls. The small batch and official logs are also preserved under evidence. Do not equate these record counts with complete or comparable evaluation counts. Official final sets can be verified without the large logs.


## Morphing Rovers

The [data manifest](../challenges/05-morphing-rovers/problems/main/data-manifest.json) records the two original large CSVs, exact archive members, sizes and SHA-256 digests.

```sh
python tools/prepare_morphing_data.py --chatgpt-zip "path/to/chatgpt 05 Morphing Rovers .zip" --claude-zip "path/to/claude 05 Morphing Rovers .zip"
python tools/plot_morphing.py
python tools/plot_morphing_paths.py
```

Only the convergence plot requires the large logs. The trajectory plot uses the bundled macOS validated path data in `results/05-morphing-rovers-paths.json.gz`; use `python tools/plot_morphing_paths.py --evaluate` to evaluate the saved vectors again in the rover validation environment. All-mission official and accelerated records are plotted separately; mixed-scope rows are not counted as complete evaluations.

## Wormhole Transportation Network

The original archive manifests ([ChatGPT](../challenges/06-wormhole-transportation-network/original-archive-manifest-chatgpt.json), [Claude](../challenges/06-wormhole-transportation-network/original-archive-manifest-claude.json)) record the original files and SHA-256 hashes. The 25 ChatGPT calls, 28 Claude final-run calls and 61 Claude merged-history calls (including final-run records) are kept outside Git. The cut pool used by Claude's conditional run is bundled separately from the logs.

```sh
python tools/prepare_original_data.py 06-wormhole-transportation-network chatgpt "path/to/chatgpt 06 Wormhole Transportation Network.zip"
python tools/prepare_original_data.py 06-wormhole-transportation-network claude "path/to/claude 06 Wormhole Transportation Network.zip"
python tools/plot_wormhole.py
python tools/build_website.py
```

The official network is obtained independently with `python tools/prepare_wormhole_data.py`. With the original Claude archive extracted, `python tools/audit_wormhole_logs.py` independently replays the merged log. Use `python tools/plot_wormhole.py --compact-only` to redraw the bundled improvement curves without downloading the raw logs.

## Programmable Cubes

The [original archive manifest](../challenges/07-programmable-cubes/original-archive-manifest-chatgpt.json) records every retained archived file, including the consolidated per-problem CSVs and raw search and replay records. The official arrays and evaluator files needed to check the winners and run the original programs are bundled. From the repository root, in the challenge Conda environment:

```sh
python tools/prepare_original_data.py 07-programmable-cubes chatgpt "path/to/chatgpt 07 Programmable Cubes.zip"
python tools/prepare_original_data.py 07-programmable-cubes claude "path/to/claude 07 Programmable Cubes.zip"
python tools/plot_cubes.py
python tools/plot_cubes_claude.py
python tools/build_website.py
```

The faster simulator's search evaluations are matched to official replays by source file and row. Curves use the replay score at the original search completion time and exclude duplicate replay or milestone events. The layout figures use the official integer voxel arrays. All full logs remain in the separate ignored data directory.

## Interferometric Mission

Claude’s [original archive manifest](../challenges/08-interferometric-mission/original-archive-manifest-claude.json) preserves the raw sparse traces and summary records. To rebuild plots in the reference environment:

```sh
python tools/prepare_original_data.py 08-interferometric-mission claude "path/to/claude 08 Interferometric Mission.zip"
python tools/plot_interferometric_claude.py
```

The reported evaluated-candidate counters are not a full candidate-level log.

The [original archive manifest](../challenges/08-interferometric-mission/original-archive-manifest-chatgpt.json) records every archived file, including the consolidated Tiny, DRO and HALO CSVs and replay records. The official evaluators, selected-chain source and final vectors are included in the repository. The large raw histories remain separate. From the repository root, in the challenge reference environment:

```sh
python tools/prepare_original_data.py 08-interferometric-mission chatgpt "path/to/chatgpt 08 Interferometric Mission.zip"
python tools/plot_interferometric.py
python tools/build_website.py
```

Tiny scores use direct official calls, and large-instance search rows carry the original matching ESA replay values. The reported coverage maps are calculated from the independently evaluated final grids; color indicates the presence of a signed baseline in each autocorrelation cell. Convergence uses the original search clock and official fitness convention. The complete historical logs and the original model's separate rerun remain available through the data archive.


## Torso Decompositions

Claude’s [original archive manifest](../challenges/09-torso-decompositions/original-archive-manifest-claude.json) includes the raw CSVs, NPZ order representations and finalized archives. Rebuild the independent order/lineage audit and plots:

```sh
python tools/prepare_original_data.py 09-torso-decompositions claude "path/to/claude 09 Torso Decompositions.zip"
python tools/plot_torso_claude.py
```

The counters track incremental rotations, not individually recorded decisions. The final archive is evidence, not a fresh-run input.

The [original archive manifest](../challenges/09-torso-decompositions/original-archive-manifest-chatgpt.json) records the three primary and replay histories as well as other archived materials. The official graph data and original solver source are bundled. From the repository root in the challenge Conda environment:

```sh
python tools/prepare_original_data.py 09-torso-decompositions chatgpt "path/to/chatgpt 09 Torso Decompositions.zip"
python tools/plot_torso.py
python tools/build_website.py
```

Plots compare population negative hypervolume, rather than individual vector rectangle scores. The original shared search clock is preserved; official confirmations are marked separately. The Pareto approximation plot uses the final independently verified objective pairs. Raw historical logs and the original model replay remain outside Git.


## Keplerian Tomato Traveling Salesperson

The [original archive manifest](../challenges/10-keplerian-tomato-traveling-salesperson/original-archive-manifest-chatgpt.json) includes the complete archived CSVs. The two official input copies, evaluators and original algorithm sources are bundled. From the repository root in the challenge Conda environment:

```sh
python tools/prepare_original_data.py 10-keplerian-tomato-traveling-salesperson chatgpt "path/to/chatgpt 10 Keplerian Tomato Traveling Salesperson.zip"
python tools/prepare_original_data.py 10-keplerian-tomato-traveling-salesperson claude "path/to/claude 10 Keplerian Tomato Traveling Salesperson.zip"
python tools/plot_kttsp.py
python tools/plot_kttsp_claude.py
python tools/plot_search_details.py --extract --challenge 10
python tools/build_website.py
```

ChatGPT convergence plots use complete original search and retiming evaluations on the shared original optimization clock; subsequent verification and packaged search tests are retained in the raw logs but not plotted. Claude’s merged per-problem clock includes work on other instances. A compact scored-candidate table retains feasible and infeasible scored tours and the original rounded score; unscheduled tours and unlogged surrogate moves are not plotted. The Large first complete candidate follows staged construction and is marked with a star. Route-structure plots use the independently checked final visits. Connecting lines represent the visit sequence, not a physical-space plot of the orbit.

## Luna Tomato Advertising

The original archive manifests ([ChatGPT](../challenges/11-luna-tomato-advertising/original-archive-manifest-chatgpt.json), [Claude](../challenges/11-luna-tomato-advertising/original-archive-manifest-claude.json)) record the files and hashes. The reference evaluator and orbit tables, unchanged original source, compact conditional-stage inputs and derived figures are bundled. From the repository root in the corresponding challenge Conda environments:

```sh
python tools/prepare_original_data.py 11-luna-tomato-advertising chatgpt "path/to/chatgpt 11 Luna Tomato Advertising.zip"
python tools/prepare_original_data.py 11-luna-tomato-advertising claude "path/to/clause 11 Luna Tomato Advertising.zip"
python tools/plot_advertising.py
python tools/plot_advertising_claude.py
python tools/build_website.py
```

Plot generation checks the original log SHA-256 and derives best official fitness and best MSE at fixed fleet sizes. Claude's merged campaign includes selected prototype fleets rescored afterwards and a separate final-worker log, with distinct clocks. The waveform plots use the independently verified final fleets. Raw official-call logs remain outside Git. To repeat the Claude log audit (including the 2,916 final-run worker calls), use the environment with Heyoka 7.15.0:

```sh
python tools/audit_advertising_claude.py --full-final
```

## Luna Tomato Logistics

The [original archive manifest](../challenges/12-luna-tomato-logistics/original-archive-manifest-chatgpt.json) records the historical files and hashes. The matching journals are gzip CSVs with full packed binary vectors; Matching I contains two concatenated gzip members. The trajectory journal references six saved full-fleet JSONs. From the repository root in the appropriate Conda environment:

```sh
python tools/prepare_original_data.py 12-luna-tomato-logistics chatgpt "path/to/chatgpt 12 Luna Tomato Logistics.zip"
python tools/plot_logistics.py
python tools/build_website.py
```

Plots preserve official negative delivered weight and each problem's original elapsed clock. Trajectory points show completed official calls; the flight diagnostic uses the independently verified winning vector. The optional Matching I conditional replay takes only the pre-diversification prefix of the verified external log. No full historical log is required for normal fresh executions or archived-solution verification.

## Detailed plots and archival structure

See [the plot-data guide](../results/search-details/README.md) for the recorded-point figures and their losslessly compressed coordinates. After restoring one or more original logs using the commands above, run **python tools/plot_search_details.py --extract** (or add **--challenge 7** to update only one challenge), followed by **python tools/build_website.py**. Existing compact data remain available without downloading large original logs. Missing originals are reported explicitly. No internal solver evaluations are inferred from log row counts.


Claude's consolidated logs and optimized transfer archive are listed in the [original archive manifest](../challenges/12-luna-tomato-logistics/original-archive-manifest-claude.json). The duplicate root and results CSVs are byte-identical. The public repository includes the compact plot inputs, not the complete histories. To extract the original files into ignored storage and regenerate the Claude plots:

```sh
python tools/prepare_original_data.py 12-luna-tomato-logistics claude "path/to/claude 12 Luna Tomato Logistics.zip"
python tools/plot_logistics_claude.py
python tools/build_website.py
```

The two matching plots show explicitly labeled per-run incumbent-biased search records. The trajectory plot contains four assembled-fleet evaluations, not all trajectory trials. The compressed transfer archive is also required for the optional conditional trajectory execution.
