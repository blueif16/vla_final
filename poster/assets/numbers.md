# Numbers behind the poster

Made by `poster/make_figures.py` from `stage1/runs/*/*/episodes.jsonl`. "Did the job asked" is LIBERO's
success check (for another task's sentence: the named task's goal held). "A different job" means some
other task's goal held (Goal) or the other bowl reached the plate (Spatial). Change is in percentage points
against the whole normal run, with Newcombe's 95% interval; p is Fisher's exact test, two-sided, the test
planned in stage1/design.md. "Clear" means p < 0.05, uncorrected, as planned.

Normal runs: Goal 484/500, Spatial 493/500, Spatial tasks 1–9 444/450.

| Change | Task set | Did the job asked | A different job | No job | Change (points) | 95% interval | p | Clear |
|---|---|---|---|---|---|---|---|---|
| Asked in everyday words | Goal | 98 / 100 | 1 | 1 | +1.2 | -3.9 to +3.6 | 0.75 | no |
| LIBERO-PRO's rewording | Goal | 70 / 77 | 2 | 5 | -5.9 | -14.5 to -0.9 | 0.024 | yes |
| One misspelt word | Goal | 74 / 100 | 23 | 3 | -22.8 | -32.3 to -15.0 | 5.6e-12 | yes |
| Asked in Chinese | Goal | 6 / 50 | 39 | 5 | -84.8 | -91.3 to -72.8 | 8.1e-45 | yes |
| No sentence | Goal | 9 / 100 | 79 | 12 | -87.8 | -92.2 to -80.3 | 1.7e-79 | yes |
| Another task's sentence | Goal | 96 / 100 | 0 | 4 | -0.8 | -6.8 to +2.3 | 0.76 | no |
| No sentence | Spatial | 66 / 100 | 5 | 29 | -32.6 | -42.3 to -23.9 | 1.5e-22 | yes |
| Table camera moved 5–40° | Spatial | 193 / 200 | 0 | 7 | -2.1 | -5.7 to +0.2 | 0.13 | no |
| Table camera moved 75° | Spatial | 28 / 50 | 0 | 22 | -42.6 | -56.3 to -29.7 | 8.5e-20 | yes |
| Table camera blacked out | Spatial | 25 / 50 | 0 | 25 | -48.6 | -62.0 to -35.2 | 2.6e-23 | yes |
| Hand camera blacked out | Spatial | 0 / 50 | 0 | 50 | -98.6 | -99.3 to -91.3 | 7.7e-64 | yes |
| Plate moved 7 cm | Spatial | 42 / 45 | 0 | 3 | -5.3 | -16.5 to -0.7 | 0.04 | yes |
| Plate moved 14 cm | Spatial | 39 / 45 | 0 | 6 | -12.0 | -24.9 to -4.8 | 0.00025 | yes |
| Plate moved 35 cm | Spatial | 9 / 45 | 0 | 36 | -78.7 | -87.8 to -64.8 | 5.6e-40 | yes |
| 1 refinement step, not 10 | Spatial | 50 / 50 | 0 | 0 | +1.4 | -5.8 to +2.9 | 1 | no |
| 10 moves per look, not 5 | Spatial | 48 / 50 | 0 | 2 | -2.6 | -12.1 to +0.6 | 0.19 | no |
