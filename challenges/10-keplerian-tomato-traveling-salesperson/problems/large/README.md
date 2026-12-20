# Large instance — Keplerian Tomato Traveling Salesperson

[Web report](../../../../docs/challenges/10-keplerian-tomato-traveling-salesperson/problems/large/index.html) · [Challenge overview](../../README.md)

ChatGPT's independently verified official fitness is **240.959267981813 days** (public best: 272.712 days, December 18; estimated rank 1; improves public best). The route visits 1,051 targets. All constraints pass on the two official data versions. Claude is pending.

[Original approach](chatgpt/original-approach.md) · [Retrospective](chatgpt/explanations.md) · [Official verification](chatgpt/official-verification.json) · [Log audit](chatgpt/log-audit.json)

After activating the dedicated Conda environment from the [challenge overview](../../README.md), run from the repository root:

```sh
python tools/verify.py 10-keplerian-tomato-traveling-salesperson --model chatgpt --problem large
python tools/optimize.py 10-keplerian-tomato-traveling-salesperson chatgpt --problem large
```

The unchanged tuned launcher reproduced the exact original order, every departure and flight duration, and identical official fitness (240.959267981813 days). It regenerated the route and all intermediate data using the official inputs. The fresh search recorded 6 complete mission evaluations.

The complete original exploratory campaign is not reconstructed. The overall [timing](../../timing-chatgpt.json) covers the original three-problem session.
