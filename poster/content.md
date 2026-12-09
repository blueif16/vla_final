# Poster content, the master copy

This file holds everything that goes on our CS 6180 poster. We change things here first and copy them into the
PowerPoint file afterwards, so this file is the truth and the PowerPoint is a copy of it. How to edit the PowerPoint is
in [`README.md`](README.md).

Draft 2, 2026-12-09, written by Claude for Shiran and Jingyi, and on the poster since the same day (title option 1
standing in). Nothing here is decided until both of you agree, and the
open choices come first. The pictures and the table of numbers are made by [`make_figures.py`](make_figures.py) from
our own episode records, stills and videos, into [`assets/`](assets/). Run it again after any change:

```bash
~/openpi/.venv/bin/python poster/make_figures.py
```

## Who it's for and what it must do

Most people at the session won't know what a VLA is, what LIBERO is, or how a robot model is tested. So the poster has
to do three things, in this order (Shiran, 2026-12-09):

1. Introduce the field well enough that a newcomer understands what the robot is and why the question matters.
2. Tell one story: what the robot really relies on, asked through one change at a time.
3. Show how carefully the experiment was run, without losing the reader in it.

The claims follow the red-team review of 2026-12-09 ([`stage1/review/2026-12-09-red-team.md`](../stage1/review/2026-12-09-red-team.md))
and the reporting rules of the `reporting-and-archiving-findings` skill: what our planned tests show is kept apart from
what we think is going on, every change comes with its size and interval, and every departure from the plan is listed
at the end.

## Still open

1. **Title.** Pick one below, or mix them.
2. **Space for what comes next.** The "Next" text below can take the bottom of the right column, or we can leave white
   space there.
3. **The two-kitchens picture.** Ours (`assets/two-kitchens.png`, from our own runs) or LIBERO's own figure of the ten
   Goal jobs on one table (`docs/assets/img/libero-goal.jpg`, CC BY 4.0, credit "Liu et al. 2023, Fig. 10").
4. **Sharper frames.** The simulator renders each camera at 224 pixels, so frames print at about 100 dpi at these
   sizes. Re-rendering a few at high resolution means running the simulator, which needs a go-ahead first.
5. **QR code.** It could point to our site or to the results on GitHub, once the results pages carry the review's fixes.
6. **Whether to name the reviewer** in the Approaches text as an AI agent (it was a Claude subagent), or leave that line
   out.

## Title (shape 1)

Option 1 (Claude's pick):

> Words, eyes or habit? What a robot AI really relies on, tested in 2,412 kitchen runs

Option 2:

> Is the robot listening? We changed one thing at a time to find out what π0.5 relies on

Option 3:

> Does the robot read the instructions? 2,412 controlled tests of the π0.5 robot model

## Author line (shape 2)

Already on the poster:

> Jingyi Fu and Shiran Wang · Group 19 · CS 6180, Khoury College

## Background (shapes 4 and 3, picture in shape 6)

> A new kind of robot AI looks at camera pictures, reads an instruction and sends back the robot's next movements, all
> in one model. It's called a vision-language-action model, or VLA. Physical Intelligence built π0.5 to work in homes
> it has never seen. We tested the version they trained on LIBERO, a simulated kitchen with one robot arm.

(The homes: the π0.5 paper's goal of a robot that cleans a kitchen or bedroom in a home it has never seen, as chapter 2
of `docs/learn/` reports it.)

Picture: `assets/how-it-works.png` (made by us, 9.4 × 4.6 in), in the picture slot under the text. It's drawn in
Physical Intelligence's own diagram colours (see "One look for every picture" below): a beige model box, the
vision-language part in sage, the action expert in gold as in Pi's own figure, blue picture pieces and salmon word
pieces, black hard shadows and a faint grid. It shows one real model call from our runs (LIBERO-Spatial task 0,
call 7, `stage1/runs/recorded-call-spatial0/`): the two pictures exactly as the model got them and that run's
instruction, cut into pieces that the vision-language model reads together; the action expert writing the moves in 10
refinement steps; the 10 planned moves, of which the arm makes 5; and the loop back to new pictures. The parts and
counts come from openpi's `pi05_libero` config (PaliGemma with a 300M action expert, `action_horizon=10`, 10 sampling
steps) and its LIBERO client (`replan_steps=5`). Caption:

> This is one real step from our runs. The model gets two pictures and the instruction, plans ten moves, and looks
> again after the arm makes five.

## Problem statement (shapes 14 and 5)

> openpi reports that π0.5 finishes 98.8% of the jobs in one LIBERO test set and 98.0% in another. A score that high
> hides how the robot gets there. It could be reading the words, watching its two cameras, or repeating what it did on
> this table in training. In a normal test those three robots score the same. In a real home, where people word things
> their own way and furniture gets moved, they would behave very differently. So we asked what π0.5 really relies on:
> the words, its eyes or habit.

Picture: `assets/three-robots.png` (made by us, 9.4 × 1.95 in), under the text, filling the column's last gap. It draws
the paragraph's three robots as three cards, each "98% on the test", each failing somewhere else: the one that goes by
the words "fails when it can't read the request", the one that goes by its eyes "fails when one table fits many jobs",
the one that goes by habit "fails when anything is moved". The cards' colours are the diagram's: salmon for the words,
blue for the pictures, sage for habit. It shows possibilities, not data.

## Approaches, upper box (shapes 15 and 7)

> We tested it the way you test any cause: change one thing, keep everything else the same, and count.
>
> First we ran the model exactly as published, and it matched, finishing 493 of 500 runs in LIBERO-Spatial and 484 of
> 500 in LIBERO-Goal. Then we changed one thing at a time, the way a real home might, and replayed the same starting
> scenes. Before the runs we wrote down the plan, how many runs each change gets and the test we would use. Every
> number here was recounted from the raw records, and a reviewer whose only job was to find weak points checked our
> conclusions before we printed them.

Picture: `assets/two-kitchens.png`, with this text under it. On the left, LIBERO-Goal's one starting table (task 0,
starting state 0, rendered by `poster/scene_marks.py` with the runner's own steps, so it is the picture the model gets
at the start), with gold rings on the five movable things the ten jobs use and chips on them and on the cabinet and
the rack. The rings come from the simulator: the box around each object's geometry, projected into the picture
(`assets/scene-marks/marks.json`); only the chips' places were chosen by eye. On the right, four LIBERO-Spatial tables
(tasks 0, 3, 5 and 6, first frame of the normal run). LIBERO-Spatial has nine starting tables for its ten jobs, so the
note under them says "four of its jobs, four tables".

> The two test sets play different roles. In LIBERO-Goal ten jobs start from one table, so only the words say which
> job you want. In LIBERO-Spatial most jobs start from their own table, so the picture alone can give the job away.

## Approaches, lower box (shape 10): what the changes looked like

Picture 1: `assets/what-we-changed.png` (labels are part of the picture), full width. The first three frames are the
scene-check stills of LIBERO-Spatial task 7; the plate frame is rendered again by `poster/scene_marks.py` so the
picture and its rings come from one run. Its rings are measured in the simulator, as in `stage1/scene_check.py`: the
plate's old spot (the radius `check()` uses) dashed in ink, its new spot in gold. Red and green were dropped because
colour-blind readers can't tell them apart. Caption, one line:

> The dashed ring marks where the plate used to be, and the gold ring where it is now.

Pictures 2 and 3 didn't fit on the poster in draft 2. They'd go side by side under it, each with its caption:

`assets/moment-typo-stove.png` (frame 150 of `goal-typo_t1_trial00_failure.mp4`; left half the table camera, right half
the hand camera):

> Asked to "put the bwol on the stove", the robot switched the stove on (the red rings, top left) and never touched
> the bowl.

`assets/moment-hand-black.png` (frame 140 of `spatial-wrist-black_t5_trial02_failure.mp4`; the right half is the black
picture the model got from its hand camera):

> With its hand camera blacked out, the robot moved its hand over the right bowl and hovered there until time ran out.

A spare, if there's room: `assets/moment-no-sentence.png` (our 2026-11-11 run):

> With the instruction erased, the robot put the cookie box on the plate, which no job asks for.

## Results (shapes 9 and 8)

> The robot handled everyday rewording, a bumped camera and less thinking time. One misspelt word, a request in
> Chinese or a covered hand camera threw it off.

Picture: `assets/results-chart.png` (on the paper card, rendered 8.75 × 7.1 in, placed 600 pt wide to leave the
conclusions room). Under it, in small type:

> Each bar is one change, and the black tick marks the normal run. A short blue bar means the robot needs what we
> changed, expected when a person would be stuck too and a weakness when a person would cope. Red means it did another
> job. Bold changes pass our planned test.

A longer version, if we find room: with no sentence on the one-table kitchen nobody could know which of ten jobs you
want, so a short bar there is expected; one misspelt word wouldn't stop a person, so a short bar there is a weakness;
orange is the robot doing some other job instead, such as switching on the stove.

## Conclusions (shapes 13 and 11)

Rewritten twice on 2026-12-09. Shiran first asked for decisive conclusions that answer the question, then: "that
conclusion is not like results. It's not just stating facts. A conclusion is that you actually need to conclude
something … draw useful, real answers." So the box now opens with the answer and then says what the results mean, each
point resting on numbers from the chart. What stays off, and why: that the words only choose from a menu of practised
jobs (every sentence we sent named one, so we never tested a new job) and that it goes mostly by its hand camera (a
black picture is out of its training); see `stage1/review/2026-12-09-red-team.md`, C2 and C3. Also off, for room: one
refinement step instead of ten still finished 50 of 50, so on these jobs the action expert could do a tenth of the
work (it's in the chart).

The answer, in bold:

> π0.5 needs both its eyes and the words, and when the words fail it falls back on habit instead of stopping.

What it means, three paragraphs, each opening with its point in bold (set at 19 pt to fit):

> **A high score doesn't prove a robot listens.** Where most jobs have their own table, it finished 66 of 100 runs
> with no instruction, so two thirds of its score there needs no words. Only a table shared by many jobs, where it
> finished 9 of 100 without words, shows whether it listens.
>
> **Its mistakes look like work.** One misspelt word cut it to 74 of 100 and Chinese to 6 of 50. When the words
> failed, it did another job it knew. Asked to put the "bwol" on the stove, it switched the stove on in 9 of 10 runs. A
> robot in a home would need a way to notice it hasn't understood.
>
> **It looks, but only so far.** It isn't replaying a memorised motion, because it still found the plate moved 7 cm
> (42 of 45). It fell to 28 of 50 with the camera swung 75° and 0 of 50 with the hand camera blacked out.

Where the numbers come from: 66/100 against 493/500 (Spatial, no sentence; 66 is two thirds of 98.6); 9/100 (Goal,
no sentence); 74/100 and 6/50 (Goal typo and Chinese); the stove switched on in 9 of 10 "bwol" episodes
(`stage1/results/exp2.md`, typo table); 42/45, 28/50 and 0/50 (Spatial plate and camera runs). All are in
`assets/numbers.md` except the stove count. Cut for room in the last fit: "which a person would read past", everyday
rewording 98/100 and the table camera swung 40° (48/50), all still in the chart.

Limits, in smaller type:

> One fine-tuned model, in simulation, with 5 or 10 runs per job. A black picture isn't the same as a missing camera,
> and the plate moved 35 cm also ended up right by the robot's base.

## Next (not on the poster in draft 2; open, see "Still open" 2)

> Next we'll test our reading: leave the hand camera out instead of blacking it out, ask for new pairings of known
> objects and places, and give a sentence that contradicts the table. Then we take the same questions to laundry
> folding with two robot arms.

## References (one line of 13 pt grey text along the bottom margin; the template's References heading was removed)

> Physical Intelligence (2025). π0.5: a Vision-Language-Action Model with Open-World Generalization. arXiv 2504.16054.
> openpi, github.com/Physical-Intelligence/openpi.
> Liu et al. (2023). LIBERO: Benchmarking Knowledge Transfer for Lifelong Robot Learning. arXiv 2306.03310.
> Fang et al. (2026). When Vision Overrides Language (LIBERO-CF). arXiv 2602.17659.
> Zhou et al. (2025). LIBERO-PRO. arXiv 2510.03827.
> Fei et al. (2025). LIBERO-Plus. arXiv 2510.13626.

## One look for every picture

Every picture uses Physical Intelligence's diagram palette, sampled from their π0.5 figures on 2026-12-09: warm paper
(#f5f4ef) cards with rounded corners, ink (#191919) borders with a small hard shadow on photos, labels in TX-02 (the
poster's heading font), and gold (#fbd45b) only for the thing to look at. Colours keep one meaning across pictures:
salmon is the words, blue the cameras' pictures, sage the vision-language part and habit, gold the moves and the rings.
The chart's outcome colours are Pi's blue and salmon deepened until the dataviz validator passed every check on the
paper colour: did the job asked #3f7fb0, did a different job #cc6449, did no job #d6d0c0. The Goal and Spatial chips
(sage and soft gold) are the same in the chart and the two-kitchens picture.

## The numbers behind the poster

The full table, with every change's counts, its difference from the normal run in points, the 95% interval and p, is
[`assets/numbers.md`](assets/numbers.md). It's rebuilt by `make_figures.py` from `stage1/runs/*/*/episodes.jsonl`. A
few numbers on the poster come from elsewhere:

| Number | Source |
|---|---|
| openpi's 98.8% and 98.0% | openpi README, `library/papers.yaml` key `openpi` |
| 2,412 runs | all `episodes.jsonl` lines in `stage1/runs/repro` and `stage1/runs/exp1` to `exp6`, counted 2026-12-09 (includes the two hidden-text conditions not on the chart) |
| the stove in "put the bwol on the stove" | `stage1/results/exp2.md`, Clips: stove on at step 88, bowl never moves |
| plate at 35 cm near the robot's base | `stage1/runs/scene-check/plate_verify.json`, `reach_m_range` 0.3902–0.4227 m (7 cm: 0.6615–0.6961 m) |

## Planned before the runs, and found afterwards

`stage1/design.md` is our plan. It fixed the conditions, the runs per condition, the baseline (the whole normal run)
and the test (Fisher's exact test, p < 0.05), and it was committed on 2026-11-19 at 03:13 and never edited after. The
typo, Chinese and everyday-rewording runs and experiments 3 to 6 ran after that commit (one everyday-rewording run
ended two seconds before it). So:

- **Planned and tested as planned:** every "clear" or "not clear" verdict in the chart's change column, for those
  conditions.
- **Planned, but with no proof of order:** experiment 1 (no sentence, another task's sentence) and LIBERO-PRO's
  rewording. Their runs finished before the plan was committed; the plan's own note says it was written without
  looking at results.
- **Counted as planned, read afterwards:** which other job the robot did. Counting it was planned in `topic.md`; what
  we make of it is our reading.
- **Found afterwards (exploratory):** everything under "What we think is going on". The robot doing a familiar job
  instead of stopping, the hand camera guiding the grasp, and expecting things where they sat in training are leads
  for the next tests, not findings.

`prereg.sh audit` from the preregistering skill doesn't apply: `design.md` wasn't frozen with it, and its commit also
holds experiment 1's results.

## Departures from the plan

1. The results overview (`stage1/results/overview.md`) compared each change with the normal run on the same starting
   scenes only. The plan compared with the whole normal run, and the poster follows the plan. This changes two
   verdicts: the plate moved 14 cm is a clear drop (39/45 against 444/450, p = 0.00025), and so is LIBERO-PRO's
   rewording (70/77 against 484/500, p = 0.024).
2. The chart pools the table camera at 5°, 10°, 20° and 40° into one row. The plan tested each angle, and none is clear
   on its own (49, 47, 49 and 48 of 50).
3. The plan had no correction for making 16 comparisons. With a Bonferroni correction (p < 0.0031), the 7 cm plate
   (p = 0.04) and LIBERO-PRO's rewording (p = 0.024) would no longer count as clear. Every other clear verdict stays.
4. The two hidden-text conditions of experiment 1 aren't on the chart. They gave the same result as a blank sentence
   (9/100 on Goal, 73/100 on Spatial against 66/100).
5. At 35 cm the plate ended right in front of the robot's base, so distance and an awkward place are mixed in that
   row. We found this after the runs.
6. The guesses in `design.md` were written by an agent, and Shiran's and Jingyi's guess lines are empty. The poster
   doesn't use them.
