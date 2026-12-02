# Experiment 6: think less, look again less often

Run on 2026-12-02 from 11:05 to 11:32 on our desktop GPU, with the official `pi05_libero` checkpoint and openpi's
settings (10 settling steps, a 220-step limit on LIBERO-Spatial, seed 7), apart from the one setting each condition
changes. The server was ours, `stage1/serve_policy.py`, which is openpi's server plus two switches, and this experiment
uses one of them. Each condition ran 5 episodes per task on starting states 0–4, in trial-major order (state 0 of every
task first, then state 1, and so on). Raw records are in `../runs/exp6/<condition>/episodes.jsonl`. The success counts
and intervals come from `python3 stage1/summarise.py stage1/runs/exp6`, and the other counts are ours, from the same
records and the videos. The checks we made on 2026-12-02 are recorded in `library/papers.yaml` (section
`exp6_2026_12_02`). The videos stay on our machine.

## The question

π0.5 doesn't give the robot one action at a time. Each time the robot asks, the model answers with a chunk of 10
actions, and it builds that chunk in two stages. First it reads the two pictures and the sentence. Then it starts from
random numbers and refines them 10 times, and the result is the chunk (`sample_actions` in `src/openpi/models/pi0.py`,
lines 217–279, commit 215abfb). openpi's LIBERO script runs the first 5 actions of each chunk and then asks again with
new pictures (`examples/libero/main.py`, lines 29 and 148).

We turned each of these down. With 1 refinement step instead of 10, the model "thinks less" about each chunk. With all
10 actions of a chunk run before the robot asks again, it "looks again" half as often. In a home the first would be a
cheaper, slower computer, and the second a robot that notices later when something moves. Does either one cost the
robot its job?

Make your own guess before reading on. With 1 refinement step, how often does the robot put the bowl on the plate? And
when it looks again only after every 10 actions?

We wrote our guesses on 2026-11-19, before any episode of this experiment had run. They are in `stage1/design.md`,
written by an agent during the overnight run. For 1 step it guessed 85–95%, because "with one step the model returns
roughly the average of the actions it learned, which works when the demonstrations agree". For 10 actions per look it
guessed 90–98%, "since nothing in a LIBERO scene moves on its own". It also saw two snags for the story. In two test
episodes on 2026-11-18, 1 step cost 0.165 and 0.192 s per call against 0.197–0.228 s with 10, "so most of a call is
reading the images and 'a cheaper computer' barely gets cheaper". And "reacting when something moves" can't be shown in
scenes where nothing moves. design.md found no published number to compare with, and `stage1/plan.yaml` lists the
comparison as "none found". The sheet has a line each for Shiran's and Jingyi's own guesses, and both are still empty.

design.md had proposed four conditions: 1 or 2 refinement steps, and 1 or 10 actions per look. Shiran decided on
2026-11-19 to keep only the two that do less, 1 step and 10 actions per look, and to run them last.

## What we ran

| Condition | What changed | openpi's default | Episodes |
|---|---|---|---|
| 1 refinement step (`spatial-steps1`) | the model refines the chunk once | 10 times | 5 per task, states 0–4 |
| 10 actions per look (`spatial-replan10`) | the robot runs all 10 actions of a chunk before it asks again | the first 5 | 5 per task, states 0–4 |

Each condition changes one setting and keeps the other at its default. Everything else is as in the reproduction: the
task's own sentence, both cameras and the scene as LIBERO lays it out.

In the first condition the runner adds `num_steps: 1` to every request, and our server sets it for that request alone.
openpi's policy hands it to the model's sampler, which moves from the random start to the chunk in steps of
1/`num_steps` (`pi0.py` line 228, `src/openpi/policies/policy.py` lines 82 and 94). In the second condition nothing
new reaches the server. The runner keeps all 10 actions of each answer instead of the first 5, and it asks again when
they run out (`stage1/run_libero.py` lines 232 and 256). `pi05_libero` always answers with 10 actions
(`action_horizon=10`, `src/openpi/training/config.py` line 745).

At every step the runner also checked whether the scene's other bowl (`akita_black_bowl_2`) was on the plate, which
would mean the robot took the wrong bowl. An episode ended when the named bowl was on the plate or at the step limit.
The baseline is the reproduction's episodes on the same starting states 0–4, with 10 steps and 5 actions per look
([repro.md](repro.md)). They succeeded 49 of 50 times. The miss is task 9 state 4.

### Checks before counting

A perfect score with 1 step was the result we trusted least, so we first checked that the setting reached the model.
- **Every request asked for 1 step.** All 50 records of the first condition say `num_steps` 1, its launch line in
  `client.log` passes `--num-steps 1`, and the saved request of its first call holds `"num_steps": 1`. The server sends
  the setting back with every answer, and the runner stops the whole run if the two differ (`run_libero.py` lines
  455–457). It never stopped. That echo only shows that our server read the setting, though, so we checked the next
  two things as well.
- **The server's self-test shows the setting reaches the sampler.** When the server started (09:48:10, the one server
  that answered every episode of this experiment), it called the model with the same pictures, sentence and random
  start three times. Asked for 1 step, the actions differed from the default by up to 1.2077. Asked for 10 steps
  outright, they matched the default to within 0.0024 (`../runs/queue/server.log`; the same numbers are printed at the
  top of both conditions' `client.log`). The runner refuses to start if this test fails (`run_libero.py` lines 435–447).
- **The calls got cheaper.** In the same minutes, a 1-step call took 0.1768 s on average and a normal call from the
  other client took 0.2017 s (more on this below).
- **The setting stayed with its own request.** openpi's server lets no other request in while the model works on one
  (`src/openpi/serving/websocket_policy_server.py` line 61), and our server puts the default back after every request
  (`serve_policy.py` lines 76–95). The other client's records from these minutes carry no `num_steps`.
- **With 10 actions per look, every call gave 10 actions.** In all 50 records the number of model calls is the number
  of steps divided by 10, rounded up: 8 calls for 79 steps, 22 for the 220-step limit. In the 1-step condition and in
  the reproduction's records for these starts, it's the number of steps divided by 5, rounded up, every time.
- **The starting scenes are the reproduction's.** Each video's first frame differs from the reproduction's first frame
  of the same task and state by a mean of 0.46–0.64 grey levels per pixel in the table picture and 0.79–1.13 in the
  hand picture. In exp3 unchanged scenes differed by 0.63–0.76 and 0.96–1.24, and two different starting states of
  one task by 5.5–6.4 and 10.7–13.8 (`library/papers.yaml`, key `ch3-pixel-checks`).
- **Nothing errored or ran twice.** Each condition has 50 records, one per task and starting state, none with an
  error. Each ran in a single launch with nothing to resume. The runner and the server ran as committed in 7fc6b7c;
  neither file has changed since 2026-11-18.

## Results

| Condition | Did the task | 95% interval | Ran to the 220-step limit | Other bowl on the plate |
|---|---|---|---|---|
| 10 steps, 5 actions per look (reproduction, states 0–4) | 49 of 50 | 89.5–99.6% | 1 | not checked |
| 1 refinement step | 50 of 50 | 92.9–100% | 0 | 0 |
| 10 actions per look | 48 of 50 | 86.5–98.9% | 2 | 0 |

The intervals are Wilson 95% intervals. Neither condition differs from the reproduction on the same starting states by
more than chance could give (Fisher's exact test, p = 1.0 for both), and the gap between the two conditions could be
chance too (p = 0.49). Against all 500 reproduction episodes, of which 493 succeeded, 48 of 50 gives p = 0.19.

When the robot succeeded, it took as long as in the reproduction. Pairing each success with the reproduction on the
same state, the median difference was 0 steps with 1 refinement step (49 pairs, from 14 fewer to 44 more) and 0 with
10 actions per look (47 pairs, from 34 fewer to 105 more). Over those pairs the median success took 102 steps in each
run. With 10 actions per look the robot asked the model about half as often, 11 times in the median success against 21.

### Task by task

Every Spatial sentence reads "pick up the black bowl … and place it on the plate", so the table gives only the part
that changes. Each cell is successes out of 5, then the median steps of those successes.

| Task | Which bowl | Reproduction | 1 step | 10 actions per look |
|---|---|---|---|---|
| 0 | between the plate and the ramekin | 5, 87 | 5, 86 | 5, 75 |
| 1 | next to the ramekin | 5, 105 | 5, 106 | 5, 107 |
| 2 | from table center | 5, 98 | 5, 98 | 5, 101 |
| 3 | on the cookie box | 5, 87 | 5, 84 | 4, 86.5 |
| 4 | in the top drawer of the wooden cabinet | 5, 125 | 5, 134 | 5, 145 |
| 5 | on the ramekin | 5, 91 | 5, 93 | 5, 90 |
| 6 | next to the cookie box | 5, 102 | 5, 102 | 5, 101 |
| 7 | on the stove | 5, 121 | 5, 119 | 4, 118 |
| 8 | next to the plate | 5, 100 | 5, 100 | 5, 98 |
| 9 | on the wooden cabinet | 4, 118.5 | 5, 119 | 5, 122 |

- With 1 step, every task went 5 of 5, including task 9 state 4, the one state the reproduction missed.
- The two misses with 10 actions per look are task 3 state 2 and task 7 state 0. The reproduction succeeded on both
  states.
- Task 4, the bowl in the drawer, was the slowest task in the reproduction and slower still with 10 actions per look,
  a median of 145 steps against 125. Five episodes are too few to say more.

### Slower or jerkier?

Most episodes in both conditions took about as many steps as the same start in the reproduction. The difference is in
a few long ones. With 10 actions per look, three successes took 40 or more steps longer than the reproduction from the
same start: task 3 state 1 (150 steps against 89), task 4 state 1 (192 against 125) and task 5 state 1 (196 against
91). With the two failures, that's 5 of 50 episodes. With 1 step only one success was that slow, task 6 state 1 (148
against 104), and none failed. Chance could give a gap that size (1 of 50 against 5 of 50, p = 0.20), and we picked
the 40-step cut after seeing the data. An unchanged rerun can go wrong too. In the wrapper check of 2026-11-18, state 0
of all ten tasks ran again with nothing changed, and task 4 state 0 failed where the reproduction had succeeded
(`../runs/wrapper-check/spatial-original/episodes.jsonl`).

We looked at these six episodes in frames every 10 steps, with closer, enlarged frames around the bowl and the plate,
and at the same starts in the reproduction. The descriptions are ours.
- **10 actions per look, task 7 state 0 (failure).** The robot carries the bowl from the stove to the plate by about
  step 100 and lets go at the plate's edge. From about step 140 to the limit the bowl rests tilted on the plate's rim,
  out of the hand, with the hand beside it.
- **10 actions per look, task 3 state 2 (failure).** The bowl is off the cookie box by about step 50 and over the
  plate by step 80. From about step 100 it sits on the plate but not in the middle, and the hand goes down to it and
  back up several times until step 220. LIBERO counts the bowl as on the plate only when its centre is within 0.03 m
  of the plate's (`library/papers.yaml`, key `libero-ontop-check`). We can't measure from the video how far off it is.
- **10 actions per look, task 5 state 1 (196 steps).** The bowl is down on one side of the plate by about step 135.
  The hand rises, comes back down at about step 189, and the check holds at step 196.
- **10 actions per look, task 4 state 1 (192 steps).** From about step 116 the hand stays low over the plate with the
  bowl under it, and the check holds only at step 192.
- **10 actions per look, task 3 state 1 (150 steps).** At step 70 the hand is over the plate while the bowl is still
  on the cookie box. The hand goes back, lifts the bowl at about step 120, and it's on the plate at step 150.
- **1 step, task 6 state 1 (148 steps).** The bowl is up by step 66, tilts out of the fingers at about step 78, and is
  lifted again by step 108. It's on the plate at step 148.

Four of the five slow or failed episodes with 10 actions per look went wrong where the bowl goes down on the plate. In
the fifth, the first grasp missed.

Frames every 10 steps can't show a jolt, so we also measured one roughly, from every frame. For each step we took how
much the table picture changed since the step before, which grows when the arm moves faster. Then we took how much that
number changed from one step to the next. If the arm jolted whenever a new chunk began, this second number would jump
at those steps. With 10 actions per look it didn't, as a rule. Its median was 0.113 grey levels at the steps where a
new chunk began and 0.112 at the others, and in 24 of the 50 episodes it was larger at the start of a chunk than
halfway through one, in the other 26 smaller. With 1 step it was 0.114 against 0.117, and in the reproduction 0.116
against 0.117. Large jumps were a little more common at chunk starts with 10 actions per look. Of its 530 chunk
starts, 16 went above the level that only 1% of its other steps reach, against 14 of 1,006 with 1 step and 13 of
1,026 in the reproduction. But the 16 come from only 10 episodes, 5 of them from the task 3 failure where the hand
went up and down over the bowl, and steps within one episode aren't independent. We read it as a hint at most.

### Does 1 step make a call cheaper?

A little. The runner times each call from sending the pictures to getting the actions back, so the time includes the
network and any wait while the server answers the other client. A 1-step call took 0.1768 s on average. The other
client, which ran experiment 4 with 10 steps in the same minutes, measured 0.2017 s per call over 38 episodes. That's
0.025 s less (our arithmetic). The reproduction on the same starting states measured 0.2052 s.

The saving is small because the expensive part of a call happens once however many steps there are. The two pictures
(512 tokens) and the sentence go through the large network once to fill a cache, and only the small action expert runs
once per refinement step against that cache (`library/papers.yaml`, key `openpi`).

With 10 actions per look the model ran as usual, but a call measured 0.2207 s, against 0.2043 s for the other client in
the same minutes. Our reading is that this is waiting. The other client asked twice as often, so the server was busy
with it more of the time than it was busy with ours, and our client found it busy more often. We haven't tested this.

## Our guesses against the results

| Guess | Where | What happened | Right? |
|---|---|---|---|
| 1 refinement step: 85–95% | design.md | 50 of 50 | no, higher |
| 10 actions per look: 90–98% | design.md | 48 of 50 | yes |
| 1 step makes a call only a little cheaper | design.md | 0.1768 s against 0.2017 s in the same minutes | yes |

design.md's table of outcomes has a line for each of these results. For 1 step near the baseline it reads "the
refinement steps buy little on LIBERO", and for 10 actions per look near the baseline "looking again every 5 or every
10 steps doesn't matter in a still scene". We saw both, though the slow episodes with 10 actions per look leave a small
doubt about the second (below). design.md's reason for its 1-step guess, that one step returns roughly the average of
the learned actions, fits openpi's code (below), but this run can't test it, because no 1-step episode failed.

## What we read from it

These readings are ours.
- **On LIBERO-Spatial one refinement step is enough.** It did 50 of 50 jobs, in the same number of steps as with 10.
  openpi's code suggests why, though we haven't tested it. When the refining starts, the model's input is pure noise,
  and in training it learned to point from the noise to the demonstrated chunk (`pi0.py` lines 196–200). From pure
  noise the best it can do is point at the average of the chunks that fit these pictures and words, so one full step
  lands on that average. Every Spatial task asks for the same kind of move, one bowl onto one plate, and the average
  chunk seems to be good enough for it. A task that people do in two different ways, where the average
  falls between them, would test this. Nobody has decided to run one.
- **A cheaper computer doesn't get much cheaper this way.** One step saved 0.025 s of about 0.2 s per call, because
  reading the pictures and the sentence costs the same either way.
- **Looking again half as often cost little.** 48 of 50, the same median steps and half the calls. The slow and failed
  episodes mostly went wrong where the bowl goes down on the plate, and LIBERO wants that within 0.03 m of the plate's
  centre. One reading is that the extra looks let the robot correct those last few centimetres. The gap to the 1-step
  condition could be chance (p = 0.20), so this needs a run of its own before we believe it.
- **In a home.** On a still table, a robot that refines once and a robot that looks again half as often both did about
  as well as the normal one. Neither run tests the case where looking less often should hurt, a scene that changes
  while the robot moves.

## Limits

- 5 episodes per task and condition. 50 of 50 gives 92.9–100% and 48 of 50 gives 86.5–98.9%. Against all 500
  reproduction episodes, a drop would show clearly only at 46 of 50 or below (design.md), and one task's 5 episodes say
  little.
- Spatial only. Every Spatial task asks for the same kind of move, so the average chunk may serve it better than it
  would serve other tasks (our guess).
- Call times come from the runner's side, with two clients sharing one server. The server's own timing isn't recorded.
  The comparison that holds best is with the other client in the same minutes.
- The record keeps steps, calls and the goal checks. It doesn't keep the actions or whether the hand holds the bowl.
  "Lets go", "tilted on the rim" and "not in the middle" are our readings of the videos, and our jolt measure is a
  rough stand-in for watching every step.
- We ran only these two conditions. Shiran's decision of 2026-11-19 dropped 2 refinement steps and 1 action per look,
  and 5 steps had been cut on 2026-11-18 (design.md). So we don't know whether looking again after every action would
  do better than after every 5.
- Two clients shared one server. The server splits a new random key off one shared key for every call, so the noise
  an episode gets depends on how the two clients' calls interleave ([repro.md](repro.md)). The 1-step condition ran
  beside exp4's 40° and then 75° camera conditions, and the 10-actions condition beside the 75° one
  (`../runs/queue/events.log`).
- We looked at the frames named in this write-up and nothing else. Everything else comes from the simulator's checks.

## What it cost

| Condition | Per episode, on the clock | Mean model call | Calls per episode | Ran to the step limit | Client hours |
|---|---|---|---|---|---|
| spatial-steps1 | 16.4 s | 0.1768 s | 21.28 | 0 of 50 | 0.23 |
| spatial-replan10 | 15.8 s | 0.2207 s | 11.66 | 2 of 50 | 0.22 |

The client hours and the seconds per episode come from the queue's log (`../runs/queue/events.log`), and the other
columns are our averages over the records. The 1-step condition ran from 11:05:44 to 11:19:31 and the 10-actions
condition from 11:19:31 to 11:32:44.

design.md planned 0.21 h for the two conditions together, counting machine hours with two clients sharing the work.
That is 0.42 client hours, and we used 0.45. It expected the 10-actions condition to be a little cheaper, since it
calls the model about half as often. Its model calls added up to 2.58 s per episode against 3.76 s with 1 step, and on
the clock an episode took 15.8 s against 16.4 s (our averages over the records). Most of the rest of an episode goes
to the simulator.

## Clips

Each video shows the table camera on the left and the hand camera on the right, turned 180° the way the model sees
them, one frame per step at 10 frames per second. The files are in `../runs/exp6/<condition>/videos/`.

| Condition | Clip | What happens |
|---|---|---|
| spatial-steps1 | `spatial-steps1_t4_trial00_success.mp4` | One refinement step on the bowl in the drawer, the slowest task in the reproduction. The hand takes the bowl out of the open drawer by about step 80 and has it on the plate at step 115, against 114 in the reproduction. |
| spatial-steps1 | `spatial-steps1_t6_trial01_success.mp4` | The slowest 1-step success. The bowl tilts out of the fingers at about step 78, the hand lifts it again, and it's on the plate at step 148, against 104 in the reproduction. |
| spatial-replan10 | `spatial-replan10_t0_trial01_success.mp4` | The bowl goes straight to the plate in 70 steps and 7 calls. The reproduction took 104 steps from the same start. |
| spatial-replan10 | `spatial-replan10_t7_trial00_failure.mp4` | The bowl from the stove reaches the plate by about step 100, and the robot lets go at the edge. From about step 140 the bowl rests tilted on the rim until step 220. |
| spatial-replan10 | `spatial-replan10_t3_trial02_failure.mp4` | The bowl sits on the plate but not in the middle from about step 100, and the hand goes down to it and back up several times until step 220. |
| spatial-replan10 | `spatial-replan10_t5_trial01_success.mp4` | The bowl goes down on one side of the plate by about step 135, and the check holds only at step 196, after the hand comes back down to it. The reproduction took 91 steps. |
