# Quantum Communications Constellations — independent validation

## Original solutions

The official problem-page evaluator and rover catalogue from the ChatGPT archive exactly match the two SHA-256 digests in Claude's original setup script. The canonical files are unmodified. On Linux x86-64, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, PyKEP 2.6.4, PyGMO 2.20.0, SGP4 2.25, NetworkX 3.7 and seaborn 0.13.2, both original 100-design sets were independently scored. Every vector passes bounds, integrality, unique rover selection and both official constraints. All designs are nondominated. Independent negative scaled hypervolume agrees exactly with official aggregation.

| Model | Verified official fitness | Original table maximum absolute differences (J1, J2, c_rover, c_sat) |
|---|---:|---|
| ChatGPT | -6484.75753784174 | 0, 0, 0, 0 |
| Claude | -6533.462978377465 | 2.22e-16, 0, 1.82e-12, 1.14e-13 |

The original vector order is preserved and every vector equals its source CSV values. The recorded leaderboard best was -6466.645. Official constraints apply to the scorer's sampled epochs and graph-pair convention, not continuous-time physical safety.

## Log completeness and comparison

[Log audit](04-quantum-communications-constellations-log-audit.json) · [Convergence data](04-quantum-communications-constellations-convergence.csv). ChatGPT logs 1,013,283 calls (206 official, 1,013,077 screened), of which 2,717 fail logged constraints; all winning vectors appear in the search. Claude logs 147,588 accepted-design rows and 100 official final rows, with 17,843 missing rover selections; six inclination values round above π (3.141592654) while all final vectors are strictly in bounds. Its worker counters imply 66,403,748 exact kernel evaluations as a lower bound, and batch logs record 2,962,128,000 approximate pair screenings. Batch rows omit polish and several other types of evaluation; final-selection calls and development calls are absent. No final 16-parameter search representation is exactly present in its archive records. The internal objective records are not official evaluations.

The curves use capped (100-design) hypervolume computed from each cumulative logged nondominated set. They do not compare equivalent calls or clock origins; intermediate points are approximations based on recorded objective values. The diamonds mark the verified official results separately.

## New executions

**ChatGPT: exact reproduction of the complete delivered selected procedure.** Launched the original `g++ -Ofast -march=native -fPIC -shared geometry/geom_high.cpp -o geom_high.so`, `python -m geometry.preselect` and `python run.py search --out experiment` from an empty staged source folder with only official data. All 21 regenerated outer-orbit seed parameter tuples exactly match the historical seed file; coverage statistics differ at about 1e-11, so the file bytes do not match. The three diagnostic examples embedded in the generator are not consumed by the search. No archived seeds or full optimized vectors were search inputs. In 286.579 seconds measured wall-clock time, the complete search, selection, scoring and independent verification produced byte-identical original `best.json` and `frontier.csv`. The stage counts also match exactly (1,013,183 records including 106 official evaluations, excluding the separate 100-evaluation original replay). All 100 decision vectors and official fitness match exactly. Actual compiler GCC 14.2.0 and compatible Linux dependencies as above. 
[Compact full report](reproductions/04-quantum-communications-constellations/main/chatgpt/full-run-report.zip) · [Verification](reproductions/04-quantum-communications-constellations/main/chatgpt/full-verification.json) · [Seed and output checks](reproductions/04-quantum-communications-constellations/main/chatgpt/geometry-and-output-verification.json).

**Claude:** The original delivered source corresponds to the production run, apart from increased logger precision in the packaged `optimizer.py`. The original two-minute configuration (seed 5, two workers) ran from official data, using the original setup, optimization, official score and log merge; in 169.209 s including independent wrapper verification it produced 100 feasible, nondominated designs, fitness -6474.640238159466. The original documented two-minute test reported -6474.501; differences are expected for wall-clock search and asynchronous workers. The new quick score is not a historical final-run reproduction. Full execution (70 minutes, seed 2026) remains to be tested and the original exploratory history is outside the complete selected procedure. 
[Compact quick report](reproductions/04-quantum-communications-constellations/main/claude/quick-run-report.zip) · [Verification](reproductions/04-quantum-communications-constellations/main/claude/quick-verification.json).

Source bytes are preserved; the wrappers restore the original directory layout and call the original programs. Reference execution used existing compatible dependency builds, not a clean Conda solve. The original search budgets and observed timings are not controlled performance comparisons.
