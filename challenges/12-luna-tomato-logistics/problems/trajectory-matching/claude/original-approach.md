# Trajectory Matching (`trajectory-matching`): approach

**Result:** official fitness **−509,964.133**. All 400 Earth orbits, Moon orbits and depots are used, there are at most 3 impulses, every leg duration is positive (the shortest leg is 0.023 nondimensional time units ≈ 0.1 day), and the longest transfer takes 175 days. Leaderboard: #1 −522,821.5, #2 −506,077.5, so this would rank **2nd**.

## Structure that drives everything
- **Earth orbits:** 359 LEO, 21 GTO, 20 GEO. **Moon orbits:** 150 low lunar orbits, 150 elliptical (e ≈ 0.6) and 100 circular at a ≈ 3,090 km.
- The rate matrix c_ld is the key constraint. 75 Moon orbits have a maximum rate of 3.5 kg/day, so each delivers at most 3.5·(200−ΔT) ≤ 693 kg whatever ΔV is. 73 more are capped at 7.5 kg/day, and 27 at 17 kg/day. The other 225 can all be given depots with c ≥ 53 kg/day.
- That gives three regimes:
  - (A) **Fastest feasible transfers** (1.6–2.1 days) for the 3.5 kg/day orbits, using the worst Earth orbits.
  - (B) **Mid-duration transfers** (31, 41 or 58 days) for the 7.5 kg/day orbits, where a third impulse helps.
  - (C) **Minimum-ΔV low-energy transfers** with lunar flybys and ballistic capture, taking up to about 175 days.
- **Unit-convention detail:** the official evaluator converts orbital elements with SI gravitational parameters and the L, V units, which is 0.256% inconsistent with the nondimensional dynamics (1−μ, μ). Orbit speeds therefore come out 0.128% higher than consistent circular speeds, which is worth about 10 m/s per LEO departure. My code reproduces the evaluator's convention exactly.

## Pipeline (`solve_trajectory.py`)
1. **Massive backward search (C++, AVX-512 DOP853, ~40k trajectories/s/core).** Start from a lunar periapsis with a tangential burn of chosen energy, at random Sun phase and orientation, integrate the BCP backwards up to 190 days, and record every Earth periapsis passage in the LEO/GTO or GEO band. A MAP-Elites archive (4-day × 10° inclination bins) mixes random sampling with log-scale perturbation of elites. About 70 million trajectories were propagated in total.
2. **Multiple-shooting NLP.** Nodes are placed adaptively so that each segment's scaled state-transition matrix stays bounded. A trust-region SQP uses the exact Lagrangian Hessian (block-wise finite differences of STM-based gradients, 8 columns per segment) and a feasible-path step (SQP step plus minimum-norm Newton restoration). Unknowns are the orbit angles (Ω, ω, ν) at both ends, impulse vectors, epoch and leg durations, so the a, e, i match holds by construction.
3. **Continuation to the assigned pairs.** A secant predictor in (r_p, e, i) carries each family from its seed orbits to the exact Earth/Moon orbit pair. Then:
   - ΔV is minimised.
   - If the depot capacity binds, ΔT is pushed down along m = (200−ΔT)·c until balanced.
   - A **third impulse** is inserted where the primer vector exceeds 1 (that is, at the multiplier node).
   - Redundant third impulses are collapsed back to 2-impulse form.
4. **Assignment.** A parametric front model, X(class, ΔT, departure inclination), drives the E–L assignment. It is re-solved with actually achieved values, and the L–D assignment is solved jointly over every solved transfer (about 958 candidates).
5. **Finalisation with the evaluator's own heyoka set-up** (tol 1e-16, impact events). DV0 is adjusted to hit an intermediate node, then the mid-course impulse to hit the Moon-orbit position, and the arrival burn is recomputed analytically on the target (a, e, i). Final corrections were about 1e-6 m/s, and every transfer is validated by the official `_validate_transfer`.

## Quality reached
- **Long low-energy transfers (LEO → low lunar orbit):** X = ΔV − [tangential burn to C3 = −2 km²/s² plus tangential capture from C3 = 0] = −0.075 km/s for low-inclination departures, rising to −0.064 for polar ones. These use about 164-day trajectories with an outbound lunar flyby (departure C3 ≈ −2.6) and capture near the L1/L2 energy (C3 ≈ −0.19).
- **GEO:** X ≈ −0.10. **GTO:** X ≈ −0.06.
- **Mean delivered mass by regime:** A 691.6 kg (hard cap 693), B ≈ 1,155 kg, 17 kg/day orbits ≈ 1,223 kg, high-rate orbits ≈ 1,517 kg.

## About the leaderboard's #1 (522,821.5)
`ceiling_analysis.py` assumes every non-capped transfer runs exactly at the CR3BP L1-Jacobi minimum energy (Sweetser's theoretical limit) and uses the evaluator's unit convention. Combined with the best ΔV front I found for the 7.5 kg/day orbits, that ceiling is about 518.8k–520.0k. Exceeding 522.8k would also need near-theoretical-minimum transfers in under about 30 days for that class. I also note that the evaluator does not reject negative leg durations; a negative ΔT raises the (200−ΔT)·c cap. My solution uses only positive durations. I cannot tell how the #1 score was obtained.

## Reproduce
- **Environment:** `conda env create -f environment.yml` (pykep 2.6, heyoka, numpy, scipy, eigen), plus g++ with AVX-512 and glibc libmvec.
- **Full pipeline:** `python solve_trajectory.py --out results --search-seconds 900 --passes 3 --procs 2`.
- **Re-optimise from the archive of every transfer I computed:** `python solve_trajectory.py --skip-search --archive archive/transfer_archive.sols --passes 1` (gunzip the archive first).
