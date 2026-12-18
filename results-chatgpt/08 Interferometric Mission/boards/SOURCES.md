# ESA standings

The public [challenge page](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/About) renders its standings in JavaScript. The accompanying snapshot represents the public best score per user in ESA’s returned order. User IDs were replaced with sequential integers consistent across boards. The included GraphQL request selects scores, timestamps, user IDs and problem metadata only. It never requests participant vectors or code.

- [Tiny DRO](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/tiny-observatory-in-dro)
- [Large HALO](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/large-observatory-in-halo)
- [Large DRO](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/p/large-observatory-in-dro)
- [ESA challenge display and points formula](https://optimize.esa.int/static/js/6.66e39f93.chunk.js)
- [ESA problem leaderboard rendering](https://optimize.esa.int/static/js/10.5e92154d.chunk.js)
- [ESA public data service](https://api.optimize.esa.int/graphql/)

Run `python estimate.py` for current points from the saved snapshot or supply three scores as command-line arguments in the order listed above to simulate a new entry. Individual leaderboards minimize the objective and number rows consecutively. A tie earns the same numerical score, but ESA renders separate places. The estimate puts new exact ties last among equal scores, consistent with the chronological order observed for the seven tiny DRO ties. Future tie ordering cannot be guaranteed.

For each board, the first ten rows earn 10 through 1 points multiplied by the difficulty weight. The respective weights are 1 for Tiny DRO, 16/9 for Large HALO and 4/3 for Large DRO. When estimating the combined points, the new entry shifts existing rows down before summation. The combined table sorts in descending points. A new copy of the public scores can be obtained with `python retrieve.py`. The default destination is `refreshed.json` in the current directory and no existing file is overwritten.
