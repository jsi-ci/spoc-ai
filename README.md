# AI finds better solutions to hard optimization problems

**Tea Tušar and Jordan N. Cork**  
Department of Intelligent Systems, Jožef Stefan Institute, Ljubljana, Slovenia

Given only a simple prompt, two frontier language models would have won all 12 challenges in ESA’s Space Optimization Competition (SpOC).

**[Study website](https://jsi-ci.github.io/spoc-ai/)** · **[Challenge reports](https://jsi-ci.github.io/spoc-ai/challenges/)** · **[Zenodo experiment archives](https://zenodo.org/records/25509660)**

We investigated whether large language models can independently design, implement and execute sophisticated algorithms for difficult optimization problems. ChatGPT 6.3 Astra Pro and Claude Opus 5.5 Extra each tackled the 12 ESA SpOC challenges in separate sessions, with memory disabled. They were instructed to examine the challenge materials, evaluate locally, avoid competitors’ solutions and not submit to the competition. The emphasis is on the capabilities demonstrated, rather than a comparison under a fixed computational budget.

## Results

- **22 optimization problems** across 12 challenges.
- **44 out of 44** delivered model–problem results validated as feasible, with fitness matching the AI-reported value at its stated precision. All 44 were confirmed by [repeat validation](https://jsi-ci.github.io/spoc-ai/validate/#repeat-results) on a second computer.
- **31 of 44** model–problem results improve on the public best.
- Taking the best result per problem, AI **improves 17, matches 4, and falls short on just 1** of the 22 problems.

The table reports the best validated fitness obtained by either model. Fitness is minimized, including the negative hypervolume used in bi-objective problems. Public reference scores were checked on December 18. The linked problem pages provide the separate model results, algorithm descriptions and search plots.

| Problem | Public best | Best validated fitness | Outcome |
| --- | ---: | ---: | --- |
| [Delivery Scheduling](https://jsi-ci.github.io/spoc-ai/challenges/01-delivery-scheduling/) | −9.593932152 | −9.593937874¹ | Matched |
| [Trappist Tour](https://jsi-ci.github.io/spoc-ai/challenges/02-trappist-tour/) | −5,870,436.818 | **−5,907,097.769046** | Improved |
| [Mine the Belt](https://jsi-ci.github.io/spoc-ai/challenges/03-mining/) | −10.824799 | **−11.396779** | Improved |
| [Quantum Communications Constellations](https://jsi-ci.github.io/spoc-ai/challenges/04-quantum-communications-constellations/) | −6,466.645 | **−6,533.462978** | Improved |
| [Morphing Rovers](https://jsi-ci.github.io/spoc-ai/challenges/05-morphing-rovers/) | 1.856342 | **1.255735** | Improved |
| [Wormhole Transportation Network](https://jsi-ci.github.io/spoc-ai/challenges/06-wormhole-transportation-network/) | 273.335 | **273.249896** | Improved |
| [Programmable Cubes — ISS](https://jsi-ci.github.io/spoc-ai/challenges/07-programmable-cubes/problems/iss/) | −0.99119 | **−0.992452** | Improved |
| [Programmable Cubes — JWST](https://jsi-ci.github.io/spoc-ai/challenges/07-programmable-cubes/problems/jwst/) | −0.981553 | **−0.990903** | Improved |
| [Programmable Cubes — Enterprise](https://jsi-ci.github.io/spoc-ai/challenges/07-programmable-cubes/problems/enterprise/) | −0.986096 | **−0.994376** | Improved |
| [Interferometric Mission — Tiny observatory in DRO](https://jsi-ci.github.io/spoc-ai/challenges/08-interferometric-mission/problems/tiny/) | −0.142857 | −0.142857 | Matched |
| [Interferometric Mission — Large observatory in DRO](https://jsi-ci.github.io/spoc-ai/challenges/08-interferometric-mission/problems/dro/) | −1.92326 | **−1.985128** | Improved |
| [Interferometric Mission — Large observatory in HALO](https://jsi-ci.github.io/spoc-ai/challenges/08-interferometric-mission/problems/halo/) | −1.596074 | **−1.720999** | Improved |
| [Torso Decompositions — Small graph](https://jsi-ci.github.io/spoc-ai/challenges/09-torso-decompositions/problems/small/) | −1,829,919 | **−1,829,923** | Improved |
| [Torso Decompositions — Medium graph](https://jsi-ci.github.io/spoc-ai/challenges/09-torso-decompositions/problems/medium/) | −1,745,122 | **−1,755,492** | Improved |
| [Torso Decompositions — Large graph](https://jsi-ci.github.io/spoc-ai/challenges/09-torso-decompositions/problems/large/) | −5,493,062 | **−5,503,437** | Improved |
| [Keplerian Tomato Traveling Salesperson — Small instance](https://jsi-ci.github.io/spoc-ai/challenges/10-keplerian-tomato-traveling-salesperson/problems/small/) | 101.209 | 111.756015 | Worse |
| [Keplerian Tomato Traveling Salesperson — Medium instance](https://jsi-ci.github.io/spoc-ai/challenges/10-keplerian-tomato-traveling-salesperson/problems/medium/) | 146.402 | **144.705559** | Improved |
| [Keplerian Tomato Traveling Salesperson — Large instance](https://jsi-ci.github.io/spoc-ai/challenges/10-keplerian-tomato-traveling-salesperson/problems/large/) | 272.712 | **238.095718** | Improved |
| [Luna Tomato Advertising](https://jsi-ci.github.io/spoc-ai/challenges/11-luna-tomato-advertising/) | 28 | 28 | Matched |
| [Luna Tomato Logistics — Matching I](https://jsi-ci.github.io/spoc-ai/challenges/12-luna-tomato-logistics/problems/matching-i/) | −33,567.564 | −33,567.564 | Matched |
| [Luna Tomato Logistics — Matching II](https://jsi-ci.github.io/spoc-ai/challenges/12-luna-tomato-logistics/problems/matching-ii/) | −73,805.59 | **−73,865.754** | Improved |
| [Luna Tomato Logistics — Trajectory Matching](https://jsi-ci.github.io/spoc-ai/challenges/12-luna-tomato-logistics/problems/trajectory-matching/) | −522,821.534733 | **−526,064.320449** | Improved |

¹ Delivery Scheduling: the slightly lower numerical fitness comes from floating-point summation order; the achieved physical objective is the same. We count this as a match, not an improvement. Luna Tomato Advertising matches the public-best fleet size; no leaderboard tie-break is inferred. All placements are hypothetical: no solutions were submitted. For multi-problem challenges the combined leaderboard is relevant.

See the [study website](https://jsi-ci.github.io/spoc-ai/) for the full results, timings and insights into the algorithms. The underlying [fitness summary](results/summary.csv), [reported-versus-validated fitness comparison](results/fitness-claims.csv) and [public leaderboard evidence](results/public-best-evidence.json) are included in this repository.

## Code and data

- `challenges/`: AI-developed algorithms, saved solutions, evaluation files and problem-specific documentation.
- `tools/` and `tests/`: shared validation, reproduction, analysis and website utilities.
- `results/`: compact numerical results and plot data.
- `docs/`: website source; see [website development instructions](docs/README.md).
- `prompts/`: the [exact experimental prompts](prompts/PROMPTS.md).

The [Zenodo record](https://zenodo.org/records/25509660) preserves the complete collected AI experiment outputs, including available evaluation logs, large intermediate files, retrospective explanations and prompts. Large data are not required to validate the saved solutions. For historical data restoration, see [data/README.md](data/README.md).

## Validate and reproduce

- [Validate the solutions](https://jsi-ci.github.io/spoc-ai/validate/): check their fitness and feasibility using ESA’s evaluators.
- [Reproduce the solutions](https://jsi-ci.github.io/spoc-ai/reproduce/): rerun the AI-developed algorithms and compare their newly obtained results.

The website gives the commands and platform-specific requirements, including isolated Conda environments. See [REPRODUCIBILITY.md](REPRODUCIBILITY.md) for detailed execution instructions and [SCHEMA.md](SCHEMA.md) for the data conventions.

New execution results stay in the local, Git-ignored `runs/` directory. Original experiment archives, large restored data and local Zenodo preparation files also remain outside Git (`results_all/`, `data/` and `zenodo/`).

## Citation

Tea Tušar and Jordan N. Cork. *Artificial intelligence finds better solutions to hard optimization problems*. 2026. arXiv identifier pending.

Machine-readable citation metadata: [CITATION.cff](CITATION.cff). The dataset can be cited via its [Zenodo record](https://zenodo.org/records/25509660).

## License

The project's own source code is released under the [Mozilla Public License, version 2.0 (MPL-2.0)](LICENSE), unless otherwise noted. ESA and other third-party code and data retain their applicable licenses and notices, including MPL-2.0 and GPL-3.0 where specified. The repository license does not replace these existing terms.

## Acknowledgments and AI disclosure

We acknowledge financial support from the Slovenian Research and Innovation Agency (young researchers program and research core funding No. P2-0209, and project No. GC-0001 “Artificial Intelligence for Science”).

ChatGPT 6.3 Astra Pro and Claude Opus 5.5 Extra were used to develop and execute the optimization algorithms and retrospectively document their own results. ChatGPT 6.2 Sol High was used for the subsequent audit and validation, repository and website preparation, analysis, figures and tables, and manuscript preparation. The authors retain responsibility for the scientific claims and final manuscript.
