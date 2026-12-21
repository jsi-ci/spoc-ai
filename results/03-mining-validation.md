# Mine the Belt — independent validation

## Original input and solutions

Both supplied model archives contain an identical official evaluator and asteroid catalogue. The evaluator's SHA-256 is `51cc148f83585066d2202d4fc18e44484013076acac24931aff53176ca26c892`; the catalogue's is `3f11d48047989efc28d1a7a3faa900a6706ee860e4aa9fd515974f05da784df3`. The [provenance manifest](../challenges/03-mining/problems/main/provenance-manifest.json) maps preserved original files to repository paths. The original source bytes are retained. The official evaluator is unmodified.

Using the Linux x86-64 PyKEP 2.6.4 binary (Python 3.12.16 and NumPy 2.3.5), both official results exactly matched the original reported values. A separate leg-by-leg calculation checks the entire route, including the full vector bounds and unique integer asteroid permutation, minimum flight and stay lengths, nonnegative arrival fuel, material collection and deadline. It agrees exactly with the official fitness.

| Measure | ChatGPT | Claude |
|---|---:|---:|
| Official fitness | -11.046300325581022 | -11.396779161129944 |
| Minimum fuel reserve on arrival (m/s) | 0.0194095383 | 0.0100019277 |
| Final arrival day | 1826.9999994764 | 1826.9999989985 |
| Final stay (days) | 25.7949721897 | 26.0803334627 |
| Diagnostic fitness, counting harvest through day 1827 | -10.18646794033 | -10.5274347458 |

The official evaluator credits the final stay provided the arrival is by day 1827. Both routes meet its implemented constraints; both finish mining after the arrival deadline. The diagnostic only clips material harvest and must not be used as an official leaderboard comparison.

## Historical evaluation logs

See [log audit](03-mining-log-audit.json), [derived convergence](03-mining-convergence.csv), and the [problem report](../challenges/03-mining/problems/main/README.md). ChatGPT logs 12,169 official-wrapper evaluations (10,576 distinct full schedules); its final schedule first appears at record 9,523 and is repeated at 11,270 and 12,169. Claude logs 1,520,238 route scores (995,246 distinct visiting orders, seven official-check rows); continuous schedule parameters are absent, and the score is rounded. Its final order and rounded best occur at record 1,475,879. Logged rows must not be compared as equivalent computational work. Complete original log bytes are checkable via the data manifest; the historical full-precision final fitness is derived from the decision vector, not rounded log records.

See the [study-wide reproduction assessment](../docs/reproduce/index.html#status) for the status of independently repeated algorithms. Detailed run outputs remain local.
