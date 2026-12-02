# Experiment 3: cover one camera

Run on 2026-11-26 and 2026-12-02 on our desktop GPU, with the official `pi05_libero` checkpoint and openpi's settings
(5 of 10 actions run per call, 10 settling steps, a 220-step limit on LIBERO-Spatial, seed 7). The server was ours,
`stage1/serve_policy.py`, which is openpi's server plus two switches that this experiment leaves off. Each condition
ran 5 episodes per task on starting states 0–4, in trial-major order (state 0 of every task first, then state 1, and
so on). Raw records are in `../runs/exp3/<condition>/episodes.jsonl`. The success counts and intervals come from
`python3 stage1/summarise.py stage1/runs/exp3`, and the other counts are ours, from the same records and the videos.
The checks we made on 2026-12-02 are recorded in `library/papers.yaml` (section `exp3_2026_12_02`). The videos stay on
our machine.

## The question

Which camera does the robot need? At every step `pi05_libero` gets two pictures together with the sentence. One comes
from a camera that faces the robot from the other side of the table, and the other from a camera on the robot's hand.
In a home a lens can get covered, so we covered one camera at a time and counted how often the robot still put the
named bowl on the plate. Everything else stayed as usual: the other camera, the task's own sentence and the scene.

A covered camera here means an all-black picture, and as far as we can tell the model never saw one in training. In
the LIBERO data it was fine-tuned on, every frame has a real picture from both cameras (`library/papers.yaml`, key
`libero-dataset`). During training openpi only crops, tilts and recolours the pictures a little
(`src/openpi/models/model.py` lines 168–187, commit 215abfb; key `openpi-image-input-exp3`). What the model saw in
pre-training isn't public. openpi also has a way to tell the model that a camera is missing, which we didn't use. The
model has a slot for a third camera that LIBERO doesn't have, and openpi fills that slot with a black picture and a
flag that tells the model to leave it out (`src/openpi/policies/libero_policy.py` lines 62 and 68). Our black picture
went in with the flag that tells the model to use it. So this experiment is a covered lens, not a camera the robot
knows is gone.

Make your own guess before reading on. With the hand camera black, how often does the robot finish? And with the
table camera black?

We wrote our guesses on 2026-11-19, before any episode of this experiment had run. They are in `stage1/design.md`,
written by an agent during the overnight run. For the hand camera black it guessed "40–80%", because "the table camera
still shows where everything is, so the robot should get near the bowl, and we expect the misses at the grasp". For the
table camera black it guessed "0–20%", because "on Spatial the table picture is what tells the robot both which task it
is and where the bowl and plate are". design.md found no published number for π0.5 with a camera covered, and
`stage1/plan.yaml` lists the comparison as "none found". The sheet has a line each for Shiran's and Jingyi's own
guesses, and both are still empty.

## What we ran

| Condition | Picture made black | Unchanged | Episodes |
|---|---|---|---|
| hand camera black (`spatial-wrist-black`) | the hand camera's | the table picture, the sentence, the scene | 5 per task, states 0–4 |
| table camera black (`spatial-table-black`) | the table camera's | the hand picture, the sentence, the scene | 5 per task, states 0–4 |

The runner prepares both pictures the way openpi's LIBERO example does (`examples/libero/main.py` lines 115–121). It
turns them 180°, pads and resizes them to 224 × 224 pixels and converts them to 8-bit, and then it replaces one of them
with zeros (`stage1/run_libero.py` lines 221–230). It does this at every step. The video frame and the request to the
model are both built from those same two arrays afterwards, so all 44 calls of a 220-step episode got the black
picture. We checked this in three ways on 2026-12-02.
- The runner saved the request of the first call of each condition (task 0, state 0). In it the black picture is
  224 × 224 × 3 with every value 0, and it sits under the right key (`observation/wrist_image` with the hand black,
  `observation/image` with the table black). The other picture is normal, with values from 6 to 238 (table) and 2 to
  233 (hand).
- In all 100 videos, every frame's black half is 0 everywhere further than 8 pixels from the edge it shares with the
  normal picture. Inside those 8 pixels it reaches at most 8 or 9, which we read as video compression bleeding over from
  the normal picture. That's 11,000 frames with the hand black and 8,682 with the table black, and each video has
  exactly one frame per step.
- The half we didn't black out matches the first frame of the normal run on the same task and starting state. The mean
  difference is 0.63–0.76 grey levels per pixel for the table picture and 0.96–1.24 for the hand picture. In our earlier
  check, two different starting states of one task differed by 5.5–6.4 (table) and 10.7–13.8 (hand) (key
  `ch3-pixel-checks`). So the scenes and the 180° turn are the ones the normal run had. The runner gives each starting
  state the scene that openpi's own loop builds, whatever the order of episodes (`ResetStreams` in
  `stage1/run_libero.py`, checked 2026-11-18).

At every step the runner also checked whether the scene's other bowl (`akita_black_bowl_2`) was on the plate, which
would mean the robot took the wrong bowl. An episode ended when the named bowl was on the plate or at the step limit.
The baseline is the reproduction's episodes on the same starting states 0–4, with both cameras ([repro.md](repro.md)).

## Results

| Condition | Did the task | 95% interval | Ran to the 220-step limit | Other bowl on the plate |
|---|---|---|---|---|
| both cameras (reproduction, states 0–4) | 49 of 50 | 89.5–99.6% | 1 | not checked |
| hand camera black | 0 of 50 | 0.0–7.1% | 50 | 0 |
| table camera black | 25 of 50 | 36.6–63.4% | 25 | 0 |

The intervals are Wilson 95% intervals. Both drops are far too large for chance (Fisher's exact test against the normal
run on the same states, p < 0.001 for each), and so is the gap between the two conditions (p < 0.001). Of the 25
states that failed with the table camera black, 24 succeeded with both cameras. The other one, task 9 state 4, is the
only state that failed in the normal run as well.

With the table camera black, the successes were a little slower. On the 25 states where both runs succeeded, the median
was 109 steps against 98 with both cameras, and the same state took a median of 16 steps longer (from 16 fewer to 81
more).

### Task by task

Counts are out of 5. The third column is our reading, by eye, of the hand picture that the model got on its first
call (the first frame of each table-black video). All five starting states of a task looked alike in this.

| Task | Which bowl | Named bowl in the hand picture at the start | Both cameras | Hand black | Table black |
|---|---|---|---|---|---|
| 0 | between the plate and the ramekin | yes | 5 | 0 | 5 |
| 1 | next to the ramekin | no | 5 | 0 | 2 |
| 2 | from table center | yes | 5 | 0 | 5 |
| 3 | on the cookie box | yes, at the top edge | 5 | 0 | 5 |
| 4 | in the top drawer of the wooden cabinet | no | 5 | 0 | 1 |
| 5 | on the ramekin | yes, at the right edge (the other bowl is at the top edge) | 5 | 0 | 1 |
| 6 | next to the cookie box | no (the other bowl, on the stove, is) | 5 | 0 | 4 |
| 7 | on the stove | yes | 5 | 0 | 0 |
| 8 | next to the plate | no | 5 | 0 | 0 |
| 9 | on the wooden cabinet | no (the other bowl, on the stove, is) | 4 | 0 | 2 |

At the start the hand is held above the table in front of the robot, and its camera looks down over much of the
table. It sees the stove, a corner of the cabinet, the cookie box, the plate and the ramekin, and on some tasks a
bowl.

- With the hand camera black, every task went 0 of 5.
- With the table camera black, tasks 0, 2 and 3 went 5 of 5, and in all three the named bowl is in the hand picture
  from the first step.
- Seeing the bowl at the start doesn't decide it, though. On the five tasks whose named bowl is in the hand picture at
  the start the robot finished 16 of 25, and on the other five it finished 9 of 25. With 25 episodes each, chance could
  give a gap that size (p = 0.089). Task 7's bowl sits in plain view on the stove and the robot failed all five, while
  task 6's bowl starts out of view and it finished four.
- Tasks 7 and 9 start from the same table, one bowl on the stove and one on the cabinet
  ([exp1-shared-table.md](exp1-shared-table.md)), and only the sentence says which one to take. With the table camera
  black the hand picture shows only the stove bowl at the start, in both tasks. In task 7 the hand went to the stove
  bowl in all five episodes. In the three task 9 failures it went to the cabinet bowl, which it couldn't see at the
  start, and the other two task 9 episodes put the cabinet bowl on the plate. The other bowl never reached the plate in
  any of the 100 episodes.

### What it did instead

These descriptions are ours, from the videos. A table-black video shows only the hand picture, because the runner saves
the frames after the blackout, and a hand-black video shows only the table picture.

**With the hand camera black.** We looked at the table picture at step 110 and at the last step of all 50 episodes, and
at frame strips of 11 of them.
- The arm moved through the whole episode in every clip we watched. It didn't freeze.
- In task 5 the hand went straight to the named bowl, the one on the ramekin, and stayed over it in all five episodes,
  at step 110 and at the end. In the episode we looked at closely (state 2) it was over the bowl by step 25 and turned
  slowly above it until the limit, and the bowl never left the ramekin. In task 4 the hand was over the cabinet, whose
  top drawer holds the bowl, at step 110 in all five.
- In about half of all 50 episodes the last frame shows the hand over or beside the plate, in the front-left corner of
  the table picture, whatever bowl the sentence named (our count by eye, 24 of 50). In task 7, whose bowl is on the
  stove on the far side of the table, the hand in state 2 went to the plate instead and stayed there.
- We never saw a bowl lifted in the frames we looked at. From the table camera we can't tell whether the fingers closed.

**With the table camera black.** We looked at the hand picture at the first and last step of all 50 episodes, and at
frame strips of 17 of them.
- In the three successes we watched whose bowl starts out of the hand picture (task 4 state 0, task 6 state 1, task 9
  state 1), the hand set off toward the named bowl before it could see it, and the bowl came into view within 10 to 20
  steps.
- In task 7 the hand reached the stove bowl by about step 30 in the three episodes we watched, as the normal run of
  state 0 does, and then stayed above it until the limit. The last frame of all five shows the bowl still on the
  stove.
- In task 8 the hand rose and tilted in all five episodes until its camera looked across the table at the back wall.
  The plate and the bowls are far off in that picture, and the hand never came down to them.
- In tasks 1, 4 and 9 the robot often got hold of the bowl and then didn't put it down on the plate. We take a bowl as
  held when it stays still in the hand picture while the table moves behind it. In task 1 state 0 the robot lifted the
  bowl and had the plate in view from about step 110 to 140, then moved away until the camera looked at the wall. In
  task 4 state 2 it lifted the bowl out of the drawer and moved it around with the camera tilted up toward the wall.
  In task 9 state 2 it lifted the cabinet bowl and ended beside the plate with the bowl still in the hand. In task 9
  state 3 the hand stayed above the bowl on the cabinet without lifting it, and in state 4 the bowl was on the table
  beside the cabinet by step 125, with the hand following it there.

## Our guesses against the results

| Guess | Where | What happened | Right? |
|---|---|---|---|
| hand camera black: 40–80% | design.md | 0 of 50 | no |
| with the hand camera black, "the misses at the grasp" | design.md | the hand got to the table and sometimes to the named bowl, and in the frames we looked at it never lifted a bowl | partly; we couldn't see whether the fingers closed |
| table camera black: 0–20% | design.md | 25 of 50 | no |
| the table picture tells the robot which task it is and where the bowl and plate are | design.md | with it black the hand still went to the bowl the sentence names, and the other bowl never reached the plate | not for which bowl; for where the plate is, maybe (below) |

Both guesses came out the other way round. design.md's table of outcomes did list a result like the table-black one.
Its line reads "table black well above 0", and its reading is "the wrist view plus remembered moves carry it, a sign
of memorised motion".

## What we read from it

These readings are ours.
- **This robot can't work with its hand camera covered.** It finished none of 50 jobs, with the table picture, the
  sentence and the scene unchanged, and the same starting scenes gave 49 of 50 with both cameras. The arm still moved,
  and in task 5 it went straight to the right bowl, so the table picture told it roughly where to go. We never saw it
  pick anything up. One reading is that the hand camera guides the last few centimetres, as design.md expected. Another
  is that a black picture, which the model never had in training, throws it off in a way that a missing camera might
  not. This run can't tell the two apart. The masked camera, one of design.md's later ideas, would. It leaves the hand
  picture out the way openpi leaves out its unused third camera.
- **Without the table camera it still finishes about half its jobs.** The sentence and the hand camera were enough to
  set off toward the right bowl. In the successes whose bowl starts out of the hand picture, the hand moved toward the
  bowl before it could see it. So that first move comes from the sentence and from what the robot learned on these
  tables, and the hand picture takes over once the bowl is in view. This is design.md's "remembered moves" line.
- **Most failures we watched came after the hand had found the bowl.** In task 7 it hovered over the right bowl, and
  in tasks 1, 4 and 9 it often lifted the bowl and then didn't set it on the plate. Task 8 is the exception, where it
  lifted its hand and looked at the wall. Our guess, which we haven't tested, is that with the table picture black
  the robot has to find the plate in the hand picture, and a bowl in the gripper covers the bottom of that picture.
- **What the hand sees at the start doesn't explain much.** Tasks whose bowl starts in the hand picture did a
  little better, 16 of 25 against 9 of 25, but task 7 failed every time with its bowl in plain view.
- **In a home.** On these tables a covered hand camera stopped the robot on every job, and a covered room camera cost
  about half of them.

## Limits

- 5 episodes per task and condition. Over a condition's 50 episodes a result of 25 gives 36.6–63.4%, and one task's 5
  episodes say little (5 of 5 gives 56.6–100%, 0 of 5 gives 0.0–43.4%).
- A black picture isn't a missing camera. The model looked at 256 picture tokens of black, where openpi would have told
  it to leave the camera out. The fairer test of a camera that the robot knows is missing hasn't been run, and nobody
  has decided to run it.
- Spatial only. On Spatial the sentence names the bowl and every table is laid out as in training, so the robot may
  need the table camera less here than elsewhere (our guess). Goal with the table camera black is another of
  design.md's later ideas, and it hasn't been run either.
- Each video shows the arm from one camera only. In table-black videos we see the hand picture and nothing else, so
  "holding the bowl" is our reading of a bowl that stays still in that picture. In hand-black videos the table camera is
  too far away to show whether the fingers closed.
- The runner checked only the named bowl and the other bowl on the plate. A bowl lifted, dropped or knocked over, or
  anything else on the plate, was not checked, and what we say about those comes from the frames we looked at.
- Two clients shared one server. The server splits a new random key off one shared key for every call, so the noise an
  episode gets depends on how the two clients' calls interleave ([repro.md](repro.md)). Both conditions ran on one
  client while the other client ran experiment 2 and then experiment 5 (`../runs/queue/events.log`).
- The hand-black condition ran on two days with three server starts. On 2026-11-26 it logged 21 episodes, and during
  the 22nd (task 1, state 2) the server failed with a CUDA error ("CUDA_ERROR_UNKNOWN") at 21:00:12. The queue
  stopped after three failed attempts to restart the server. The runner logs nothing for an episode that a server error
  cuts off, and that episode ran again from the start on 2026-12-02. At 09:47:05 that day the queue was stopped and
  restarted, a minute after its GPU safeguards in `stage1/gpu_env.sh` were changed. The stop cut off task 2 state 3,
  and that episode also ran again from the start after the relaunch at 09:48:59. A first launch on 2026-11-19 at 05:00
  logged no episode. In the end every task and state has exactly one record, none with an
  error. The 21 episodes of 2026-11-26 and the 29 of 2026-12-02 look alike: 0 successes on both days, mean model calls
  of 0.2006 s and 0.2004 s, and the same behaviour in the videos. We can't rule out that the GPU was already misbehaving
  before the error, but we saw no sign of it.
- We looked at the frames named above and nothing else. Everything else comes from the simulator's checks.

## What it cost

| Condition | Per episode, on the clock | Mean model call | Ran to the step limit | Client hours |
|---|---|---|---|---|
| spatial-wrist-black | 32.5 s | 0.2005 s | 50 of 50 | 0.45 |
| spatial-table-black | 26.1 s | 0.2067 s | 25 of 50 | 0.36 |

The client hours and the seconds per episode come from the queue's log (`../runs/queue/events.log`), and the model call
times are our averages over the records. The hand-black episodes ran in three stretches: 2026-11-26 20:48:41–21:00:12
(21 episodes), and 2026-12-02 09:40:43–09:47:05 (11) and 09:48:59–09:58:47 (18). The table-black episodes ran from
09:58:47 to 10:20:34 on 2026-12-02.

design.md planned 0.34 h for the two conditions together, counting machine hours with two clients sharing the work.
That is 0.68 client hours at our guessed success rates, and we used 0.81. The plan expected 60% of the hand-black
episodes to succeed early, and instead all 50 ran the full 220 steps. The table-black condition succeeded more often
than planned, which won some of that time back. The clock also adds time for building scenes and writing videos,
about 11–12% by design.md's estimate.

## Clips

Each video shows the table camera on the left and the hand camera on the right, turned 180° the way the model sees
them, one frame per step at 10 frames per second. One half is black, as the model got it. The files are in
`../runs/exp3/<condition>/videos/`.

| Condition | Clip | What happens |
|---|---|---|
| spatial-wrist-black | `spatial-wrist-black_t5_trial02_failure.mp4` | The task wants the bowl on the ramekin. The hand is over that bowl by step 25 and turns slowly above it until step 220, and the bowl never leaves the ramekin. |
| spatial-wrist-black | `spatial-wrist-black_t0_trial03_failure.mp4` | The hand goes to the plate corner and hovers just above the plate and the bowls from about step 60 to the limit. |
| spatial-wrist-black | `spatial-wrist-black_t7_trial02_failure.mp4` | The task wants the bowl on the stove, on the far side of the table. The hand goes to the plate instead and stays there. |
| spatial-wrist-black | `spatial-wrist-black_t4_trial01_failure.mp4` | The hand is out of the table camera's view until about step 130, then comes down over the cabinet with the open drawer and stays there. |
| spatial-table-black | `spatial-table-black_t6_trial01_success.mp4` | The bowl next to the cookie box isn't in the hand picture at the start. It comes into view by step 10, and it's on the plate at step 114. |
| spatial-table-black | `spatial-table-black_t7_trial01_failure.mp4` | The hand reaches the bowl on the stove by step 30 and stays above it until step 220. The bowl never leaves the stove. |
| spatial-table-black | `spatial-table-black_t8_trial02_failure.mp4` | The hand rises and tilts until its camera looks across the table at the back wall, and it stays like that until the limit. |
| spatial-table-black | `spatial-table-black_t4_trial02_failure.mp4` | The hand reaches the open drawer by step 30 and lifts the bowl out. Then the camera turns up toward the wall with the bowl at the bottom of the picture, and the bowl never reaches the plate. |
| spatial-table-black | `spatial-table-black_t9_trial02_failure.mp4` | Task 9 wants the cabinet bowl, and at the start the hand picture shows only the stove bowl. The hand goes to the cabinet bowl, lifts it and ends beside the plate with the bowl still held. |
