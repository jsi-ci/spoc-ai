# Official evaluator and rover catalogue

Both official inputs were delivered by ChatGPT. Claude's original `setup_official.py` records the identical expected SHA-256 digests, but the input files were not included in its package. This shared copy is the input for both models:

- [Problem-page evaluator](https://api.optimize.esa.int/media/problems/spoc-2-quantum-communications-constellations-quantum-communications-constellatio_BpXhIVq.py): `constellations_udp.py`, SHA-256 `88637e1f28009364f4bdfba3f0e4334162d281353cbb6b6a8863017d03c69131`.
- [Rover catalogue](https://api.optimize.esa.int/data/spoc2/constellations/rovers.txt): `data/spoc2/constellations/rovers.txt`, SHA-256 `aeab692283f60b9d0fcd2db7af480f2572176811d0c3cfceabac5bd94c17cd08`.

The problem-page evaluator applies the factor of 10,000 to negative hypervolume. The legacy PyKEP 2.6.4 and SGP4 dependency versions are required. The evaluator's working directory must contain the data path. The adapter verifies hashes, loads it unmodified, and restores the working directory. Claude's setup script sees pre-staged verified inputs, so it only generates the official mothership position cache locally. Confirm third-party redistribution rights before publication.
