# Timing record

All times below are UTC on 18 December 2026. The first clock reading was 19:34:34.345000 at the start of research. The research and implementation boundary was 19:37:02.734000. The last original search run finished at 19:45:36.690976. Elapsed time to that point was 662.346 seconds.

| Activity through the end of the search | Measured wall seconds |
|---|---:|
| Initial research and access to official materials | 148.389 |
| Implementation, environment setup and analysis between searches | 407.798 |
| Active original optimization, counting overlapping runs once | 106.159 |

The breakdown assigns each wall-clock interval once. Exploration and changes to code continued between batches. From the start of implementation to the last search, intervals with one or more active searches count as optimization. The remainder counts as implementation and experiment analysis. This is wall time, independent of how many CPU cores were in use.

| Search start | Last worker end | Seconds |
|---|---|---:|
| 19:38:48.960747 | 19:38:48.966545 | 0.005798 |
| 19:40:40.853027 | 19:40:50.704748 | 9.851721 |
| 19:40:52.629056 | 19:41:04.021496 | 11.392440 |
| 19:41:46.486859 | 19:42:00.178226 | 13.691367 |
| 19:42:17.583314 | 19:42:24.402241 | 6.818927 |
| 19:42:48.291984 | 19:42:57.526252 | 9.234269 |
| 19:43:19.898417 | 19:43:27.469147 | 7.570730 |
| 19:44:02.733766 | 19:44:12.181247 | 9.447481 |
| 19:44:12.919173 | 19:44:27.849265 | 14.930093 |
| 19:44:56.382715 | 19:45:07.513914 | 11.131199 |
| 19:45:24.606029 | 19:45:36.690976 | 12.084947 |

The original runs used 0.005798487 seconds of measured Tiny search time, 45.022093 seconds of Large DRO search time and 84.479628 seconds of Large HALO search time. The two large searches overlapped.

The three official replay batches together took 95.624 seconds after evaluator initialization. They overlapped some searches and are not additive to this table. The separate clean-environment reproduction took 63.297 seconds from the first Tiny timer through the final HALO check. It repeated 75,994 search scores, matching all original grids, scores and final float vectors. It is included in verification time, separate from the original optimization.

The accompanying standalone Markdown report records the full time through packaging and verification of the ZIP.
