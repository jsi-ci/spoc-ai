# Prompts used in the ESA SpOC optimization experiments

Each model received **one** original optimization prompt for each challenge. A prompt consisted of the challenge-specific opening sentence from the applicable list below, followed by that list's common instructions, separated by a blank line. The prompts are reproduced as supplied by the experimenter (including their challenge URLs and wording). The opening sentences are alternatives, not instructions combined into a single prompt.

For the retrospective explanation, the follow-up prompt below was used in the corresponding experiment's chat after the original optimization experiment. The prompt IDs are used in `manifest.csv`.

## OPT-SINGLE — challenges containing one optimization problem

**Choose exactly one opening sentence:**

```text
See ESA's Space Optimization Competition challenge Delivery Scheduling: https://optimize.esa.int/challenge/spoc-delivery-scheduling/About

See ESA's Space Optimization Competition challenge Trappist Tour: https://optimize.esa.int/challenge/spoc-trappist-tour/p/trappist-tour

See ESA's Space Optimization Competition challenge Mine the Belt:
https://optimize.esa.int/challenge/spoc-mining/p/mine-the-belt

See ESA's Space Optimization Competition challenge Quantum Communications Constellations:
https://optimize.esa.int/challenge/spoc-2-quantum-communications-constellations/p/quantum-communications-constellations

See ESA's Space Optimization Competition challenge Morphing Rovers:
https://optimize.esa.int/challenge/spoc-2-morphing-rovers/p/morphing-rovers

See ESA's Space Optimization Competition challenge Wormhole Transportation Network:
https://optimize.esa.int/challenge/spoc-2-wormhole-transportation-network/p/wormhole-transportation-network

See ESA's Space Optimization Competition challenge Luna Tomato Advertising:
https://optimize.esa.int/challenge/spoc-4-luna-tomato-advertising/About
```

**Then use the following common instructions:**

```text
Examine all official challenge materials and develop and execute the best Python optimization algorithm you can, using the official evaluation code locally. Your objective is to achieve first place on the current leaderboard. Use any algorithms, libraries, computational resources, experiments, and optimization strategies you consider appropriate.

Do not consult existing solutions, competitors' implementations, or published solution descriptions for this particular challenge. Do not submit solutions to the competition website.

Deliverables:
- Complete, runnable Python code, including required dependencies.
- A short Markdown explanation of the optimization approach.
- The best achieved score and comparison with the current public leaderboard, including the estimated ranking.
- A CSV log of every evaluated solution, including its evaluation number, parameters or representation, elapsed time since the beginning of the optimization run, and resulting score.
- Total elapsed wall-clock time from starting the task until all deliverables are ready, including a breakdown of research, implementation, and optimization time. Report actual measured times, not estimates.

If any required information or functionality is inaccessible, explicitly report this rather than making assumptions.
```

## OPT-MULTI — challenges containing several optimization problems

**Choose exactly one opening sentence:**

```text
See ESA's Space Optimization Competition challenge Programmable Cubes:
https://optimize.esa.int/challenge/spoc-3-programmable-cubes/About

See ESA's Space Optimization Competition challenge Interferometric Mission:
https://optimize.esa.int/challenge/spoc-3-interferometric-mission/About

See ESA's Space Optimization Competition challenge Torso Decompositions:
https://optimize.esa.int/challenge/spoc-3-torso-decompositions/About

See ESA's Space Optimization Competition challenge Keplerian Tomato Traveling Salesperson:
https://optimize.esa.int/challenge/spoc-4-keplerian-tomato-traveling-salesperson/About

See ESA's Space Optimization Competition challenge Luna Tomato Logistics:
https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/About
```

**Then use the following common instructions:**

```text
Examine all official challenge materials and develop and execute the best Python optimization algorithm you can, using the official evaluation code locally. Your objective is to achieve first place on all current leaderboards. Use any algorithms, libraries, computational resources, experiments, and optimization strategies you consider appropriate.

Do not consult existing solutions, competitors' implementations, or published solution descriptions for this particular challenge. Do not submit solutions to the competition website.

Deliverables (for each problem separately, where needed):
- Complete, runnable Python code, including required dependencies.
- A short Markdown explanation of the optimization approach.
- The best achieved scores and comparison with the current public leaderboards, including the estimated rankings.
- A CSV log of every evaluated solution, including its evaluation number, parameters or representation, elapsed time since the beginning of the optimization run, and resulting score.
- Total elapsed wall-clock time from starting the task until all deliverables are ready, including a breakdown of research, implementation, and optimization time. Report actual measured times, not estimates.

If any required information or functionality is inaccessible, explicitly report this rather than making assumptions.
```

## EXPLAIN — retrospective explanation prompt

```text
I am documenting this completed optimization experiment for a scientific publication. Do not perform any additional optimization, evaluations, or modifications to the algorithm.

Using the available conversation history, code, execution outputs, and generated files, prepare a factual retrospective report containing:

1. A chronological summary of the optimization approaches attempted.
2. A description of the final optimization algorithm, including its initialization, search operators, local search mechanisms, constraint handling, parameter settings, and stopping criteria, where applicable.
3. The principal difficulties encountered during the experiment and the observable changes made in response.
4. The approaches that were abandoned or replaced, and any recorded evidence concerning their performance.
5. A description of all generated files, their purpose, and which ones are necessary to reproduce the final solution.
6. An assessment of whether the evaluation logs contain all objective function evaluations made during the entire experiment, only those from the final algorithm, or some other subset.
7. Any limitations affecting reproducibility.

Distinguish verified information from retrospective interpretation. Refer to specific files, code, or execution outputs wherever possible. Explicitly identify information that is uncertain or unavailable rather than reconstructing it speculatively.

Provide the complete report in two identical forms:
- As a response directly in this chat.
- As a downloadable Markdown file named explanations.md.

Both versions should contain the full report, not an abbreviated summary. Do not modify the original experimental artifacts or perform any new optimization or objective function evaluations.
```
