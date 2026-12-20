# Programmable Cubes

All three final vectors received complete typed matches from ESA’s local evaluators. The individual scores are minimized. Each would rank first against the eight public entries on its board at **19:29:10 UTC on 18 December 2026**. No submission was made.

| Problem | Correct cubes | Commands | Local fitness | Public leader | Projected rank |
|---|---:|---:|---:|---:|---:|
| [ISS](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/p/iss) | 148 / 148 | 347 | −0.992452087008 | −0.991190476190 | 1 |
| [JWST](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/p/jwst) | 643 / 643 | 1,910 | −0.990902740741 | −0.981553044444 | 1 |
| [Enterprise](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/p/enterprise) | 1,472 / 1,472 | 3,906 | −0.994376338028 | −0.986096338028 | 1 |

The [challenge](https://optimize.esa.int/challenge/spoc-3-programmable-cubes/About) awards 10, 9, …, 1 points to the first ten positions, multiplied by 1, 4/3 and 16/9 respectively. Inserting all three scores gives **41.1111 points and projected first overall**. The pre-insertion leader has 36.0. The calculations use ESA’s public score feed and [ranking code](https://optimize.esa.int/static/js/6.66e39f93.chunk.js), with a dated copy of the scores in the archive. Ranks are estimates. The search provides no proof of optimality.

## How the paths were found

**ISS.** Search from the initial and target layouts at the same time. A beam keeps promising pairs of layouts and updates a minimum-cost assignment within each cube type after a move. The cost favors short remaining distances and penalizes trapped cubes and conflicts. A graph search identifies cubes whose removal would disconnect the structure. Once the layouts coincide by type, invert and reverse the target-side commands.

**JWST and Enterprise.** For these larger structures, search for positions that equal-type cubes can reach from both sides. Breadth-first search finds short legal routes. Prices from a minimum-cost assignment help avoid consuming a cube that would be expensive to replace. Moves that block other cubes cost extra. If matching stalls, the planner moves nearby obstacles to open a passage. It then joins the two paths by position.

**Path shortening.** Remove one cube’s trajectory and let the other commands define a changing surface. Dynamic programming finds a shorter route through that sequence of surfaces. A cube already at another same-type cube’s destination can take its place, saving a command. The Python optimizer alternates time direction, adjusts the time window, and retains tied paths so a later pass can find a different shortcut.

## Checks and records

I used ESA’s problem pages, rule text, data files, move tables, evaluation modules, dependencies, and non-solution material from its repository and four tutorials. I excluded example solutions, competitor methods and discussions. All required evaluation inputs and public scores were accessible.

The three CSVs contain **4,200 search evaluations** and **3,761 verification calls**, including repeats. Every search candidate was scored by ESA’s unmodified Python evaluator either directly or in a separate replay. All match counts agreed and all scores agreed to within 1e-13. A separate command-by-command check accepted every one of the 6,163 final commands. During development a JWST search bound triggered an assertion after three logged evaluations in one run. I corrected the bound and continued from that run’s best valid path.
