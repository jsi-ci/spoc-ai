# Large graph — Torso Decompositions

[Web report](../../../../docs/challenges/09-torso-decompositions/problems/large/index.html) · [Challenge overview](../../README.md)

ChatGPT's independently verified official fitness is **-5,503,437** (public best: -5,493,062; December 18; estimated first place). The result is a population of 20 permutation-and-threshold vectors for a graph of 2,426 vertices. Claude is pending.

[Original approach](chatgpt/original-approach.md) · [Retrospective](chatgpt/explanations.md) · [Official verification](chatgpt/official-verification.json) · [Log audit](chatgpt/log-audit.json)

After activating the dedicated Conda environment from the [challenge overview](../../README.md), run from the repository root:

```sh
python tools/verify.py 09-torso-decompositions --model chatgpt --problem large
python tools/optimize.py 09-torso-decompositions chatgpt --problem large
```

The unchanged fresh generator returned all 20 original objective pairs and exactly the same negative hypervolume. Nineteen vectors matched exactly. The alternative order at width 449 and threshold 50 is equally scoring: the original retained a candidate from satellite_399, while the fresh generator retained one from satellite_449. Candidate selection keeps the first representative of a pair.

The complete original exploratory campaign is not reconstructed. The overall [timing](../../timing-chatgpt.json) covers the original three-problem session.
