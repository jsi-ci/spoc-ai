# Large instance — Keplerian Tomato Traveling Salesperson

[Web report](../../../../docs/challenges/10-keplerian-tomato-traveling-salesperson/problems/large/index.html) · [Challenge overview](../../README.md)

ChatGPT's independently verified official fitness is **240.959267981813 days** (public best: 272.712 days, December 18; estimated rank 1; improves public best). The route visits 1,051 targets. All constraints pass on the two official data versions. Claude reported **238.095718090235 days**; the independent physical audit matches the final arrival time exactly and verifies every leg. Official PyKEP evaluation on both data copies passed with the exact reported fitness in the December 21 macOS batch ([receipt](claude/official-verification.json)).

[Original approach](chatgpt/original-approach.md) · [Retrospective](chatgpt/explanations.md) · [Official verification](chatgpt/official-verification.json) · [Log audit](chatgpt/log-audit.json)

After activating the dedicated Conda environment from the [challenge overview](../../README.md), run from the repository root:

```sh
python tools/verify.py 10-keplerian-tomato-traveling-salesperson --model chatgpt --problem large
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson chatgpt --problem large
```

The unchanged tuned launcher reproduced the exact original order, every departure and flight duration, and identical official fitness (240.959267981813 days). It regenerated the route and all intermediate data using the official inputs. The fresh search recorded 6 complete mission evaluations.

The complete original exploratory campaign is not reconstructed. The overall [timing](../../timing-chatgpt.json) covers the original three-problem session.

## Claude

The original campaign includes missing work/swap.py and intermediate chain states; later seeds 12–14 and their exchanges are not in the cleaned-up launcher. The delivered table limits also differ. Its original run_large.sh is provided unchanged, not a reconstruction of the historical winner.

[Original approach](claude/original-approach.md) · [Retrospective](claude/explanations.md) · [Physical audit](claude/physical-verification.json) · [Log audit](claude/log-audit.json)

```sh
conda activate kttsp-claude
python tools/verify.py 10-keplerian-tomato-traveling-salesperson --model claude --problem large
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson claude --problem large
```
