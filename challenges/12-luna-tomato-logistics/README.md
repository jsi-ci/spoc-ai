# Luna Tomato Logistics

[Challenge website](../../docs/challenges/12-luna-tomato-logistics/index.html) · [ESA challenge](https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/About)

Select compatible Earth–Moon–destination triples and, for the continuous problem, optimize the physical Earth-to-Moon trajectory and destination assignment. The competition minimizes negative delivered weight.

| Problem | ChatGPT official fitness | Public best (December 18) | Estimated rank |
|---|---:|---:|---|
| [Matching I](problems/matching-i/README.md) | −33,567.564 | −33,567.564 | Joint first by score |
| [Matching II](problems/matching-ii/README.md) | −73,815.847 | −73,805.590 | 1 |
| [Trajectory Matching](problems/trajectory-matching/README.md) | −526,064.320449 | −522,821.534733 | 1 |

All three original vectors independently pass ESA's unmodified evaluator. Matching I and II's 7,788 full evaluation records reproduced exactly. For Trajectory Matching, all six complete vectors match their archived hashes and arithmetic scores; the winning plan was independently validated on all 400 transfers. Claude is pending.

The [recalculated combined points](evidence/chatgpt/ranking-recalculated.json) give estimated first place under either ordering of the exact Matching I tie (36.777778–37.777778 points). The original shared task wall time, including packaging according to the retrospective, was 1,521.561 s. See [timings](timing-chatgpt.json).

## Verify and execute

Use the challenge-specific Conda instructions on the three problem pages. The original C++ matching kernels and trajectory environment were tested under Linux x86-64. Windows users can run the Linux commands in WSL 2; macOS users can use a Linux x86-64 VM or container for the pinned reference environment.

From the repository root in the appropriate environment:

```sh
python tools/verify.py 12-luna-tomato-logistics --model chatgpt --problem matching-i
python tools/verify.py 12-luna-tomato-logistics --model chatgpt --problem matching-ii
python tools/verify.py 12-luna-tomato-logistics --model chatgpt --problem trajectory-matching
python tools/optimize.py 12-luna-tomato-logistics chatgpt --problem matching-i
python tools/optimize.py 12-luna-tomato-logistics chatgpt --problem matching-ii
python tools/optimize.py 12-luna-tomato-logistics chatgpt --problem trajectory-matching
```

The default commands start from official files and original source only. The optional conditional Matching I and trajectory commands use recorded optimized intermediate inputs. Read the corresponding problem page for their preparation and scope.

Recompute the projected rank offline from the original public snapshot:

```sh
python tools/logistics_ranking.py
```

The complete original evaluation records and large intermediate diagnostics remain outside Git. See the [original archive manifest](original-archive-manifest-chatgpt.json) and [external research-data instructions](../../data/README.md#luna-tomato-logistics).
