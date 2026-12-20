# ChatGPT — Luna Tomato Advertising

- `solution.json`: exact original decision vector (orbit counts and phases).
- `algorithm/`: original source and pinned requirements. Shared instance data and ESA evaluator are under `../official/`. Run the repository wrapper, which stages these files in an isolated output directory.
- `metadata.json`: result, public comparison, original timing and reproducibility assessment.
- `official-verification.json`, `signal.csv`: independently evaluated score and reconstructed waveform.
- `log-audit.json`, `ledger-replay-audit.json`: checks of the historical complete-call log; its full records are external.
- `convergence.csv`, `mse-convergence.csv` and figures: compact derived histories and waveform.
- `evidence/historical/`: optimized original LP, parent proposal files and seed/reference files. Only the explicit conditional mode copies the archived LP and parent proposals as search inputs; the other evidence is used for post-run comparisons.
- `explanations.md` and `original-*.md`: unmodified model explanations and original documentation.

See the [problem README](../README.md) for Conda and execution commands.
