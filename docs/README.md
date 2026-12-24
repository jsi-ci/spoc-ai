# AI finds better solutions to hard optimization problems

## Website source

The static website is served from `docs/`. Open `index.html` in a browser or configure GitHub Pages to publish from `docs/` on the chosen branch.

- **Study:** `index.html` — study design, overall results, timings and algorithm insights.
- **Challenges:** `challenges/index.html` — challenge cards with direct problem links. All 22 problem reports use the same structure; the five multi-problem challenge overviews use a common compact results table.
- **Validate:** `validate/index.html` — independent validation results and a single guide for checking saved solutions.
- **Reproduce:** `reproduce/index.html` — reproduction status and a single guide for executing the AI-developed algorithms.
- **Data & code:** `data/index.html` — GitHub and Zenodo links, experimental prompts, plot interpretation, licensing, funding and AI disclosure.

Regenerate the site from the repository root with:

```sh
python tools/build_website.py
```

For plot-only changes, first run `python tools/plot_website.py` (paired convergence, solution-characteristic and approximation-set figures) and `python tools/plot_search_details.py` (recorded-point figures). Both work from the bundled compact data and use the same style definitions in `tools/plot_style.py`. Rebuild the website afterwards.

The shared templates live in `tools/build_website.py`, `tools/website_results.py` and `tools/website_guides.py`. Problem-specific scientific descriptions and figures are in `tools/website_content.json`, with figure sources pointing to the committed research artifacts. The authoritative numeric data are the manifests, model metadata, `results/summary.csv`, `results/fitness-claims.csv` and `results/challenge-timing.csv`; edit these rather than the generated HTML. Reproduction results are generated from the compact `results/reproduction-summary.json`, assembled by `tools/audit_reproduction_batches.py`; keep the original batch reports in the local `runs/` directory. The shared reproduction rendering is in `tools/reproduction_results.py` and `tools/website_execution.py`.

The website's canonical URL, GitHub and [Zenodo record](https://zenodo.org/records/25509660) URLs are configured in `tools/website_links.json`. Add the arXiv URL there when the preprint identifier is assigned. Each page includes Open Graph and Twitter/X sharing metadata, alongside the study favicon. To regenerate the favicon and 1200×630 sharing image using the bundled fonts and current result counts, run `python tools/build_share_assets.py` from the repository root (Pillow is included with the plotting dependencies), then rebuild the website.

The Zenodo record contains the original AI experiment ZIPs, including model-authored explanations, available evaluation logs and large intermediate files, as well as the optimization and retrospective explanation prompts. The website contains curated analysis, saved solutions, validation records, compact plot data and expandable prompt templates generated from the exact source wording in `prompts/PROMPTS.md`. Unreferenced generated challenge assets are removed during a build; research artifacts in the repository are not changed.
