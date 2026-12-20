# Mine the Belt · optimization result

**−11.046300325581022** in ESA’s local evaluator. This would rank **1st** against the 34 public entries checked on 18 December 2026 at 17:56:43 UTC. The [public leader](https://optimize.esa.int/challenge/spoc-mining/p/mine-the-belt) scored −10.82479917043413. The route improves the minimum material yield by 0.2215011551, or 2.046%. No submission was made. This is a heuristic result with no proof of global optimality.

## How the search worked

1. **Find inexpensive transfers.** I propagated the orbital elements and screened nearby bodies by position. A C++ Lambert solver priced prograde, zero-revolution transfers. I measured both flight time and fuel in days, since replacing 1,000 m/s takes three days at a propellant asteroid. Two graphs retained 24.6 million and 50.1 million directed transfers.
2. **Build a route.** Python varied the value assigned to fuel and each material. Dynamic programming kept promising partial paths by asteroid and day. Only 306 bodies carry type 1, so a transfer to one could justify a larger cost. The winning route collected mostly type 2 early, then moved inward to collect types 0 and 1.
3. **Change sections together.** A beam search replaced parts of a route in both time directions. Pairing changes at disjoint locations let one section make up for a material lost in the other. The last two paired improvements raised the minimum yield from 10.93868 to 11.04630.
4. **Optimize timing and check feasibility.** A primal-dual interior-point solver adjusted departures, arrivals, harvest and fuel levels for a fixed sequence. A shared lower bound on the three yields was maximized. Every scored route used ESA’s conversion to 30,000 entries and its unmodified Python fitness function.

## Verification

The 60 distinct stops include one uncredited start, 44 material stops and 15 refuelling stops. The three yields were 11.0463003292, 11.0463003260 and 11.0463003256. All 59 transfers completed. The smallest arrival reserve was 0.01941 m/s. Preserve full precision when replaying the route.

The evaluator checks the arrival deadline and credits the entire final stay. The last arrival was on day 1826.9999994764, followed by 25.795 days of mining. The initial test stop has essentially zero dwell, as permitted by the current code. All productive stops exceed one day. I used the [current evaluation code](https://api.optimize.esa.int/media/problems/spoc-mining-mine-the-belt-1679404403080.py), which differs from older versions linked in the [overview](https://optimize.esa.int/challenge/spoc-mining/About) in its score sign and lower bounds. The [catalogue](https://api.optimize.esa.int/data/spoc/mining/candidates.txt) was interpreted as in PyKEP 2.6.4, including mean anomaly for the final orbital angle.

## Evaluation record

The CSV has 12,169 rows, one per official fitness call, including duplicates and verification. Each row gives the elapsed seconds since the first search began, score, stage, constraint residuals and a JSON triple of IDs, arrivals and stays. Individual transfer costs, partial paths and the continuous solver’s internal constraint calculations have no official mission score.

| Milestone | Evaluation | Run seconds | ESA score |
|---|---:|---:|---:|
| First complete candidate | 1 | 2.927 | −9.439820 |
| First result ahead of the leader | 2,562 | 284.130 | −10.842633 |
| Best first found | 9,523 | 456.117 | −11.046300 |
| Reproduced from the catalogue and cached graphs | 11,270 | 508.568 | −11.046300 |
| Final official check | 12,169 | 537.879 | −11.046300 |

Research took 112.926 seconds and initial implementation, setup and graph preparation took 255.719 seconds. The optimization phase through the completed transfer audit took 538.071 seconds. These consecutive wall-clock intervals include work done in parallel. The delivery message also reports packaging and total time.
