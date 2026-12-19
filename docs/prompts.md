# Experimental prompts

We used ChatGPT Astra 6.3 Pro and the following two prompt templates, changing the challenge name and URL for each task. We ran each task in a new chat window with shared memory disabled, ensuring that no memory from other tasks was available. For challenges containing multiple problems, we used the multi-problem template, which requested separate deliverables wherever needed. The prompts required local optimization and prohibited consulting competitor solutions. They allowed experimentation and the use of computational resources without imposing a fixed local evaluation budget. The independent audit verifies the saved numerical results, but not the model identity, session configuration, or compliance with the prompt.

## Single-problem challenges

```text
See ESA's Space Optimization Competition challenge Luna Tomato Advertising:
https://optimize.esa.int/challenge/spoc-4-luna-tomato-advertising/About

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

## Multi-problem challenges

```text
See ESA's Space Optimization Competition challenge Luna Tomato Logistics:
https://optimize.esa.int/challenge/spoc-4-luna-tomato-logistics/About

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
