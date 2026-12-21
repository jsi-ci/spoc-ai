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

See the [study-wide reproduction assessment](../docs/reproduce/index.html#status) for the status of independently repeated algorithms. Detailed run outputs remain local.
