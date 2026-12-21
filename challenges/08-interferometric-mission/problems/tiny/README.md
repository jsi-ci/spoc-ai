# Tiny DRO — Interferometric Mission

[Web report](../../../../docs/challenges/08-interferometric-mission/problems/tiny/index.html) · [Challenge overview](../../README.md)

ChatGPT's independently verified official fitness is **-0.1428571428571428** (archived public best: -0.1428571428571428, December 18; joint first by score; proven optimum). The formation uses 5 satellites and 30 continuous variables. Visible satellite counts are 5, 5, 5; distinct nonzero baselines across the three planes at each observation are 30, 30, 30. Claude's independently verified fitness is **-0.142857142857143**; it matches the proven optimum.

See [the original method](chatgpt/original-approach.md), [retrospective](chatgpt/explanations.md), [verification](chatgpt/official-verification.json), and [log audit](chatgpt/log-audit.json).

After installing and activating the reference Conda-bootstrapped environment described in the [challenge overview](../../README.md), from the repository root:

```sh
python tools/verify.py 08-interferometric-mission --model chatgpt --problem tiny
python tools/optimize.py 08-interferometric-mission chatgpt --problem tiny
```

The unchanged fresh search reproduced the exact grid, decision vector and official fitness. Its selected chain (tiny) produced 7 evaluation records, each matching the historical search record. The original exploratory runs outside this chain are not reproduced. The [challenge timing record](../../timing-chatgpt.json) covers the entire three-problem session.

## Claude

Fresh execution of the documented 10-second SA command reached the identical mathematical optimum and a different feasible state vector. The original winning trace used an earlier SA engine.

[Original method](claude/original-readme.md) · [Retrospective](claude/explanations.md) · [Verification](claude/official-verification.json) · [Log audit](claude/log-audit.json).

```sh
python tools/verify.py 08-interferometric-mission --model claude --problem tiny
python tools/optimize.py 08-interferometric-mission claude --problem tiny
```
