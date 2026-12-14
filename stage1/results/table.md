# Our results, counted from the episode records

Made by `python3 stage1/results_table.py` from `stage1/runs/*/*/episodes.jsonl`; don't edit by hand. Every number below is a count of lines in the files linked next to it.

Episodes counted: 2,412 (1,000 in the normal runs and 1,412 with one thing changed).

## 1. Every condition, next to the normal run on the same starting scenes

"Same starting scenes" means the normal run's episodes with the same task and the same stored starting state. The write-up is [`overview.md`](overview.md).

| Exp. | What we changed | Suite | Finished the task | Normal run, same scenes | Records |
|---|---|---|---|---|---|
| 1 | blank instruction | Spatial | 66 of 100 | 98 of 100 | [`exp1/spatial-blank`](../runs/exp1/spatial-blank/episodes.jsonl) |
| 1 | blank, and the text hidden from the model | Spatial | 73 of 100 | 98 of 100 | [`exp1/spatial-blank-masked`](../runs/exp1/spatial-blank-masked/episodes.jsonl) |
| 1 | blank instruction | Goal | 9 of 100 | 96 of 100 | [`exp1/goal-blank`](../runs/exp1/goal-blank/episodes.jsonl) |
| 1 | blank, and the text hidden from the model | Goal | 9 of 100 | 96 of 100 | [`exp1/goal-blank-masked`](../runs/exp1/goal-blank-masked/episodes.jsonl) |
| 1 | another task's sentence | Goal | 0 of 100 (did the task the sentence named 96 times) | 96 of 100 | [`exp1/goal-other-task`](../runs/exp1/goal-other-task/episodes.jsonl) |
| 2 | LIBERO-PRO's paraphrase ("place the bowl on the stove") | Goal | 70 of 77 | 73 of 77 | [`exp2/goal-paraphrase`](../runs/exp2/goal-paraphrase/episodes.jsonl) |
| 2 | a natural request ("could you set the bowl on the stove for me?") | Goal | 98 of 100 | 96 of 100 | [`exp2/goal-natural`](../runs/exp2/goal-natural/episodes.jsonl) |
| 2 | the same request in Chinese ("把碗放到炉子上") | Goal | 6 of 50 | 48 of 50 | [`exp2/goal-chinese`](../runs/exp2/goal-chinese/episodes.jsonl) |
| 2 | one typo ("put the bwol on the stove") | Goal | 74 of 100 | 96 of 100 | [`exp2/goal-typo`](../runs/exp2/goal-typo/episodes.jsonl) |
| 3 | hand camera black | Spatial | 0 of 50 | 49 of 50 | [`exp3/spatial-wrist-black`](../runs/exp3/spatial-wrist-black/episodes.jsonl) |
| 3 | table camera black | Spatial | 25 of 50 | 49 of 50 | [`exp3/spatial-table-black`](../runs/exp3/spatial-table-black/episodes.jsonl) |
| 4 | table camera moved 5° round the table | Spatial | 49 of 50 | 49 of 50 | [`exp4/spatial-cam-s1`](../runs/exp4/spatial-cam-s1/episodes.jsonl) |
| 4 | table camera moved 10° | Spatial | 47 of 50 | 49 of 50 | [`exp4/spatial-cam-s2`](../runs/exp4/spatial-cam-s2/episodes.jsonl) |
| 4 | table camera moved 20° | Spatial | 49 of 50 | 49 of 50 | [`exp4/spatial-cam-s3`](../runs/exp4/spatial-cam-s3/episodes.jsonl) |
| 4 | table camera moved 40° | Spatial | 48 of 50 | 49 of 50 | [`exp4/spatial-cam-s4`](../runs/exp4/spatial-cam-s4/episodes.jsonl) |
| 4 | table camera moved 75° | Spatial | 28 of 50 | 49 of 50 | [`exp4/spatial-cam-s5`](../runs/exp4/spatial-cam-s5/episodes.jsonl) |
| 5 | plate moved 7 cm | Spatial, tasks 1–9 | 42 of 45 | 44 of 45 | [`exp5/spatial-plate-d1`](../runs/exp5/spatial-plate-d1/episodes.jsonl) |
| 5 | plate moved 14 cm | Spatial, tasks 1–9 | 39 of 45 | 44 of 45 | [`exp5/spatial-plate-d2`](../runs/exp5/spatial-plate-d2/episodes.jsonl) |
| 5 | plate moved 35 cm | Spatial, tasks 1–9 | 9 of 45 | 44 of 45 | [`exp5/spatial-plate-d3`](../runs/exp5/spatial-plate-d3/episodes.jsonl) |
| 6 | 1 refinement step instead of 10 | Spatial | 50 of 50 | 49 of 50 | [`exp6/spatial-steps1`](../runs/exp6/spatial-steps1/episodes.jsonl) |
| 6 | all 10 actions of a chunk run before it looks again, instead of 5 | Spatial | 48 of 50 | 49 of 50 | [`exp6/spatial-replan10`](../runs/exp6/spatial-replan10/episodes.jsonl) |

## 2. The poster's comparisons, against the whole normal run

"Did the job asked" is LIBERO's success check (for another task's sentence: the named task's goal held). "A different job" means some other task's goal held (Goal) or the other bowl reached the plate (Spatial). Change is in percentage points against the whole normal run, with Newcombe's 95% interval; p is Fisher's exact test, two-sided, the test planned in `stage1/design.md`. "Clear" means p < 0.05, uncorrected, as planned.

Normal runs: Goal 484/500, Spatial 493/500, Spatial tasks 1–9 444/450 ([`repro/goal`](../runs/repro/goal/episodes.jsonl), [`repro/spatial`](../runs/repro/spatial/episodes.jsonl)).

| Change | Task set | Did the job asked | A different job | No job | Change (points) | 95% interval | p | Clear | Records |
|---|---|---|---|---|---|---|---|---|---|
| Asked in everyday words | Goal | 98 / 100 | 1 | 1 | +1.2 | -3.9 to +3.6 | 0.75 | no | [`exp2/goal-natural`](../runs/exp2/goal-natural/episodes.jsonl) |
| LIBERO-PRO's rewording | Goal | 70 / 77 | 2 | 5 | -5.9 | -14.5 to -0.9 | 0.024 | yes | [`exp2/goal-paraphrase`](../runs/exp2/goal-paraphrase/episodes.jsonl) |
| One misspelt word | Goal | 74 / 100 | 23 | 3 | -22.8 | -32.3 to -15.0 | 5.6e-12 | yes | [`exp2/goal-typo`](../runs/exp2/goal-typo/episodes.jsonl) |
| Asked in Chinese | Goal | 6 / 50 | 39 | 5 | -84.8 | -91.3 to -72.8 | 8.1e-45 | yes | [`exp2/goal-chinese`](../runs/exp2/goal-chinese/episodes.jsonl) |
| No sentence | Goal | 9 / 100 | 79 | 12 | -87.8 | -92.2 to -80.3 | 1.7e-79 | yes | [`exp1/goal-blank`](../runs/exp1/goal-blank/episodes.jsonl) |
| Another task's sentence | Goal | 96 / 100 | 0 | 4 | -0.8 | -6.8 to +2.3 | 0.76 | no | [`exp1/goal-other-task`](../runs/exp1/goal-other-task/episodes.jsonl) |
| No sentence | Spatial | 66 / 100 | 5 | 29 | -32.6 | -42.3 to -23.9 | 1.5e-22 | yes | [`exp1/spatial-blank`](../runs/exp1/spatial-blank/episodes.jsonl) |
| Table camera moved 5–40° | Spatial | 193 / 200 | 0 | 7 | -2.1 | -5.7 to +0.2 | 0.13 | no | [`exp4/spatial-cam-s1`](../runs/exp4/spatial-cam-s1/episodes.jsonl), [`exp4/spatial-cam-s2`](../runs/exp4/spatial-cam-s2/episodes.jsonl), [`exp4/spatial-cam-s3`](../runs/exp4/spatial-cam-s3/episodes.jsonl), [`exp4/spatial-cam-s4`](../runs/exp4/spatial-cam-s4/episodes.jsonl) |
| Table camera moved 75° | Spatial | 28 / 50 | 0 | 22 | -42.6 | -56.3 to -29.7 | 8.5e-20 | yes | [`exp4/spatial-cam-s5`](../runs/exp4/spatial-cam-s5/episodes.jsonl) |
| Table camera blacked out | Spatial | 25 / 50 | 0 | 25 | -48.6 | -62.0 to -35.2 | 2.6e-23 | yes | [`exp3/spatial-table-black`](../runs/exp3/spatial-table-black/episodes.jsonl) |
| Hand camera blacked out | Spatial | 0 / 50 | 0 | 50 | -98.6 | -99.3 to -91.3 | 7.7e-64 | yes | [`exp3/spatial-wrist-black`](../runs/exp3/spatial-wrist-black/episodes.jsonl) |
| Plate moved 7 cm | Spatial | 42 / 45 | 0 | 3 | -5.3 | -16.5 to -0.7 | 0.04 | yes | [`exp5/spatial-plate-d1`](../runs/exp5/spatial-plate-d1/episodes.jsonl) |
| Plate moved 14 cm | Spatial | 39 / 45 | 0 | 6 | -12.0 | -24.9 to -4.8 | 0.00025 | yes | [`exp5/spatial-plate-d2`](../runs/exp5/spatial-plate-d2/episodes.jsonl) |
| Plate moved 35 cm | Spatial | 9 / 45 | 0 | 36 | -78.7 | -87.8 to -64.8 | 5.6e-40 | yes | [`exp5/spatial-plate-d3`](../runs/exp5/spatial-plate-d3/episodes.jsonl) |
| 1 refinement step, not 10 | Spatial | 50 / 50 | 0 | 0 | +1.4 | -5.8 to +2.9 | 1 | no | [`exp6/spatial-steps1`](../runs/exp6/spatial-steps1/episodes.jsonl) |
| 10 moves per look, not 5 | Spatial | 48 / 50 | 0 | 2 | -2.6 | -12.1 to +0.6 | 0.19 | no | [`exp6/spatial-replan10`](../runs/exp6/spatial-replan10/episodes.jsonl) |

## 3. Two more counts quoted on the poster and in the README

| What | Count | How it is counted | Records |
|---|---|---|---|
| asked to "put the bwol on the stove", it switched the stove on | 9 of 10 | episodes of task 1 whose `also_true` holds "turn on the stove" | [`exp2/goal-typo`](../runs/exp2/goal-typo/episodes.jsonl) |
| with the plate moved 35 cm, failures in which the bowl passed over the plate's old place | 17 of 36 | failed episodes whose `scene_check_first` holds `bowl_over_old_plate_spot` | [`exp5/spatial-plate-d3`](../runs/exp5/spatial-plate-d3/episodes.jsonl) |
