# Luna Tomato Advertising

[Detailed report and execution commands](../../docs/challenges/11-luna-tomato-advertising/index.html) · [ESA challenge](https://optimize.esa.int/challenge/spoc-4-luna-tomato-advertising/About)

Select spacecraft orbits and phases so that their combined occultations approximate a Morse-code advertisement over 2,710 time samples. The official fitness is the spacecraft count for a fleet with MSE at most 0.05; infeasible fleets receive a penalty.

| Model | Official fitness | Waveform MSE | Public best (December 18) | Estimated rank |
|---|---:|---:|---:|---:|
| ChatGPT | 28 | 0.0492619926333055 | 28 | Joint first by score |
| Claude | Pending | — | 28 | — |

The original 4,674-variable vector passes all bounds and ESA's evaluator. All 2,660 full recorded evaluations replayed exactly (excluding replay wall times).

See the [problem README](problems/main/README.md) for the Conda environment, verification, fresh selected-branch execution and optional conditional replay. The full log remains external to Git; see the [data instructions](../../data/README.md#luna-tomato-advertising).
