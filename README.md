# AI finds better solutions to hard optimization problems

Can a frontier LLM develop and execute a competitive optimization algorithm from a short description of a difficult problem? This study investigates that question across 12 challenges from ESA's Space Optimization Competition (SpOC), using ChatGPT 6.3 Astra Pro and Claude Opus 5.5 Extra (model labels as reported by the experimenter).

Each model was prompted independently for each challenge in a new chat with memory disabled. Each model was given access to the official challenge materials and asked to design, implement and execute its best algorithm, using the official evaluator locally. The models were instructed not to consult competitor solutions or submit to the competition. The public leaderboards were checked on December 18. Submissions were reported unavailable due to a competition website [issue](https://github.com/esa/SpOC4/issues/14).

The study examines the capability demonstrated by each model rather than treating the two models as competitors under a fixed compute budget. For complete context, see the [study website](docs/index.html), the [reproduction guide](REPRODUCIBILITY.md) and the [research-data conventions](SCHEMA.md).

## Citation

If you use this work, please cite the accompanying preprint:

> Tea Tušar and Jordan N. Cork. *Artificial intelligence finds better solutions to hard optimization problems*. 2026. arXiv identifier pending.

Machine-readable citation metadata are in [CITATION.cff](CITATION.cff). The preprint link and identifier will be added when assigned.

## Challenges

| Challenge | Problems | Report |
| --- | ---: | --- |
| 01 Delivery Scheduling | 1 | [Problem description, methods and results](challenges/01-delivery-scheduling/problems/main/README.md) · [Web page](docs/challenges/01-delivery-scheduling/index.html) |
| 02 Trappist Tour | 1 | [Problem description, methods and results](challenges/02-trappist-tour/problems/main/README.md) · [Web page](docs/challenges/02-trappist-tour/index.html) |
| 03 Mine the Belt | 1 | [Problem description, methods and results](challenges/03-mining/problems/main/README.md) · [Web page](docs/challenges/03-mining/index.html) |
| 04 Quantum Communications Constellations | 1 | [Problem description, methods and results](challenges/04-quantum-communications-constellations/problems/main/README.md) · [Web page](docs/challenges/04-quantum-communications-constellations/index.html) |
| 05 Morphing Rovers | 1 | [Problem description, methods and results](challenges/05-morphing-rovers/problems/main/README.md) · [Web page](docs/challenges/05-morphing-rovers/index.html) |
| 06 Wormhole Transportation Network | 1 | [Problem description, methods and results](challenges/06-wormhole-transportation-network/problems/main/README.md) · [Web page](docs/challenges/06-wormhole-transportation-network/index.html) |
| 07 Programmable Cubes | 3 | [Problem reports](challenges/07-programmable-cubes/README.md) · [Web page](docs/challenges/07-programmable-cubes/index.html) |
| 08 Interferometric Mission | 3 | [Both models](challenges/08-interferometric-mission/README.md) · [Web page](docs/challenges/08-interferometric-mission/index.html) |
| 09 Torso Decompositions | 3 | [Both models](challenges/09-torso-decompositions/README.md) · [Web page](docs/challenges/09-torso-decompositions/index.html) |
| 10 Keplerian Tomato Traveling Salesperson | 3 | [Reports](challenges/10-keplerian-tomato-traveling-salesperson/README.md) · [Web page](docs/challenges/10-keplerian-tomato-traveling-salesperson/index.html) |
| 11 Luna Tomato Advertising | 1 | [Reports](challenges/11-luna-tomato-advertising/README.md) · [Web page](docs/challenges/11-luna-tomato-advertising/index.html) |
| 12 Luna Tomato Logistics | 3 | [Both models](challenges/12-luna-tomato-logistics/README.md) · [Web page](docs/challenges/12-luna-tomato-logistics/index.html) |

All 44 delivered model–problem results (22 problems across 12 challenges) have been independently evaluated with the official code. Thirty-one improve the public best, and at least one model matches or improves it on 21 of the 22 problems. Problem-level validated results are recorded in [results/summary.csv](results/summary.csv), with session wall times in [results/challenge-timing.csv](results/challenge-timing.csv). The repository reports concise reproducibility assessments; all new execution outputs and diagnostic reports remain local under the Git-ignored runs/ folder.

## Verify the reported fitness

For each available model and problem, [results/fitness-claims.csv](results/fitness-claims.csv) compares the original model-reported score with the independently evaluated official fitness. The corresponding `reported-result.json` identifies the original file, score location, precision and SHA-256 digest. The historical independent evaluator result remains in `metadata.json` and `results/summary.csv`.

**Batch tests:** `python tools/batch_reproduce.py --mode verify` installs/reuses the required isolated Conda environments and verifies every available archived solution. Use `--mode full` for original fresh-data executions and new-run verification, or filter by challenge/model/problem. For native macOS compatibility checks and Linux x86-64 containers, use the [platform-specific instructions](REPRODUCIBILITY.md#native-apple-silicon-verification). See the [batch reproduction instructions](REPRODUCIBILITY.md#batch-verification-and-reproduction) for platform requirements, smoke tests, resumable execution and compact report export.

Running `python tools/verify.py <challenge-id>` evaluates the saved solution and reports the AI-reported fitness, validated fitness, newly computed fitness, and both agreement checks. Rounded reports are compared at their actual reported precision, and problem-specific evaluator tolerances are identified separately. See [Validate](docs/validate/index.html) for saved solutions and [Reproduce](docs/reproduce/index.html) for rerunning the AI-developed algorithms.

## Get started

On macOS or Linux, open Terminal in the repository root. On Windows, use Anaconda Prompt or a PowerShell session with Conda initialized. The same setup commands work on both:

```sh
conda create -n spoc-ai python=3.12 pip -y
conda activate spoc-ai
python -m pip install -r requirements.txt
python tools/verify.py 01-delivery-scheduling
python -m unittest discover -s tests -v
```

This independently evaluates the delivered solutions. To execute the optimization algorithms, follow the [platform-specific reproduction guide](REPRODUCIBILITY.md). The execution commands launch the original LLM-delivered fresh-data programs. Whether the original winning execution itself can be reconstructed is recorded separately for each model and problem. Conditional stage replay uses the original saved intermediate data where necessary.

## Repository layout

```text
spoc-ai/
  challenges/
    <challenge-id>/
      challenge.json
      problems/
        <problem-id>/
          problem/                 # Official evaluator and instance data
          chatgpt/                 # Code, solution(s), metadata, explanation
          claude/
          README.md
          provenance-manifest.json
          data-manifest.json
  prompts/                         # Exact original prompts, where supplied
  results/                         # Original-result summaries and plot data
  tools/                           # Evaluation, execution, data and website tools
  tests/
  docs/                            # Website source (GitHub Pages)
  results_all/                     # Original model output archive, local only
    chatgpt/
    claude/
  data/                            # Large historical logs and intermediate data
  runs/                            # Local, Git-ignored reproduction outputs
  zenodo/                          # Local, Git-ignored publication preparation
```

A challenge may contain several separate problems, each with its own evaluator, fitness, algorithms and solutions. A problem with multiple objectives may contain an approximation set rather than a single solution. The challenge manifest describes its problem list and links to the correct report. See [SCHEMA.md](SCHEMA.md) for the conventions.

### Preserve the original output

Extract each model's complete original result ZIP into `results_all/chatgpt/` or `results_all/claude/`, retaining its original subfolder names and file contents. The entire `results_all/` directory is ignored by Git. It is local storage for the original experiment, separate from the refactored sources, normalized historical data and new runs. Keep a backup of the original archives as well. If a Git clone does not contain these empty directories, create them using the commands in [REPRODUCIBILITY.md](REPRODUCIBILITY.md).

### Large data and plots

The large evaluation logs and intermediate files are available within the model–challenge ZIP files in the [Zenodo record](https://zenodo.org/records/25509660). See [data/README.md](data/README.md) for assembly and use instructions. Small derived convergence tables, figures and plot-ready coordinates are included in the repository; the latter are losslessly compressed CSVs in [results/search-details/](results/search-details/README.md). All official fitness plots use the competition's fitness convention. Original evaluation logs (including decision vectors, internal search records and auxiliary fields) remain in the Zenodo record.

Convergence and Pareto fronts use step curves. Main comparisons show both models together with a shared vertical scale; equal rounded timestamps are reduced to their best recorded fitness before computing the running minimum. Logistics uses the available Claude final-stage bias-target clock for matching and recorded full-fleet assembly order for trajectory matching, as explained on those problem pages. The common visual convention is teal circles and a solid line for ChatGPT, orange squares and a dash-dot line for Claude, and a gray dashed line for the public best. For convergence we retain the recorded elapsed time and indicate warm-started search scopes by a star at their first logged scored point. The time spent constructing an inherited state may not be included in the recorded clock. Detailed plots show individual recorded scores or, for multi-objective problems, recorded objective-space points and verified final sets. Dense records are represented as hexbin counts. Evaluation counts are used only when a cold start and a complete, meaningful evaluation ledger are established. The original timing and hardware do not constitute a controlled performance benchmark.

    # Redraw convergence, fronts and detailed histories from bundled numeric tables
    python tools/plot_website.py
    python tools/plot_search_details.py
    # Also extract any restored original logs; missing logs are reported, not invented
    python tools/plot_search_details.py --extract
    python tools/build_website.py

See the [plotting data guide](results/search-details/README.md) for coverage, source restoration and interpretation.

## Website

Open [docs/index.html](docs/index.html) locally to browse the site. Configure GitHub Pages to serve the `docs/` directory when ready. Build challenge pages and the catalog using:

```sh
python tools/build_website.py
```

After assessing a new reproduction run, update `tools/website_execution.py` to reflect the evidence in the shared Reproduce page. Update the study data and fitness claims when validating a new saved solution.

The [GitHub repository](https://github.com/jsi-ci/spoc-ai) contains the AI-developed algorithms, saved solutions, validation results, plot data and website. A single [Zenodo record](https://zenodo.org/records/25509660) contains the ZIP files for each model and challenge, including the retrospective explanations, available evaluation logs and intermediate files. The record also includes the optimization and retrospective explanation prompts. The leaderboard reference evidence for all 22 problems is summarized in [results/public-best-evidence.json](results/public-best-evidence.json).
