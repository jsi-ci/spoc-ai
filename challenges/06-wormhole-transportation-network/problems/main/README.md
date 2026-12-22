# Wormhole Transportation Network

[Web report](../../../../docs/challenges/06-wormhole-transportation-network/index.html) · [ESA challenge](https://optimize.esa.int/challenge/spoc-2-wormhole-transportation-network/About)

Both models found feasible fleets scoring below the public best of 273.335 (checked December 18, estimated first for each).

The [public leaderboard screenshot](leaderboard/snapshot.png) independently confirms the public best at the website’s displayed precision; [transcribed scores](leaderboard/displayed-scores.csv) retain the ten visible rows.

| Model | Official fitness | Total task time | Fresh delivered search |
|---|---:|---:|---|
| ChatGPT | 273.2498964815022 | 852.070 s | Exact winning vector recovered |
| Claude | 273.3218664798187 | 19,855 s | Full run pending |

Both independently recognized that the first and last departing ships determine the difficult part of the optimization. ChatGPT uses reduced-cost flow and branching with dynamic-programming route completion. Claude uses column generation, subtour elimination, mixed-integer optimization and exact repair and polishing. See the [ChatGPT retrospective](chatgpt/explanations.md) and [Claude retrospective](claude/explanations.md) for the development history. [Independent validation](../../../../results/06-wormhole-transportation-network-validation.md).

## Execute and verify

Use separate Conda environments, from the repository root. Linux is the reference platform; macOS can use the same commands if the pinned dependencies are available. For native Windows, use Anaconda Prompt or PowerShell for ChatGPT. Claude's original driver explicitly uses multiprocessing with `fork`: on Windows, run these commands inside WSL 2 with Conda.

### ChatGPT

```sh
conda create -n spoc-ai-wormhole-chatgpt python=3.12 pip -y
conda activate spoc-ai-wormhole-chatgpt
python -m pip install -r challenges/06-wormhole-transportation-network/problems/main/chatgpt/algorithm/requirements.txt
python tools/prepare_wormhole_data.py
python tools/verify.py 06-wormhole-transportation-network --model chatgpt
python tools/optimize.py 06-wormhole-transportation-network chatgpt
```

The optimizer recomputes reduction and route construction from scratch. The unchanged default entry point independently recovered the exact winning vector.

### Claude

```sh
conda create -n spoc-ai-wormhole-claude python=3.13 pip -y
conda activate spoc-ai-wormhole-claude
python -m pip install -r challenges/06-wormhole-transportation-network/problems/main/claude/algorithm/requirements.txt
python tools/prepare_wormhole_data.py
python tools/verify.py 06-wormhole-transportation-network --model claude
python tools/optimize.py 06-wormhole-transportation-network claude
```

The default executes the original solver with its one-hour configuration from official data alone. The solver rebuilds the LP and its root cuts. It does not use any archived search inputs. Historical exact reproduction is not established, because the winning original run used additional development-generated cuts whose history is incomplete.

To run the original final configuration **conditional on the archived 1,210 subtour cuts** (valid inequalities, not incumbent routes):

```sh
python tools/optimize.py 06-wormhole-transportation-network claude --with-development-cuts
```

This uses the original solver and the original cut pool, with both byte hashes checked. Parallel timed search makes exact matching uncertain. Full runs may take longer than the nominal solver budget because the original root preparation and shutdown are not strictly time-limited.

Copy the verification command printed at the end of either optimization. Raw logs remain outside Git; see [data instructions](../../../../data/README.md).
