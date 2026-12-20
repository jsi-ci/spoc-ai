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

## Fresh-data execution

**ChatGPT: exact reproduction of the delivered complete selected branch.** The original byte-identical `solve.py --jobs 6` ran in an empty run directory with only the original source files, official evaluator and catalogue. It regenerated the dense (24,637,002 directed arcs) and expanded (50,075,862 arcs) transfer graphs, including their reverse caches. The selected optimization branch finished in 138.652 s measured wall-clock time, including wrapper staging and evaluation, on Linux x86-64 with GCC 14.2.0, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, and the legacy PyKEP 2.6.4 binary. All 26 source hashes and the two official input hashes checked. The exact active asteroid order, arrival/stay schedule and official fitness were reproduced; difference 0. No historical graph or optimized pool was copied into the execution directory. [Compact report](reproductions/03-mining/main/chatgpt/full-run-report.zip) · [Independent report verification](reproductions/03-mining/main/chatgpt/full-verification.json).

This is reproduction of the complete selected optimization algorithm. The historical exploratory parameter search that led to selecting this branch is a separate process and is not reconstructed. The 138.652 s replay time is not a replacement for the original LLM task or optimization timing.

**Claude:** The delivered entry point regenerates the transfer table and initial routes. It consolidates the historical two populations and merge into one population search, with different time budgets. The chronological full winning execution cannot be recovered exactly: intermediate populations, early source revisions, and some logs are missing and the search was time-limited and asynchronous. A fresh full run of the delivered code can be launched using the documented environment and parameters, but remains untested. The original `solve.py --nproc 2 --quick` independently completed in 537.409 s measured by the wrapper (535 s reported by the original program) using Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, Numba 0.68.1 and PyKEP 2.6.4 in a Linux x86-64 environment. It passed the original physics test (1,183 usable test transfers, maximum Δv discrepancy 1.40 × 10⁻⁷ m/s), regenerated the reduced transfer table and completed all original stages, logging 53,082 evaluations in this new run. The exported 50-stop route independently scored -10.86286346586409, feasible and slightly better than the leaderboard baseline. This is a reduced-budget software validation, not a reconstruction of the original score. [Compact report](reproductions/03-mining/main/claude/quick-run-report.zip) · [Verification](reproductions/03-mining/main/claude/quick-verification.json). No new optimization stages or parameters were invented. The original Conda environment specifications are supplied; actual runs here used a compatible existing Linux environment rather than independently solving the environment files.
