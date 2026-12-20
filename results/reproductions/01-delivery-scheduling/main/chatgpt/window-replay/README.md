# ChatGPT conditional window-generator replay

Executed the original delivered `dual/three.py` with its original defaults (seed 712397, 320 rounds, 23,000 move attempts per round) and the original saved `dual/start_three.txt` pool. The original source was staged and hash checked; the output was compared with the archived stream.

**All 320 output rows matched byte for byte**, including the winning final row. Both SHA-256 digests are `793f91e6f114e1bdc97ba64b47aa5c4ea8f58d66646f3de17ead11d61`. The output, log and audit are retained here.

The ten initial proposals (including their LP scores) all match rows in the archived 411-row `experiments/initial_pool.txt`. A straightforward descending LP sort retaining distinct five-station prefixes matches only seven of the ten original seed configurations at the corresponding positions. The complete upstream generation and selection order is not recoverable from the delivered files. The window generator therefore reproduces its original output **conditional on the saved optimization pool**, not from official problem data alone.

Use `python tools/replay_windows.py 01-delivery-scheduling` to repeat the stage. Its result does not imply that the subsequent integer solve reproduced the original final solution.
