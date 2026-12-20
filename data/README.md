# External dataset (ignored by Git)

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

`load-pools.zip` is a **reproduction input**, not a log. The solver wrapper checks all seven expected entry digests and extracts only the listed members into the new run directory. The supplied original archive checksum is checked by the assembly tool; the reproduction wrapper also checks individual member hashes, so an identical-content rezip can be used. The normalized schedule logs are generated derivatives, never presented as contemporaneous model output. Raw files preserve original bytes. For a later Zenodo release, archive the complete `01-delivery-scheduling/main/` tree and the corresponding data for all other challenges, keeping source manifests. Retain the original as-collected model archives separately.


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

Only the convergence plot requires the large logs. The trajectory plot is generated from official evaluation of the archived vectors. All-mission official and accelerated records are plotted separately; mixed-scope rows are not counted as complete evaluations.

## Wormhole Transportation Network

The [original archive manifest](../challenges/06-wormhole-transportation-network/original-archive-manifest-chatgpt.json) records the source files and their SHA-256 hashes. The 25 full-fleet evaluation records are kept in the separate research-data archive. To recreate the plot from the original ZIP:

```sh
python tools/prepare_original_data.py 06-wormhole-transportation-network chatgpt "path/to/chatgpt 06 Wormhole Transportation Network.zip"
python tools/plot_wormhole.py
python tools/build_website.py
```

The official network is obtained independently with `python tools/prepare_wormhole_data.py`.

## Programmable Cubes

The [original archive manifest](../challenges/07-programmable-cubes/original-archive-manifest-chatgpt.json) records every retained archived file, including the consolidated per-problem CSVs and raw search and replay records. The official arrays and evaluator files needed to check the winners and run the original programs are bundled. From the repository root, in the challenge Conda environment:

```sh
python tools/prepare_original_data.py 07-programmable-cubes chatgpt "path/to/chatgpt 07 Programmable Cubes.zip"
python tools/plot_cubes.py
python tools/build_website.py
```

The faster simulator's search evaluations are matched to official replays by source file and row. Curves use the replay score at the original search completion time and exclude duplicate replay or milestone events. The layout figures use the official integer voxel arrays. All full logs remain in the separate ignored data directory.

## Interferometric Mission

The [original archive manifest](../challenges/08-interferometric-mission/original-archive-manifest-chatgpt.json) records every archived file, including the consolidated Tiny, DRO and HALO CSVs and replay records. The official evaluators, selected-chain source and final vectors are included in the repository. The large raw histories remain separate. From the repository root, in the challenge reference environment:

```sh
python tools/prepare_original_data.py 08-interferometric-mission chatgpt "path/to/chatgpt 08 Interferometric Mission.zip"
python tools/plot_interferometric.py
python tools/build_website.py
```

Tiny scores use direct official calls, and large-instance search rows carry the original matching ESA replay values. The reported coverage maps are calculated from the independently evaluated final grids; color indicates the presence of a signed baseline in each autocorrelation cell. Convergence uses the original search clock and official fitness convention. The complete historical logs and the original model's separate rerun remain available through the data archive.
