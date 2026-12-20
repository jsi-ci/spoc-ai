# Enterprise — Programmable Cubes

[Web report](../../../../docs/challenges/07-programmable-cubes/problems/enterprise/index.html) · [Challenge overview](../../README.md)

ChatGPT's independently verified official fitness is **-0.994376338028169**, with 1,472/1,472 typed matches and 3,906 legal commands. The archived public best was -0.986096338028169 (December 18; estimated first place). Claude is pending.

See [the original method](chatgpt/original-approach.md), [retrospective](chatgpt/explanations.md), [verification](chatgpt/official-verification.json), and [log audit](chatgpt/log-audit.json).

After installing the shared Conda environment from the [challenge overview](../../README.md), from the repository root:

```sh
python tools/verify.py 07-programmable-cubes --model chatgpt --problem enterprise
python tools/optimize.py 07-programmable-cubes chatgpt --problem enterprise
```

The fresh-data driver produced 4,144 legal commands and official fitness -0.9940336776212834. It did not recover the archived winning sequence. The final-stage diagnostic recovered the identical original sequence starting from the previously optimized path:

```sh
python tools/optimize.py 07-programmable-cubes chatgpt --problem enterprise --decisive
```

This last command is a conditional refinement test, not a full reconstruction. The [challenge timing record](../../timing-chatgpt.json) covers the entire three-problem session.
