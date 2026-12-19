# Publish SpOC / AI on GitHub Pages

This package contains a working static project site, 12 challenge READMEs and HTML pages, 22 convergence curves plus a final Quantum Pareto chart, the independent replay records, the original prompt templates, and small scripts to rebuild the pages or re-run the audit. It excludes the full archive and raw logs so GitHub stays small.

## Install into your repository

1. Extract this ZIP and copy the `docs/` directory and, optionally, the `tools/` directory into the root of your existing `spoc-ai` repository. Merge with any existing site or tool files after reviewing the diff. The package does not overwrite your repository's original root README or original challenge folders. The 12 new challenge READMEs reside under `docs/challenges/<challenge>/README.md`; they can be linked from your original README.
2. Commit and push those files. In the repository's **Settings → Pages**, choose **Deploy from a branch**, select the intended branch and **/docs** as the folder, and save.
3. GitHub will publish the site at its assigned project Pages URL, normally `https://<owner>.github.io/spoc-ai/`. All page links are relative so the project works in a repository subpath. No build service other than GitHub Pages is required. The `.nojekyll` file enables plain static hosting.
4. To preview locally, open `docs/index.html`, or serve `docs` using `python -m http.server 8000 --directory docs`.

The download button links to your Google Drive archive. Keep that archive publicly readable if you intend anonymous visitors to retrieve it. You can update the link in `tools/build.py` if you move it. The original ZIP lacks the TRAPPIST and Quantum raw evaluation CSVs, which you subsequently supplied. Please add them to the external download archive or provide external links to them (without committing them to GitHub).

## Update or regenerate

- `docs/data.json` contains the benchmark and comparison data.
- `docs/methods.json` contains the concise method summaries and refinements drawn from the actual original archive.
- `docs/chart-data.json` and `docs/charts/` contain the reproducible reduction of the original journals.
- `docs/replay/` contains the 22 independent verifier outputs, and `docs/verification.md` explains the replay environment, adaptations and limitations.
- `python tools/build.py` regenerates the HTML and the 12 Markdown READMEs. To regenerate plots, also provide the two separately supplied CSV files: `python tools/plot.py /path/to/results-all-chatgpt.zip --trappist-log "evaluations(1)(1).csv" --quantum-log "evaluations(3)(1).csv"`. The files may be named differently if the paths passed are correct.

The scores reflect the 18 December 2026 public leaderboard snapshot. All 22 final scores were independently reproduced locally, and 11 full archived public score lists recounted. No competition submission was made. Publishing to your GitHub repository was not attempted because the owner/repository URL and authorization were not provided.
