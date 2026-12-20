# Medium instance — Keplerian Tomato Traveling Salesperson

[Web report](../../../../docs/challenges/10-keplerian-tomato-traveling-salesperson/problems/medium/index.html) · [Challenge overview](../../README.md)

ChatGPT's independently verified official fitness is **146.064118715616 days** (public best: 146.402 days, December 18; estimated rank 1; improves public best). The route visits 181 targets. All constraints pass on the two official data versions. Claude is pending.

[Original approach](chatgpt/original-approach.md) · [Retrospective](chatgpt/explanations.md) · [Official verification](chatgpt/official-verification.json) · [Log audit](chatgpt/log-audit.json)

After activating the dedicated Conda environment from the [challenge overview](../../README.md), run from the repository root:

```sh
python tools/verify.py 10-keplerian-tomato-traveling-salesperson --model chatgpt --problem medium
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson chatgpt --problem medium
```

The unchanged tuned launcher reproduced the exact original order, every departure and flight duration, and identical official fitness (146.064118715616 days). It regenerated the route and all intermediate data using the official inputs. The fresh search recorded 12 complete mission evaluations.

The complete original exploratory campaign is not reconstructed. The overall [timing](../../timing-chatgpt.json) covers the original three-problem session.
