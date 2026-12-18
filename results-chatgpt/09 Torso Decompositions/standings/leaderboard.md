# ESA SpOC 3 Torso Decompositions public standings

The public data were retrieved on 18 December 2026 at 20:05:07 UTC and refreshed at 20:17:44 UTC (ESA response timestamps) with identical results. The snapshot in `scores.json` contains only public leaderboard metadata from [ESA’s GraphQL service](https://api.optimize.esa.int/graphql/), fetched using the challenge page’s ascending score order with one best row per user. No decision vectors or implementation details were requested. The leaderboard score is negative hypervolume, so lower scores place higher.

| Official board | Users | Leader | Runner-up |
|---|---:|---:|---:|
| [Small](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/small-graph) | 14 | −1,829,919 | −1,829,917 |
| [Medium](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/medium-graph) | 10 | −1,745,122 | −1,736,698 |
| [Large](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/p/large-graph) | 11 | −5,493,062 | −5,491,042 |
| [Combined](https://optimize.esa.int/challenge/spoc-3-torso-decompositions/About) | Top 10 displayed | 38.444444 | 36.333333 |

The [official competition rules and timeline](https://github.com/esa/SpOC3/blob/main/README.md) award 10 points for first down to 1 for tenth, weighted by 1 for small, 4/3 for medium and 16/9 for large. Higher combined scores win. The competition ended on 30 June 2024 AoE. Public standings also include post-deadline entries.

Run `python compare.py SMALL MEDIUM LARGE` with three positive integer hypervolumes. This adds one hypothetical user to all three boards, moves existing users down as appropriate, and recomputes the combined points. Exact ties are conservatively placed behind existing entries. The script uses the saved snapshot and makes no network requests.
