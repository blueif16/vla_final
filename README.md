# What does π0.5 go by? Words, cameras and habit in LIBERO's kitchen

Jingyi Fu and Shiran Wang, Group 19, CS 6180, Khoury College.

π0.5 is an open robot model from Physical Intelligence. It looks through two cameras, reads an instruction such as
"put the bowl on the plate", and moves a robot arm. Its LIBERO version, `pi05_libero`, does very well on LIBERO, a
widely used set of simulated kitchen tasks: Physical Intelligence reports 98.8% success on LIBERO-Spatial and 98.0% on
LIBERO-Goal. We wanted to know what the model goes by when it succeeds. It might read the words, look at what each
camera shows, or repeat the layout it remembers from training. So we changed one of these at a time, the way a real
home might change it, and counted how often the robot still finished the job. We ran 2,412 episodes, all in simulation
on our own desktop GPU.

## What we found

Of its two cameras, the one on its hand mattered most. With that camera blacked out it finished none of 50 episodes,
but with the table camera blacked out it still finished 25 of 50, and swinging the table camera up to 40° round the
table made no clear difference. It reads the words when the picture leaves the task open. On LIBERO-Goal, where all ten tasks start from the
same table, it finished only 9 of 100 episodes with a blank instruction, and when we gave it another task's sentence it
did that other task 96 times in 100. A polite request in everyday English worked 98 times in 100, but one misspelled
word sent it to a different job in 23 of 100 episodes, and the same request in Chinese did so in 39 of 50. It also seems to
lean on where things usually sit. With the plate moved 35 cm it finished 9 of 45. In 17 of its 36 failures it first
carried the bowl over the spot where the plate used to be (5 of them in task 8, whose bowl starts beside that spot), and
in all 36 it still held a bowl at the step limit.

Every condition we ran, next to the normal run on the same starting scenes:

| Exp. | What we changed | Suite | Finished the task | Normal run, same scenes | Records |
|---|---|---|---|---|---|
| 1 | blank instruction | Spatial | 66 of 100 | 98 of 100 | [`exp1/spatial-blank`](stage1/runs/exp1/spatial-blank/episodes.jsonl) |
| 1 | blank, and the text hidden from the model | Spatial | 73 of 100 | 98 of 100 | [`exp1/spatial-blank-masked`](stage1/runs/exp1/spatial-blank-masked/episodes.jsonl) |
| 1 | blank instruction | Goal | 9 of 100 | 96 of 100 | [`exp1/goal-blank`](stage1/runs/exp1/goal-blank/episodes.jsonl) |
| 1 | blank, and the text hidden from the model | Goal | 9 of 100 | 96 of 100 | [`exp1/goal-blank-masked`](stage1/runs/exp1/goal-blank-masked/episodes.jsonl) |
| 1 | another task's sentence | Goal | 0 of 100 (did the task the sentence named 96 times) | 96 of 100 | [`exp1/goal-other-task`](stage1/runs/exp1/goal-other-task/episodes.jsonl) |
| 2 | LIBERO-PRO's paraphrase ("place the bowl on the stove") | Goal | 70 of 77 | 73 of 77 | [`exp2/goal-paraphrase`](stage1/runs/exp2/goal-paraphrase/episodes.jsonl) |
| 2 | a natural request ("could you set the bowl on the stove for me?") | Goal | 98 of 100 | 96 of 100 | [`exp2/goal-natural`](stage1/runs/exp2/goal-natural/episodes.jsonl) |
| 2 | the same request in Chinese ("把碗放到炉子上") | Goal | 6 of 50 | 48 of 50 | [`exp2/goal-chinese`](stage1/runs/exp2/goal-chinese/episodes.jsonl) |
| 2 | one typo ("put the bwol on the stove") | Goal | 74 of 100 | 96 of 100 | [`exp2/goal-typo`](stage1/runs/exp2/goal-typo/episodes.jsonl) |
| 3 | hand camera black | Spatial | 0 of 50 | 49 of 50 | [`exp3/spatial-wrist-black`](stage1/runs/exp3/spatial-wrist-black/episodes.jsonl) |
| 3 | table camera black | Spatial | 25 of 50 | 49 of 50 | [`exp3/spatial-table-black`](stage1/runs/exp3/spatial-table-black/episodes.jsonl) |
| 4 | table camera moved 5° round the table | Spatial | 49 of 50 | 49 of 50 | [`exp4/spatial-cam-s1`](stage1/runs/exp4/spatial-cam-s1/episodes.jsonl) |
| 4 | table camera moved 10° | Spatial | 47 of 50 | 49 of 50 | [`exp4/spatial-cam-s2`](stage1/runs/exp4/spatial-cam-s2/episodes.jsonl) |
| 4 | table camera moved 20° | Spatial | 49 of 50 | 49 of 50 | [`exp4/spatial-cam-s3`](stage1/runs/exp4/spatial-cam-s3/episodes.jsonl) |
| 4 | table camera moved 40° | Spatial | 48 of 50 | 49 of 50 | [`exp4/spatial-cam-s4`](stage1/runs/exp4/spatial-cam-s4/episodes.jsonl) |
| 4 | table camera moved 75° | Spatial | 28 of 50 | 49 of 50 | [`exp4/spatial-cam-s5`](stage1/runs/exp4/spatial-cam-s5/episodes.jsonl) |
| 5 | plate moved 7 cm | Spatial, tasks 1–9 | 42 of 45 | 44 of 45 | [`exp5/spatial-plate-d1`](stage1/runs/exp5/spatial-plate-d1/episodes.jsonl) |
| 5 | plate moved 14 cm | Spatial, tasks 1–9 | 39 of 45 | 44 of 45 | [`exp5/spatial-plate-d2`](stage1/runs/exp5/spatial-plate-d2/episodes.jsonl) |
| 5 | plate moved 35 cm | Spatial, tasks 1–9 | 9 of 45 | 44 of 45 | [`exp5/spatial-plate-d3`](stage1/runs/exp5/spatial-plate-d3/episodes.jsonl) |
| 6 | 1 refinement step instead of 10 | Spatial | 50 of 50 | 49 of 50 | [`exp6/spatial-steps1`](stage1/runs/exp6/spatial-steps1/episodes.jsonl) |
| 6 | all 10 actions of a chunk run before it looks again, instead of 5 | Spatial | 48 of 50 | 49 of 50 | [`exp6/spatial-replan10`](stage1/runs/exp6/spatial-replan10/episodes.jsonl) |

The normal run is the published model run by us, with nothing changed. It finished 493 of 500 Spatial episodes and
484 of 500 Goal episodes. Our poster is [`poster/group19-poster.pdf`](poster/group19-poster.pdf).
[`stage1/results/overview.md`](stage1/results/overview.md) has all the results and what we read from them, and
[`stage1/results/`](stage1/results/) has one page per experiment.

## The headline numbers in one command

```sh
python3 stage1/results_table.py
```

This reads the 2,412 episode records in `stage1/runs/` and prints the table above. It then prints a second table with
the comparisons on our poster, where each change is set against the whole normal run with Fisher's exact test and a 95%
interval. That's the test we fixed in [`stage1/design.md`](stage1/design.md) before most of experiments 2 to 6 ran.
Both tables go into [`stage1/results/table.md`](stage1/results/table.md), and every row there links to the records it
was counted from. The script needs only Python 3.8 or newer, with no packages, no GPU and no simulator.

## Where the data comes from

We trained nothing and collected no demonstrations. Our data are the records of the episodes we ran.

The model is `pi05_libero`, which is π0.5 fine-tuned on LIBERO by Physical Intelligence. openpi's server downloads it
from `gs://openpi-assets/checkpoints/pi05_libero` (12.44 GB, a public bucket), and we ran it with openpi at commit
`215abfb`.

The tasks and their starting scenes come from LIBERO (Liu et al., 2023), at the commit openpi pins, `f78abd6`. We used
two suites. Each has 10 tasks, and each task has 50 stored starting scenes. The normal run used all 50, and the
changed conditions used the first 5 or 10.

Our runner, [`stage1/run_libero.py`](stage1/run_libero.py), writes one JSON line per episode into
`stage1/runs/<experiment>/<condition>/episodes.jsonl` as the episode ends. The line holds the task, the sentence we
sent, whether the robot succeeded and at which step, which other tasks' goals came true on the way, and every setting
of the condition. Next to each file, `client.log` holds the exact command and everything the runner printed, and
`inputs/` holds the first request sent to the model: both camera images and the JSON around them. The queue that ran
the experiments logged its events in `stage1/runs/queue/events.log`. The videos of every episode (about 530 MB) stay
on our machine.

Some numbers we compare with or borrow come from other work: openpi's 98.8% and 98.0%, LIBERO-CF's 68.2% and 10.2%
for this model with a blank instruction, LIBERO-PRO's reworded instructions and the distances it moves objects by, and
LIBERO-Plus's results with moved cameras. Each is quoted, with its source and the date we read it, in
[`library/papers.yaml`](library/papers.yaml).

## Installing and running it again

You need an NVIDIA GPU with more than 8 GB of memory (openpi's figure for running π0.5). Ours was one desktop card
with 12 GB, under WSL2 on Windows. The setup is in [`stage1/README.md`](stage1/README.md#setup): openpi in `~/openpi` at
`215abfb`, a Python 3.11 environment for the model server and a Python 3.8 one for the LIBERO simulator, both made with
uv, and a small LIBERO config file. Clone this repository to `~/vla_final`, because `stage1/plan.yaml` starts the
model server from there. Then, from that folder:

```sh
# 1. The normal run, 500 episodes per suite, on openpi's own server
stage1/start_server.sh stage1/runs/repro/server.log scripts/serve_policy.py --env LIBERO
source ~/openpi/examples/libero/.venv/bin/activate
source stage1/gpu_env.sh
python stage1/run_libero.py --port 8011 --label original --task-suite-name libero_spatial --num-trials-per-task 50 --out-dir stage1/runs/repro/spatial &
python stage1/run_libero.py --port 8011 --label original --task-suite-name libero_goal --num-trials-per-task 50 --out-dir stage1/runs/repro/goal
wait
kill -INT -- -$(cat stage1/runs/repro/server.log.pid)

# 2. Experiments 1 to 6: every condition in stage1/plan.yaml, two at a time, on our own server, which it starts
~/openpi/examples/libero/.venv/bin/python stage1/run_queue.py

# 3. Count
python3 stage1/results_table.py
```

Our normal run took from 21:27 to 23:52 on 2026-11-18, with the two suites running side by side. It used the runner as
it was committed on 2026-11-12 (a copy is [`stage1/runs/repro/run_libero_7db4e1a.py`](stage1/runs/repro/run_libero_7db4e1a.py)).
Today's runner does the same as long as none of the switches added later are on. The queue skips every episode that's
already in the records, so to run everything again, move `stage1/runs/` aside first. What can go wrong on WSL2, and how
we dealt with it, is at the end of [`stage1/README.md`](stage1/README.md).

## From a number to the file that made it

| Where you read the number | Where it comes from |
|---|---|
| our write-up | its Table 2 is table 2 of [`stage1/results/table.md`](stage1/results/table.md); every other count in its results is on its experiment's page in [`stage1/results/`](stage1/results/) (the normal run's in [`repro.md`](stage1/results/repro.md)), and the counts it takes from our critical review are in [`stage1/review/2026-12-09-red-team.md`](stage1/review/2026-12-09-red-team.md) |
| the poster ([`poster/group19-poster.pdf`](poster/group19-poster.pdf)) | [`poster/README.md`](poster/README.md) takes each number on it to its file; most are in [`stage1/results/table.md`](stage1/results/table.md), made by `python3 stage1/results_table.py`, where each row links its records |
| the table in [`stage1/results/overview.md`](stage1/results/overview.md) | table 1 of the same file, from the same command |
| an experiment's own page ([`stage1/results/`](stage1/results/)) | its first paragraph names its records folder and the `stage1/summarise.py` command that counts them; times come from `stage1/runs/queue/events.log` |
| how a condition was run | its folder's name is a condition in [`stage1/plan.yaml`](stage1/plan.yaml), and `client.log` in the folder shows the command that ran |
| a sentence we sent, or a scene we changed | [`stage1/conditions/`](stage1/conditions/), applied by `run_libero.py` and [`stage1/perturb.py`](stage1/perturb.py) |
| a number from another paper | [`library/papers.yaml`](library/papers.yaml), with the quote and the date we read it |

The counts in "What we found" above are in the same file: tables 1 and 2, and table 3 for the 17 of 36.

## What's in the repo

| Path | What it holds |
|---|---|
| [`stage1/run_libero.py`](stage1/run_libero.py) | runs the model on chosen LIBERO tasks under one condition and logs every episode; built on openpi's `examples/libero/main.py` |
| [`stage1/serve_policy.py`](stage1/serve_policy.py) | openpi's model server with two switches a request can carry, one that hides the text from the model and one that sets fewer refinement steps |
| [`stage1/perturb.py`](stage1/perturb.py), [`scene_check.py`](stage1/scene_check.py) | move the table camera or the plate before an episode starts, and check every moved scene before any run |
| [`stage1/run_queue.py`](stage1/run_queue.py), [`plan.yaml`](stage1/plan.yaml), [`conditions/`](stage1/conditions/) | the queue that ran every condition unattended, the plan it ran, and the sentences and scene changes the conditions use |
| [`stage1/results_table.py`](stage1/results_table.py), [`summarise.py`](stage1/summarise.py) | count the records |
| [`stage1/start_server.sh`](stage1/start_server.sh), [`gpu_env.sh`](stage1/gpu_env.sh), [`gpu_guard.py`](stage1/gpu_guard.py), [`mem_guard.py`](stage1/mem_guard.py) | start the server and keep a long run healthy on a 12 GB card that Windows shares |
| [`stage1/record_calls.py`](stage1/record_calls.py) | records every model call of one episode, for the website's figures |
| [`stage1/design.md`](stage1/design.md) | our plan, with the comparisons and the test, committed on 2026-11-19 |
| [`stage1/results/`](stage1/results/) | the write-ups and the results table |
| [`stage1/runs/`](stage1/runs/) | the records of every episode |
| [`stage1/review/`](stage1/review/) | a critical review of our claims (2026-12-09), which the poster's claims follow |
| [`poster/`](poster/) | our poster as PDF and PowerPoint, the text we wrote it from, and the scripts that draw its pictures |
| [`laundry/`](laundry/) | stage 2, laundry folding in simulation: a setup script and a runbook that were written but never run, so no result here depends on them |
| [`docs/`](docs/) | a website that teaches the background, from what a VLA is to what other groups found |
| [`tools/`](tools/) | the scripts that drew the website's figures and clips |
| [`library/`](library/) | every paper, clip time, image licence and checked number we used, with its source and the date we checked it |
| [`topic.md`](topic.md) | our question and our plan, from 2026-11-11 |
| [`progress.md`](progress.md) | a summary we wrote on 2026-11-18 for our mid-project presentation |

## The background

If VLAs, π0.5 or LIBERO are new to you, the website teaches them in short chapters, with diagrams you can play with:
**[blueif16.github.io/vla_final](https://blueif16.github.io/vla_final/)**. The same chapters are in
[`docs/learn/`](docs/learn/README.md) as markdown, and each one ends with questions to check yourself and lists its
sources.
