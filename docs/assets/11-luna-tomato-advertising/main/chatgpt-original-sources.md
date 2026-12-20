# ESA inputs

The local evaluator and all three orbit tables are unchanged. The file names and paths in this package let the evaluator resolve its data dependencies. Their Git blob hashes match the [official challenge directory](https://github.com/esa/SpOC4/tree/e4276399b51852e6f1c08c2d0c133bd13f8f967a/Challenge%203%20Luna%20Tomato%20Advertising) at the recorded commit. The repository's GPL-3.0 license is bundled. The optimizer source in this package is also provided under GPL-3.0.

- [Challenge description](https://optimize.esa.int/challenge/spoc-4-luna-tomato-advertising/About)
- [Problem and public rankings](https://optimize.esa.int/challenge/spoc-4-luna-tomato-advertising/p/tie-breaker)
- [ESA Python evaluator](https://api.optimize.esa.int/media/problems/spoc-4-luna-tomato-advertising-tie-breaker-1774861966944.py)
- [DRO table](https://api.optimize.esa.int/data/spoc4/cmc/db_dro.txt), [Lyapunov table](https://api.optimize.esa.int/data/spoc4/cmc/db_lyap.txt) and [axial table](https://api.optimize.esa.int/data/spoc4/cmc/db_axial.txt)
- [Official rules and deadline](https://www.esa.int/gsp/ACT/news/spoc-2026/)

The public website renders its content using JavaScript. The files under `reference/` retain responses from the same public GraphQL service the site uses. The ranking request retained only scores and dates for the first entry per user in ascending score order. No competitor solution vectors or descriptions were requested. The optional target-signal illustration linked from the challenge README at `assets/morse-code-signal.png` returned HTTP 404. The official evaluator supplies the actual 2,710 target samples, which were accessible in full.

The implementation uses the phase expressions in the Python evaluator. In particular, its second train uses the phase plus π divided by the second frequency. The optimizer does not replace that expression with the first train shifted by half a period. The default message includes its leading and trailing spaces.
