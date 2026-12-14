# Our poster

The poster we presented is [`group19-poster.pdf`](group19-poster.pdf), and
[`group19-poster.pptx`](group19-poster.pptx) is the PowerPoint file it was exported from (both saved on 2026-12-09).
[`content.md`](content.md) is the master copy we wrote its text in. It also lists the choices that were open, what we
planned before the runs and what we found afterwards, and where we departed from the plan.

## Where each number on the poster comes from

Most of them are counted by one command, `python3 stage1/results_table.py`, which writes
[`stage1/results/table.md`](../stage1/results/table.md). Each row of that file links to the episode records it was
counted from.

| On the poster | Where it comes from |
|---|---|
| "tested in 2,412 kitchen runs" | the first line of `table.md`: every episode in `stage1/runs/repro` and `stage1/runs/exp1` to `exp6` |
| openpi reports 98.8% and 98.0% | openpi's README, quoted in [`library/papers.yaml`](../library/papers.yaml) under `openpi` |
| 493 of 500 and 484 of 500 for the model as published | the "Normal runs" line of table 2 in `table.md` |
| 66 of 100 and 9 of 100 with no instruction, 74 of 100 with a misspelt word, 6 of 50 in Chinese, 42 of 45 with the plate moved 7 cm, 28 of 50 with the camera at 75°, 0 of 50 with the hand camera black | tables 1 and 2 of `table.md` |
| "two thirds of its score there needs no words" | our arithmetic: 66 of 100 against the normal run's 493 of 500 (98.6%) |
| the stove switched on in 9 of 10 "bwol" runs | table 3 of `table.md` |
| the results chart, and which changes are bold | table 2 of `table.md`; [`make_figures.py`](make_figures.py) draws the chart from the same function, into [`assets/results-chart.png`](assets/results-chart.png) |
| the diagram of one real step | the model call recorded in [`stage1/runs/recorded-call-spatial0/`](../stage1/runs/recorded-call-spatial0/), drawn by `make_figures.py` |
| the rings on the kitchen picture | measured in the simulator by [`scene_marks.py`](scene_marks.py), saved in [`assets/scene-marks/marks.json`](assets/scene-marks/marks.json) |
| how far the plate and camera moved (7 cm, 35 cm, 75°) | [`stage1/conditions/scene_plate.yaml`](../stage1/conditions/scene_plate.yaml) and [`scene_camera.yaml`](../stage1/conditions/scene_camera.yaml) |
| the plate moved 35 cm ended right by the robot's base | `reach_m_range` in [`stage1/runs/scene-check/plate_verify.json`](../stage1/runs/scene-check/plate_verify.json): 0.3902–0.4227 m from the robot's base at 35 cm, against 0.6615–0.6961 m at 7 cm |
| 5 or 10 runs per job, the plan and the test written before the runs | [`stage1/plan.yaml`](../stage1/plan.yaml) and [`stage1/design.md`](../stage1/design.md) |
| the reviewer who looked for weak points | [`stage1/review/2026-12-09-red-team.md`](../stage1/review/2026-12-09-red-team.md) |

## Rebuilding the pictures

`make_figures.py` needs matplotlib, Pillow, ffmpeg and the Inter font. It cuts some frames from the episode videos,
which stay on our machine, so from a clone you can rebuild the chart but not those frames.
