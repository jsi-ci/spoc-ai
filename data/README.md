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
