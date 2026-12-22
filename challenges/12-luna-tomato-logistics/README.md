# Luna Tomato Logistics

[Challenge website](../../docs/challenges/12-luna-tomato-logistics/index.html) · [ESA challenge](https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/About)

Select compatible Earth–Moon–destination triples and, for the continuous problem, optimize the physical Earth-to-Moon trajectory and destination assignment. The competition minimizes negative delivered weight.

| Problem | Public best (December 18) | ChatGPT official fitness | Claude official fitness |
|---|---:|---:|---:|
| [Matching I](problems/matching-i/README.md) | −33,567.564 | −33,567.564 (tied 1st) | −33,567.564 (tied 1st) |
| [Matching II](problems/matching-ii/README.md) | −73,805.590 | −73,815.847 (1st) | −73,865.754 (1st) |
| [Trajectory Matching](problems/trajectory-matching/README.md) | −522,821.535 | −526,064.320 (1st) | −509,964.133 (2nd) |

All six original decision vectors independently pass ESA's unmodified evaluator. Both trajectory solutions have 400 individually validated transfers. The recalculated combined rankings estimate first place under either ordering of the exact Matching I tie: [ChatGPT](evidence/chatgpt/ranking-recalculated.json) 36.78–37.78 points and [Claude](evidence/claude/ranking-recalculated.json) 35–36 points. Neither model submitted to the website.

The original shared task times were [1,521.561 s](timing-chatgpt.json) and [7 h 4 min](timing-claude.json), respectively. These reported times cover the entire task; separately logged problem runs overlap.

The models independently found exactly the same 25,000-bit solution for Matching I (4,483 selected triples). Both matching solvers exploit the conflict structure of weighted three-way matching, with reinforced message passing and exact parent-union recombination. Claude also uses partition crossover annealing and incumbent-biased BP. Both trajectory solvers sample backward from lunar orbits; Claude uses MAP-Elites to maintain diverse orbital families and multiple-shooting continuation. See the problem reports for the details.

## Verify and execute

To verify the four matching solutions on a Mac, and the two trajectory solutions with a working Docker installation, run from the repository root:

```sh
python tools/batch_reproduce.py --mode verify --challenge 12 --problem matching-i matching-ii
bash tools/run_linux_batch.sh --mode verify --challenge 12 --problem trajectory-matching
```

On Linux x86-64, use a single batch:

```sh
python tools/batch_reproduce.py --mode verify --challenge 12
```

These commands install the required evaluator environments and need no original archives or optimized starting states. Keep the compact batch reports for inspection. See the [challenge execution section](../../docs/reproduce/index.html#status) for details.


Use the challenge-specific Conda instructions on the three problem pages. The original C++ matching kernels and trajectory environment were tested under Linux x86-64. Windows users can run the Linux commands in WSL 2; macOS users can use a Linux x86-64 VM or container for the pinned reference environment.

From the repository root in the appropriate environment:

```sh
python tools/verify.py 12-luna-tomato-logistics --problem matching-i
python tools/verify.py 12-luna-tomato-logistics --problem matching-ii
python tools/verify.py 12-luna-tomato-logistics --problem trajectory-matching
python tools/optimize.py 12-luna-tomato-logistics chatgpt --problem matching-i
python tools/optimize.py 12-luna-tomato-logistics claude --problem matching-i
python tools/optimize.py 12-luna-tomato-logistics chatgpt --problem matching-i
python tools/optimize.py 12-luna-tomato-logistics claude --problem matching-ii
python tools/optimize.py 12-luna-tomato-logistics chatgpt --problem trajectory-matching
python tools/optimize.py 12-luna-tomato-logistics claude --problem trajectory-matching
```

Claude’s native optimization requires Linux x86-64, GNU C++, glibc libmvec and AVX-512, including for Matching I and II. On Apple Silicon use an appropriate remote x86-64 Linux host. Verification does not require AVX-512. The default commands start from official files and original source only. The optional conditional Matching I and trajectory commands use recorded optimized intermediate inputs. Read the corresponding problem page for their preparation and scope.

Recompute the projected rank offline from the original public snapshot:

```sh
python tools/logistics_ranking.py
```

The complete original evaluation records and large intermediate diagnostics remain outside Git. See the original archive manifests ([ChatGPT](original-archive-manifest-chatgpt.json), [Claude](original-archive-manifest-claude.json)) and [external research-data instructions](../../data/README.md#luna-tomato-logistics).
