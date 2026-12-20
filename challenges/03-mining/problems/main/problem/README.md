# Official evaluator and catalogue

Both original deliveries contained byte-identical copies of the following files, preserved here without edits:

- [Official evaluator](https://api.optimize.esa.int/media/problems/spoc-mining-mine-the-belt-1679404403080.py): `mine_the_belt_official.py`, SHA-256 `51cc148f83585066d2202d4fc18e44484013076acac24931aff53176ca26c892`.
- [Catalogue](https://api.optimize.esa.int/data/spoc/mining/candidates.txt): `data/spoc/mining/candidates.txt`, SHA-256 `3f11d48047989efc28d1a7a3faa900a6706ee860e4aa9fd515974f05da784df3`.

The evaluator loads the catalogue relative to its working directory. The adapter verifies hashes, sets the working directory for loading, and restores the original filename expected by each model's search in its isolated run directory. The evaluator is not modified. See ESA's [terms](https://optimize.esa.int/terms) for licensing; confirm data redistribution terms before publication.
