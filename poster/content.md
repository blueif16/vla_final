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
> in one model. It's called a vision-language-action model, or VLA. We tested π0.5, an open VLA from Physical
> Intelligence, in the version they trained on LIBERO, a simulated kitchen with one robot arm.

Picture: `assets/how-it-works.png` (made by us, 9.4 × 4.6 in), in the picture slot under the text. It shows the two
camera pictures and the instruction going into π0.5, the ten moves it plans, the five the arm makes, and the loop back.
Caption:

> At each step the model gets two pictures and the instruction. It plans the arm's next ten moves, the arm makes five
> of them, and then the model looks again.

## Problem statement (shapes 14 and 5)

> openpi reports that π0.5 finishes 98.8% of the jobs in one LIBERO test set and 98.0% in another. A score that high
> hides how the robot gets there. It could be reading the words, watching its two cameras, or repeating what it did on
> this table in training. In a normal test those three robots score the same. In a real home, where people word things
> their own way and furniture gets moved, they would behave very differently. So we asked what π0.5 really relies on:
> the words, its eyes or habit.

## Approaches, upper box (shapes 15 and 7)

> We tested it the way you test any cause: change one thing, keep everything else the same, and count.
>
> First we ran the model exactly as published, and it matched, finishing 493 of 500 runs in LIBERO-Spatial and 484 of
> 500 in LIBERO-Goal. Then we changed one thing at a time, the way a real home might, and replayed the same starting
> scenes. Before the runs we wrote down the plan, how many runs each change gets and the test we would use. Every
> number here was recounted from the raw records, and a reviewer whose only job was to find weak points checked our
> conclusions before we printed them.

Picture: `assets/two-kitchens.png` (made by us from the first frame of our normal runs), with this text beside or
under it:

> The two test sets play different roles. In LIBERO-Goal ten jobs start from one table, so only the words say which
> job you want. In LIBERO-Spatial most jobs start from their own table, so the picture alone can give the job away.

## Approaches, lower box (shape 10): what the changes looked like

Picture 1: `assets/what-we-changed.png` (labels are part of the picture), full width. Caption, shortened to one line
to fit:

> The red ring marks where the plate used to be, and the green ring where it is now.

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

Picture: `assets/results-chart.png` (white panel, 9.4 × 7.6 in), full width of the box. Under it, in small type:

> Each bar is one change, and the black tick marks the normal run. A short blue bar means the robot needs what we
> changed. That's expected when a person would be stuck too, and a weakness when a person would cope. Orange means it
> did some other job instead, and bold changes pass the test we planned before the runs.

A longer version, if we find room: with no sentence on the one-table kitchen nobody could know which of ten jobs you
want, so a short bar there is expected; one misspelt word wouldn't stop a person, so a short bar there is a weakness;
orange is the robot doing some other job instead, such as switching on the stove.

## Conclusions (shapes 13 and 11)

What the tests show:

> On the one-table kitchen the words decide the job. Everyday rewording doesn't hurt, but a misspelt object name or
> another language sends the robot to a different job. The robot can't work with its hand camera covered, copes with
> the table camera moved up to 40°, and loses the plate when it moves far.

What we think is going on (our reading, not yet tested):

> When the words don't name a job it knows, the robot doesn't stop. It does a familiar job instead. Its hand camera
> seems to guide the grasp, and it seems to expect things where they sat in training.

Limits, in smaller type:

> One fine-tuned model, in simulation, with 5 or 10 runs per job. The camera, plate and thinking-time tests ran on
> LIBERO-Spatial only. A black picture isn't the same as a missing camera, and at 35 cm the plate also ended up right in
> front of the robot's base.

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
