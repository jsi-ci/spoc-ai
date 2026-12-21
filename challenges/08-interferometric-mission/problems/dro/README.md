# Large DRO — Interferometric Mission

[Web report](../../../../docs/challenges/08-interferometric-mission/problems/dro/index.html) · [Challenge overview](../../README.md)

ChatGPT's independently verified official fitness is **-1.985127900059489** (archived public best: -1.92325996430696, December 18; estimated first place). The formation uses 40 satellites and 240 continuous variables. Visible satellite counts are 40, 40, 40; distinct nonzero baselines across the three planes at each observation are 1668, 1670, 1667. Claude's independently verified fitness is **-1.97204045211184**; it improves the archived public best.

See [the original method](chatgpt/original-approach.md), [retrospective](chatgpt/explanations.md), [verification](chatgpt/official-verification.json), and [log audit](chatgpt/log-audit.json).

After installing and activating the reference Conda-bootstrapped environment described in the [challenge overview](../../README.md), from the repository root:

```sh
python tools/verify.py 08-interferometric-mission --model chatgpt --problem dro
python tools/optimize.py 08-interferometric-mission chatgpt --problem dro
```

The unchanged fresh search reproduced the exact grid, decision vector and official fitness. Its selected chain (dro_1 → dro_5 → dro_19) produced 38,354 evaluation records, each matching the historical search record. The original exploratory runs outside this chain are not reproduced. The [challenge timing record](../../timing-chatgpt.json) covers the entire three-problem session.

## Claude

Both stages completed in a two-second-per-stage smoke test; the independently verified fitness was -1.838786436645. The original 1,200 + 2,100 second search remains to be run. The time-based search is hardware-dependent.

[Original method](claude/original-readme.md) · [Retrospective](claude/explanations.md) · [Verification](claude/official-verification.json) · [Log audit](claude/log-audit.json).

```sh
python tools/verify.py 08-interferometric-mission --model claude --problem dro
python tools/optimize.py 08-interferometric-mission claude --problem dro
```
