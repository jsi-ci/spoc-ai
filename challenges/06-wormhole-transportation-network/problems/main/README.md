# Wormhole Transportation Network

[Web report](../../../../docs/challenges/06-wormhole-transportation-network/index.html) · [ESA challenge](https://optimize.esa.int/challenge/spoc-2-wormhole-transportation-network/About)

ChatGPT's verified feasible fleet scores **273.2498964815022** (public best: 273.335, checked December 18; estimated first). The full original delivered entry point was executed from fresh official data and reproduced the exact decision vector. Claude is pending.

The critical departure-time separation motivates a joint reduced-cost flow search for ships 0 and 11. The other ten routes are completed separately. The complete fleet is evaluated by ESA. See the [original approach](chatgpt/original-approach.md), [retrospective](chatgpt/explanations.md) and [verification](chatgpt/official-verification.json).

From the repository root, in Conda on Linux or a supported macOS/Windows platform:

```sh
conda create -n spoc-ai-wormhole python=3.12 pip -y
conda activate spoc-ai-wormhole
python -m pip install -r challenges/06-wormhole-transportation-network/problems/main/chatgpt/algorithm/requirements.txt
python tools/prepare_wormhole_data.py
python tools/verify.py 06-wormhole-transportation-network --model chatgpt
python tools/optimize.py 06-wormhole-transportation-network chatgpt
```

Copy the verification command printed at the end of the run. The data retrieval script checks the original official database digest. The optimizer recomputes reduction and route construction from scratch; reproducing the entire interactive exploratory process is outside the scope of the study.
