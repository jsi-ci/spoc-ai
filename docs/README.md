# spoc-ai website

This static website is served from `docs/`. Open `index.html` in a browser or configure GitHub Pages to publish from the `docs/` directory on the chosen branch.

- Study: `index.html` (paired-model verified results and timing summary, common design, shared interpretation and challenge catalog).
- Challenges: `challenges/index.html`; each challenge appears at `challenges/<challenge-id>/`. Multiple-problem challenges get a challenge landing page with links to `problems/<problem-id>/`; a single-problem report is shown directly.
- Reproduce: `reproduce/index.html` (shared Conda and OS-specific instructions).
- Data and code: `data/index.html` (research artifacts and layout).

Run `python tools/build_website.py` from the repository root to regenerate the site from challenge manifests and audited problem artifacts. Add a problem renderer when an additional adapter is implemented. Full evaluation histories and large intermediate inputs are not website assets.

The Study overview is generated from `results/summary.csv` and `results/challenge-timing.csv`; only audited problems with independently verified results for both models appear in the paired comparison. Problem-size fields are optional manifest specifications.
