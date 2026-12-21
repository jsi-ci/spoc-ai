# Faithful reproduction evidence

These records distinguish independently evaluated original solutions, actual LLM-delivered fresh-data entry points, and conditional replay of original optimization stages. A conditional replay records its historical intermediate inputs. The original experiment and an earlier investigator-assembled exploratory pipeline are separate evidence and are not represented as a reproduction of the winning historical run.

For Programmable Cubes, `full-run-report.zip` refers to the original documented fresh-data driver (seed 1, 20 rounds), while `decisive-run-report.zip` is the separately labeled conditional final refinement from the original optimized seed. Each report identifies the actual execution kind and input hashes.

For Interferometric Mission, each `full-run-report.zip` records the unchanged original selected-chain driver executed from fresh official data with regenerated propagation matrices. It includes a compact stage summary. Each problem's `chatgpt/stage-content-audit.json` records comparisons of evaluation-row content (excluding clocks) with the historical selected stages and the original model's clean repeat.


For Torso Decompositions, Small and Large `full-run-report.zip` files record the original fresh generator executed by the repository wrapper. Medium's `fresh-execution-audit.json` documents the separately executed original four cache-building scripts, assembly and independent official verification, including the 102 byte-identical regenerated cache hashes. The `cached-run-report.zip` is the separately labeled conditional wrapper execution from archived caches.


For Keplerian Tomato Traveling Salesperson, all three `full-run-report.zip` files record the unchanged tuned launcher executed from official data in empty run directories. Medium and Large match the entire archived float vector; Small matches the target permutation and score to numerical precision but not all individual timing values. Each report was independently checked against both official input copies.

For Luna Tomato Advertising, `full-run-report.zip` records the selected winning branch executed with regenerated inputs and the original routines. It did not find a feasible 28-spacecraft fleet: its best MSE was 0.0512915129148 (official penalty fitness 3897.86949883). The `conditional-run-report.zip` matches the entire original vector and waveform error from four archived optimized inputs; the initial direct-launcher failure is stored separately. See the [stage comparison](../../challenges/11-luna-tomato-advertising/problems/main/chatgpt/fresh-stage-audit.json).

For Luna Tomato Logistics, Matching I’s full report records the unchanged original documented fresh search, which reproduced the earlier historical incumbent; its conditional report records the exact winning vector from the pre-diversification prefix. Matching II’s full report records the exact 110-call selected fresh recipe. Trajectory Matching’s bounded cold report records the completed pairing, short and express arcs and initial reverse-propagation stages before the seven-minute time limit, without a complete fleet. Its conditional warm report and independent check reproduce the exact final 400-transfer vector from nine saved optimized arc/state files. The [challenge pages](../../docs/challenges/12-luna-tomato-logistics/index.html) link the individual stage comparisons.

For Wormhole Transportation Network, ChatGPT’s full report records exact fresh-data reproduction. Claude’s `bounded-fresh-preflight.json` records the separately staged fresh and conditional modes and the two exact matching baseline fleets from a cold test stopped at 110 seconds. Complete one-hour executions remain pending. The historical final configuration uses original development-generated cuts.

Claude Interferometric Mission reports: Tiny full documented 10-second SA command reached the optimal fitness; Large DRO and Large HALO quick two-stage reports verify the path, not the full result.

Claude Torso Decompositions reports: all three fresh documented 60-second commands reproduced the first four original clean-copy orders and scores (see clean-repeat-audit.json); Small additionally reproduced the complete winning set. Medium/Large quick reports are the original clean-copy trials, not full production runs.
