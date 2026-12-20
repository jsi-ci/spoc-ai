# Medium graph — Torso Decompositions

[Web report](../../../../docs/challenges/09-torso-decompositions/problems/medium/index.html) · [Challenge overview](../../README.md)

ChatGPT's independently verified official fitness is **-1,755,492** (public best: -1,745,122; December 18; estimated first place). The result is a population of 20 permutation-and-threshold vectors for a graph of 1,399 vertices. Claude is pending.

[Original approach](chatgpt/original-approach.md) · [Retrospective](chatgpt/explanations.md) · [Official verification](chatgpt/official-verification.json) · [Log audit](chatgpt/log-audit.json)

After activating the dedicated Conda environment from the [challenge overview](../../README.md), run from the repository root:

```sh
python tools/verify.py 09-torso-decompositions --model chatgpt --problem medium
python tools/optimize.py 09-torso-decompositions chatgpt --problem medium
```

In a clean staging directory, the original four regional-search programs rebuilt all 102 cached files byte for byte. The original population generator using those newly generated inputs recovered every one of the 20 archived decision vectors, and independent ESA evaluation confirmed the exact original score. The separate conditional assembly from the archived caches also recovered the entire set.

The complete original exploratory campaign is not reconstructed. The overall [timing](../../timing-chatgpt.json) covers the original three-problem session.
