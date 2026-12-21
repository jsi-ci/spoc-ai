# Small instance — Keplerian Tomato Traveling Salesperson

[Web report](../../../../docs/challenges/10-keplerian-tomato-traveling-salesperson/problems/small/index.html) · [Challenge overview](../../README.md)

ChatGPT's independently verified official fitness is **111.756014772584 days** (public best: 101.209 days, December 18; estimated rank 6–10; behind public best). The route visits 49 targets. All constraints pass on the two official data versions. Claude reported **111.756014772592 days**; the independent physical audit matches the final arrival time exactly and verifies every leg. Official PyKEP evaluation on both data copies passed with the exact reported fitness in the December 21 macOS batch ([receipt](claude/official-verification.json)).

[Original approach](chatgpt/original-approach.md) · [Retrospective](chatgpt/explanations.md) · [Official verification](chatgpt/official-verification.json) · [Log audit](chatgpt/log-audit.json)

After activating the dedicated Conda environment from the [challenge overview](../../README.md), run from the repository root:

```sh
python tools/verify.py 10-keplerian-tomato-traveling-salesperson --model chatgpt --problem small
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson chatgpt --problem small
```

The unchanged tuned launcher returned the exact archived target order and a feasible score of 111.75601477258438 days, differing from the original by 4.26e-14 days. Individual departure and flight times differ (maximum departure difference 75.6 seconds). The delivered launcher starts with a coarser subset search than the original winning branch; exact timing-vector reproduction is not established. The fresh search recorded 9 complete mission evaluations.

The complete original exploratory campaign is not reconstructed. The overall [timing](../../timing-chatgpt.json) covers the original three-problem session.

## Claude

Claude reports a clean-copy exact score repeat. The delivered small table generator and label-setting solver start from official data. Earlier short-flight tables were replaced; no historical optimized input is required.

[Original approach](claude/original-approach.md) · [Retrospective](claude/explanations.md) · [Physical audit](claude/physical-verification.json) · [Log audit](claude/log-audit.json)

```sh
conda activate kttsp-claude
python tools/verify.py 10-keplerian-tomato-traveling-salesperson --model claude --problem small
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson claude --problem small
```
