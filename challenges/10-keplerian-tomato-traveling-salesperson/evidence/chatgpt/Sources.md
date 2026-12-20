# Official materials

Checked 18 December 2026. The public rankings were read from the interactive ESA pages. Only their scores, identities and displayed positions were used. No existing routes or solution descriptions were consulted.

- [Challenge description, dependencies, problem list and combined standings](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/About)
- [ESA competition rules and scoring](https://github.com/esa/SpOC4#scoring-and-winner-selection)
- [ESA SpOC4 challenge directory, README and utility](https://github.com/esa/SpOC4/tree/e4276399b51852e6f1c08c2d0c133bd13f8f967a/Challenge%202%20Keplerian%20Tomato%20Traveling%20Salesperson%20Problem)
- [Official JSON helper](https://api.optimize.esa.int/data/tools/submission_helper.py) inspected for format only

| Instance | Live public board | ESA Python evaluator | ESA platform data |
|---|---|---|---|
| Small | [Small](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/p/small) | [small.py](https://api.optimize.esa.int/media/problems/spoc-4-keplerian-tomato-traveling-salesperson-small-1782203910047.py) | [easy.kttsp](https://api.optimize.esa.int/data/spoc4/kttsp/problems/easy.kttsp) |
| Medium | [Medium](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/p/medium) | [medium.py](https://api.optimize.esa.int/media/problems/spoc-4-keplerian-tomato-traveling-salesperson-medium-1782203984713.py) | [medium.kttsp](https://api.optimize.esa.int/data/spoc4/kttsp/problems/medium.kttsp) |
| Large | [Large](https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/p/large) | [large.py](https://api.optimize.esa.int/media/problems/spoc-4-keplerian-tomato-traveling-salesperson-large-1782204009564.py) | [hard.kttsp](https://api.optimize.esa.int/data/spoc4/kttsp/problems/hard.kttsp) |

The platform evaluators are included unchanged in `esa_sources/`. Their relative data paths resolve to the website files. The repository copies are under `esa_sources/github/`, with the ESA repository license at `esa_sources/LICENSE`. The two sets of orbital rows are numerically identical. They differ in line endings and the minimum flight duration in two headers.

| Minimum flight in days | Website | GitHub | Enforced |
|---|---:|---:|---:|
| Small | 0.001 | 0.001 | 0.001 |
| Medium | 0.001 | 0.01 | 0.01 |
| Large | 0.001 | 0.0006944444444444445 | 0.001 |

The repository plotting utility expected six header fields, while the actual files have eight. The evaluator parses all eight. The README and website also use different descriptions of the final orbital element. The implementation follows PyKEP 2.x propagation as called by the official evaluator. The referenced example solutions were unnecessary and were not accessed. The linked [ESA event news page](https://www.esa.int/gsp/ACT/news/spoc-2026/) returned HTTP 404. The specific problem pages, rule text, evaluation programs, instance files and public standings were accessible. Full-precision public times and a server-side ranking of these local results were unavailable.
