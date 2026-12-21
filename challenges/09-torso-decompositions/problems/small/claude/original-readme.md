# SpOC 3 Torso Decompositions: results

Run on 21 December 2026 on 2 CPU cores (Intel Xeon, 2.1 GHz), with no GPU. Nothing was submitted to the ESA site.

## Scores and estimated ranking

Scores come from ESA's unmodified evaluation code, run locally. Lower is better. The leaderboards were read at the start and again at the end of the work, and had not changed.

| Problem | This work | Listed 1st | Listed 2nd | Listed 3rd | Lead over 1st | Estimated rank |
|---|---|---|---|---|---|---|
| Small | **-1,829,923** | -1,829,919 | -1,829,917 | -1,829,891 | 4 | 1 |
| Medium | **-1,753,548** | -1,745,122 | -1,736,698 | -1,733,729 | 8,426 | 1 |
| Large | **-5,501,442** | -5,493,062 | -5,491,042 | -5,479,264 | 8,380 | 1 |

**Combined leaderboard:** estimated 1st with 41.111 points; the current leader has 38.444. ESA's page does not state the points rule. I inferred it: (11 - rank) x a weight of 1, 4/3 or 16/9 for small, medium or large. That reproduces the points of all ten users listed.

The (width, t) pairs behind the scores:

- Small, 16 vectors: (0, 1356), (1, 1084), (2, 1068), (3, 1044), (4, 1012), (5, 972), (6, 924), (7, 867), (8, 776), (9, 678), (10, 574), (11, 465), (12, 352), (13, 236), (14, 118), (15, 0)
- Medium, 20 vectors: (8, 1352), (17, 1312), (29, 1270), (41, 1224), (53, 1182), (66, 1133), (78, 1081), (91, 1027), (103, 847), (110, 806), (121, 773), (133, 743), (150, 700), (163, 663), (171, 639), (183, 603), (195, 568), (203, 516), (213, 446), (221, 0)
- Large, 20 vectors: (19, 2279), (42, 2066), (62, 1900), (71, 1715), (89, 1473), (105, 1282), (129, 988), (149, 882), (168, 790), (188, 701), (208, 617), (230, 530), (252, 453), (275, 378), (299, 300), (332, 234), (365, 168), (399, 100), (449, 50), (499, 0)

## Approach

**Objective.** Eliminating vertices in a given order defines an elimination tree, where d(v) is the degree the evaluator sees when v is removed. For a width w, a vertex must go in front of the torso exactly when it, or one of its ancestors in the tree, has d > w. The number of such vertices is t(w). One tree therefore gives a solution for every width, and the hypervolume lost is the sum of t(w) over all widths.

**Search.** Simulated annealing on the tree. The basic move rotates a vertex above its parent, which changes only two degrees, so it is scored incrementally in about 1 microsecond. Long jumps chain many rotations and pick the stopping point with probability proportional to exp(-cost/T).

**Start.** A min-degree order, then re-rooting: the same decomposition is re-ordered to end at different vertices, and the best is kept. This matters because the hard parts of the graph must sit at the bottom of the tree.

**Twin reduction.** Vertices with identical closed neighbourhoods are merged into one weighted node, and within each removed part at most one such group is split at the torso boundary.

**Portfolio.** Runs target all selected widths, a band of adjacent widths, or a single width. The archive keeps the best order for every width, and a dynamic programme picks the best 20 widths.

### Small
Eight square grids (8x8 to 15x15) joined by trees. Every width from 0 to 15 fits within the 20 points, so each width is optimised on its own. In the final solution, for every grid of side k and every width 2 <= w < k, the torso keeps exactly 1 + w(w+1)/2 grid vertices, plus one more when w = k-1. Independent restarts and a separate search on each grid found nothing better. This suggests the result is optimal, but it is not a proof.

### Medium
502 twin pairs and 5 groups of four reduce 1,399 vertices to 882 nodes. This is the most rugged of the three: separate runs settle in different optima, and merging two independent lineages gave the last large gain. Further improvement is likely with more computing time.

### Large
Three disjoint cliques of 300, 400 and 500 vertices plus 1,226 low-degree vertices. At most w+1 vertices of a clique can stay in a torso of width w. All six selected points with w >= 299 meet that lower bound exactly, so only the points below 299 could still improve.

## Time (measured wall clock)

| Phase | From | To | Duration |
|---|---|---|---|
| Research: challenge pages, evaluator, data, environment | 09:00:36 | 09:06:40 | 0:06:04 |
| Implementation, up to launch of the main optimiser | 09:06:40 | 09:24:08 | 0:17:28 |
| Optimisation, with further development in parallel | 09:24:08 | 11:58:28 | 2:34:20 |
| Official scoring, logs, report, packaging | 11:58:28 | 12:00:40 | 0:02:12 |
| **Total** | 09:00:36 | 12:00:40 | **3:00:04** |

The first logged optimisation run started at 09:12:09, during the implementation phase.

## Evaluation logs

Rows: small 87, medium 125, large 80. Each row is one complete vertex order produced by the optimiser, scored at every width. It gives the evaluation number, elapsed seconds since that problem's first run, parameters, a reference to the stored order, and the resulting scores. The orders are in `evaluated_orders_*.npz`.

What the logs do not contain:

- **Individual annealing moves.** About 24 billion were scored incrementally. Each row gives the number of moves for its run, not the moves themselves.
- **Early prototypes and speed tests.** About 20 trial runs on small before logging existed, plus kernel benchmarks, were not recorded.
- **Interrupted runs.** Runs stopped when I relaunched the optimiser, and one large run that failed a degree-limit check, left no row.
- **Per-grid searches on small.** These solve parts of the graph, not full solutions. Their summary is in `small/block_search_log.txt`.

`lineage` 2 marks the independent second search. Its archive score refers to its own archive until the merge.

## Access problems

- The workspace shell could not reach ESA's site. I read the pages, evaluators and graph files through a web-fetching service instead. The graph files match ESA's GitHub copies exactly.
- I did not open the GitHub discussions, competitors' code or any published solution to this challenge.

## Running the code

```
pip install -r requirements.txt
python src/run_small.py 120 1            # small:  seconds, seed
python src/optimize.py medium 3600 1     # medium: seconds, seed
python src/optimize.py large 3600 1      # large:  seconds, seed
python src/official_check.py medium      # writes the submission file and scores it with ESA's code
```

The package includes the final archives in `runs/`, so these commands continue from the best results. Delete `runs/` to start from nothing. From an empty start, one test run of each gave small -1,829,923 in 86 s, large -5,494,989 in 190 s and medium -1,740,365 in 205 s. The final medium and large results came from several runs with different seeds, so one run will not reproduce them exactly; the seeds and settings are in the logs.
