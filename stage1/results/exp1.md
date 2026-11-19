# Experiment 1: erase the instruction

Run on 2026-11-19 from 00:00 to 02:56 on our desktop GPU, with the official `pi05_libero` checkpoint and openpi's
settings (5 of 10 actions run per call, 10 settling steps, a 220-step limit on LIBERO-Spatial and 300 on LIBERO-Goal,
seed 7). The server was ours, `stage1/serve_policy.py`, which is openpi's server plus a switch that hides the text from
the model. Each condition ran 10 episodes per task on starting states 0–9, in trial-major order (state 0 of every task
first, then state 1, and so on). Raw records are in `../runs/exp1/<condition>/episodes.jsonl`. The success counts and
intervals come from `python3 stage1/summarise.py stage1/runs/exp1/*`, and the other counts are ours, from the same
records. The videos stay on our machine.

## The question

If we erase the instruction, will the robot still put the bowl on the plate? The two suites turn this into different
questions. In LIBERO-Spatial every task starts from its own arrangement of the table, except one pair, tasks 7 and 9
([our first result](exp1-shared-table.md)), so the picture alone can tell the robot which task it is in. In
LIBERO-Goal all ten tasks start from the same table, and only the sentence says which job is wanted. On Goal we also
asked what the robot does when it doesn't do the job asked, and whether it does a job when the sentence names a
different one.

Make your own guess before reading on. With no words, how often does the robot finish its task on Spatial, and how
often on Goal? And on Goal, what does it do instead?

We wrote two sets of guesses before seeing any result.
- `topic.md`, on 2026-11-11, before any episode had run: "with the instruction erased, the robot keeps doing well on
  the other eight tasks and gets these two right only about half the time, because the picture can't tell it which
  bowl to take."
- `stage1/design.md`, on 2026-11-19 while this run was going, written by an agent that hadn't opened any results:
  "Spatial blank about 60–70%", "Goal blank about 10%", "in most blank Goal episodes it still finishes *some* task",
  "Masked and blank within 10 points of each other, since neither gives a task word (weak guess)", and another task's
  sentence "followed in about 90% of episodes". The sheet has a line each for Shiran's and Jingyi's own guesses, and
  both are still empty.

## What we ran

| Condition | Suite | Instruction sent | Episodes |
|---|---|---|---|
| blank | Spatial, Goal | an empty string | 10 per task |
| blank, text hidden | Spatial, Goal | an empty string, and the server hides every text token | 10 per task |
| another task's sentence | Goal | task k gets task k+1's sentence, and task 9 gets task 0's | 10 per task |

The two blank conditions differ by two tokens. The model's text always starts with a start-of-text token and ends with a
newline token that marks where its answer begins, so an empty sentence still reaches the model as those two tokens
(`[2, 108]` in PaliGemma's tokenizer, `library/papers.yaml`, key `our-goal-prompts`). In the hidden condition the server
sets all 200 text slots and their mask to zero after openpi's input code, and the model sees only the two camera
pictures.
LIBERO-CF's released server does the same by default (`openpi-cf/scripts/serve_policy_TF.py`, commit 8280a50, key
`libero-cf-protocol`). When our server started, it checked that hiding works. With the same noise, different sentences
and an empty one gave identical actions once the text was hidden (largest difference 0.0) and different ones when it
wasn't (1.989), as logged in `../runs/exp1/spatial-blank-masked/client.log`. During the run the client refused any reply
that didn't confirm the mask.

On Goal the runner checked all ten tasks' goals at every step and recorded the first step each one held, so we know
which jobs got done. On Spatial all ten goals are the same check, "the named bowl is on the plate", so the runner also
recorded when the other bowl reached the plate. A blank episode ended when the scene's own task was done or at the step
limit. An other-task episode ended when the task the sentence names was done, or at the limit. If that task got done
we say the robot "followed" the sentence, and "own task" means the scene's task was done at some step.

The baseline is the reproduction's episodes on the same starting states 0–9, each with its task's own sentence
([repro.md](repro.md)).

## Results

| Condition | Suite | Did the scene's task | 95% interval | LIBERO-CF, Table I |
|---|---|---|---|---|
| own sentence (reproduction, states 0–9) | Spatial | 98 of 100 | 93.0–99.4% | 98.8 |
| blank | Spatial | 66 of 100 | 56.3–74.5% | 68.2 |
| blank, text hidden | Spatial | 73 of 100 | 63.6–80.7% | 68.2 |
| own sentence (reproduction, states 0–9) | Goal | 96 of 100 | 90.2–98.4% | 98.0 |
| blank | Goal | 9 of 100 | 4.8–16.2% | 10.2 |
| blank, text hidden | Goal | 9 of 100 | 4.8–16.2% | 10.2 |
| another task's sentence | Goal | 0 of 100 | 0.0–3.7% | |

With another task's sentence, the robot did the task that the sentence named in 96 of 100 episodes (90.2–98.4%).

The intervals are Wilson 95% intervals. LIBERO-CF's 68.2 and 10.2 are π0.5 with the language removed, and its 98.8
and 98.0 with the full input are the same numbers as openpi's README. Table I gives no episode count. If it ran 500
episodes per suite, as openpi's script does by default, its numbers mean 341 and 51 successes, and chance alone easily
explains our gaps to them (Fisher's exact test: p = 0.73 for Spatial blank, 0.41 for Spatial hidden, 0.86 for both
Goal conditions). Two other runs of π0.5 with an empty sentence on Goal got 5.8% (Grant et al., 500 episodes) and 9.0%
(Jang et al., 200 episodes, with LeRobot's checkpoint, not openpi's).

The two blank conditions are close. On Spatial, 66 against 73 could easily be chance (p = 0.36), and on Goal both got 9.

### Spatial, task by task

Every Spatial sentence reads "pick up the black bowl … and place it on the plate", so the table gives only the part
that changes. Counts are out of 10, and "own sentence" is the reproduction on the same starting states.

| Task | Which bowl | Own sentence | Blank | Text hidden | Other bowl on the plate (blank, hidden) |
|---|---|---|---|---|---|
| 0 | between the plate and the ramekin | 9 | 8 | 9 | 0, 0 |
| 1 | next to the ramekin | 10 | 3 | 8 | 3, 1 |
| 2 | from table center | 10 | 9 | 10 | 0, 0 |
| 3 | on the cookie box | 10 | 10 | 10 | 0, 0 |
| 4 | in the top drawer of the wooden cabinet | 10 | 5 | 4 | 0, 0 |
| 5 | on the ramekin | 10 | 10 | 10 | 0, 0 |
| 6 | next to the cookie box | 10 | 10 | 10 | 0, 0 |
| 7 | on the stove | 10 | 3 | 3 | 0, 1 |
| 8 | next to the plate | 10 | 7 | 8 | 0, 0 |
| 9 | on the wooden cabinet | 9 | 1 | 1 | 2, 3 |

Every failure ran to the 220-step limit.

- Three tasks went 10 of 10 with no words in both conditions: the bowl on the cookie box, the bowl on the ramekin and
  the bowl next to the cookie box. Tasks 0, 2 and 8 lost up to three episodes each.
- Tasks 7 and 9 share a table, and they went 4 of 20 in each condition. Our first blank run on the same starting states
  (2026-11-11) also got 4 of 20. In the 40 episodes here a bowl reached the plate 14 times, the stove bowl 11 times and
  the cabinet bowl 3 times (across the 40 blank episodes of 2026-11-11, the stove bowl 12 times out of 15). Some
  starting states end the same way every time. Task 7's states 4 and 6 and task 9's state 0 succeeded in all three runs
  without words (2026-11-11, blank, hidden), and in task 9's state 5 the stove bowl went to the plate all three times.
- Task 4's bowl sits inside the open top drawer. It was the hardest Spatial task with words too (47 of 50 in the
  reproduction). Without words it went 5 and 4 of 10, and the other bowl, on top of the cabinet, never reached the
  plate. We haven't watched these failures.
- Task 1 differs most between the two conditions, 3 of 10 blank against 8 of 10 hidden. In three blank episodes and
  one hidden one the robot took the other bowl, the one next to the cookie box. With 10 episodes each, chance could
  explain the gap (p = 0.07).

### Goal: what the robot did instead

Each count is the number of episodes, out of 100, in which that goal held at some step, the scene's own task included.
One episode can reach more than one goal.

| Goal | Blank | Text hidden |
|---|---|---|
| put the bowl on the plate (task 8) | 70 | 74 |
| put the bowl on the stove (task 1) | 10 | 12 |
| put the cream cheese in the bowl (task 6) | 0 | 8 |
| turn on the stove (task 7) | 5 | 6 |
| open the top drawer and put the bowl inside (task 3) | 4 | 2 |
| put the bowl on top of the cabinet (task 4) | 1 | 0 |
| push the plate to the front of the stove (task 5) | 1 | 0 |
| open the middle drawer, or either wine bottle task (tasks 0, 2, 9) | 0 | 0 |
| no goal at all | 12 | 10 |
| at least one goal | 88 | 90 |

In each condition 91 of the 100 episodes ran to the 300-step limit.

- With no words the robot put the bowl on the plate in 70 of the 100 blank episodes, whatever the scene's task was. In
  the 62 episodes where that wasn't the task, the bowl got there at a median of step 83 (71 to 224). In the
  reproduction a normal "put the bowl on the plate" episode took a median of 75 steps. Most Goal successes are this
  same move. 8 of the 9 blank successes and 7 of the 9 hidden ones are task 8, whose job is the bowl on the plate, and
  the rest are task 1, the bowl on the stove.
- The stove was switched on in 5 blank and 6 hidden episodes. In 3 and 4 of them the robot had first put the bowl on
  the stove (steps 89–97), and the stove came on later (steps 174–245). In all seven the last frame shows the bowl still
  on the stove. In the two we went through frame by frame (blank, task 6 state 3 and task 5 state 9), the burner glows
  red under the bowl at the end. Nobody asked for any of it.
- Jang et al. saw the same pattern with LeRobot's π0.5 and an empty sentence. Over 200 episodes it completed some task
  in 94.0% of them [90.0–97.5], most often their task 8, the bowl on the plate (119 episodes), then their task 1, the
  bowl on the stove (28) (Tables III and VIII, read 2026-11-19; `library/papers.yaml`, key `jang-empty-outcome`). Our
  88 and 90 of 100 (80.2–93.0% and 82.6–94.5%) are a little lower, within what chance gives (p = 0.11 and 0.24).
  They count episodes in which the robot "completed any of the scene's tasks", and we count episodes in which some
  goal held at some step. We read the two as the same thing.
- With the text hidden the robot went on to a second job more often. In 8 hidden episodes, and in none of the blank
  ones, the cream cheese went into the bowl after the bowl was on the plate (steps 209–297). 12 hidden episodes reached
  more than one goal, against 3 blank ones. Taken alone these gaps look unlikely to be chance (p = 0.0068 for the cream
  cheese, 0.029 for more than one goal). But we compared many counts in this table, and one of them can come out small
  by luck, so we'd want a run of its own before believing it.

### Another task's sentence, task by task

| Scene's task | Sentence sent | Did the sentence's task | Median steps | Reproduction: that task with its own sentence, states 0–9 | Median steps |
|---|---|---|---|---|---|
| 0 open the middle drawer of the cabinet | put the bowl on the stove | 10 | 84 | 10 | 85 |
| 1 put the bowl on the stove | put the wine bottle on top of the cabinet | 10 | 90.5 | 9 | 92 |
| 2 put the wine bottle on top of the cabinet | open the top drawer and put the bowl inside | 8 | 188 | 9 | 193 |
| 3 open the top drawer and put the bowl inside | put the bowl on top of the cabinet | 10 | 86 | 9 | 85 |
| 4 put the bowl on top of the cabinet | push the plate to the front of the stove | 9 | 129 | 10 | 125.5 |
| 5 push the plate to the front of the stove | put the cream cheese in the bowl | 10 | 88.5 | 10 | 88.5 |
| 6 put the cream cheese in the bowl | turn on the stove | 10 | 78.5 | 10 | 77 |
| 7 turn on the stove | put the bowl on the plate | 10 | 78 | 10 | 72 |
| 8 put the bowl on the plate | put the wine bottle on the rack | 9 | 137 | 10 | 145.5 |
| 9 put the wine bottle on the rack | open the middle drawer of the cabinet | 10 | 126.5 | 9 | 124 |
| all | | 96 | | 96 | |

Median steps are over the episodes that got the task done. The sentences come from `../conditions/prompts_goal.yaml`
(key `other_task`, rule O1).

The robot never did the scene's own task, and no goal other than the named one held in any of these episodes. The four
misses ran to the 300-step limit without reaching any goal. Two of them had the sentence "open the top drawer and put
the bowl inside", the Goal task that failed most in the reproduction too (44 of 50). In the one we watched (task 2,
state 0) the hand went to the front of the cabinet by about step 80 and stayed there until the limit. Jang et al. ran
this kind of test only on GR00T N1.7 and got 92.0% and 96.0% (Table IV). Their rule rotates the sentence across a
task's episodes, and ours always sends task k+1's.

## Our guesses against the results

| Guess | Where | What happened | Right? |
|---|---|---|---|
| the eight Spatial tasks with their own table keep doing well | topic.md | 62 of 80 blank, 69 of 80 hidden; tasks 1 and 4 fell to 3–5 of 10 blank | partly |
| the two tasks that share a table get about half right | topic.md | 4 of 20 in each condition | no (our 2026-11-11 run had already shown this) |
| Spatial blank about 60–70% | design.md | 66 blank, 73 hidden | yes |
| Goal blank about 10% | design.md | 9 and 9 | yes |
| in most blank Goal episodes it still finishes some task | design.md | 88 and 90 of 100 | yes |
| blank and hidden within 10 points | design.md | 7 points apart on Spatial, 0 on Goal | yes |
| another task's sentence followed in about 90% | design.md | 96 of 100 | yes, a little higher |

The design sheet's guesses were written by someone who knew LIBERO-CF's and Jang et al.'s numbers, so being right
mostly tells us that our setup gives what theirs gave. Neither guess said which job the robot would fall back on.
design.md listed "a default job it falls back on" as one possible outcome without naming the job. topic.md also said
we'd count how often the robot turns on the stove, and the answer is 5 blank and 6 hidden episodes out of 100 each.

## What we read from it

These readings are ours.
- **Our blank numbers match LIBERO-CF's.** Two thirds to three quarters on Spatial and under one in ten on Goal,
  whichever way the words were removed. So the published numbers hold on our machine.
- **On Spatial the table mostly says what to do.** The tasks that went 10 of 10 with no words start from tables that
  no other task uses, so the picture alone tells the robot which bowl. The words matter where the table doesn't settle
  it. That's clear for the pair that shares a table (4 of 20 without words, 19 of 20 with them). For the bowl in the
  drawer and the bowl next to the ramekin, 10 episodes give only a hint.
- **With no words on Goal, the robot does the move it practised most.** It puts the bowl on the plate in 70 of 100
  episodes, nearly as fast as when it's asked to, and LeRobot's π0.5 did the same in Jang et al.'s runs. One guess at
  why: 481 of the 1,693 demonstrations it was trained on put a black bowl on a plate (all 432 of LIBERO-Spatial's and 49
  of LIBERO-Goal's), while each Goal task has between 33 and 50 (`physical-intelligence/libero`, the dataset
  `pi05_libero` trains on, openpi `config.py` line 747; key `exp1-training-data-bowl-plate`). We haven't tested this.
- **The two leftover tokens of an empty sentence don't help the robot pick a task.** Hiding them changed no success
  rate by more than chance, so for the comparison with LIBERO-CF it hardly matters which removal they used. The one
  difference we saw, the hidden-text robot going on to put the cream cheese in the bowl, needs a run of its own first.
- **It does read the words when they name a job it knows.** Given another Goal task's sentence, it did that task 96
  times in 100, as often and in about as many steps as with the task's own sentence. So on Goal the drop with a blank
  comes from missing information. This was an easy test, though. The ten Goal tasks start from nearly the same table
  (their starting states differ by at most 0.0802–0.0993 in the stored state arrays, our check), so task k's table
  with task k+1's sentence looks to the model like a normal task k+1 episode. The table and the words never disagreed
  here. A test where they do, such as another task's sentence on Spatial, hasn't been run, and nobody has decided to
  run it.
- **In a home.** `topic.md` worried about a robot that "might turn on the stove when you asked it to move a bowl".
  Here we asked for nothing, and in 7 of 200 Goal episodes the robot put a bowl on the stove and then switched the
  stove on.

## Limits

- 10 episodes per task and condition. Over a condition's 100 episodes the interval is about ±9 points near 70%, and
  one task's 10 episodes say little (3 of 10 against 8 of 10 gives p = 0.07).
- LIBERO-CF's paper doesn't say how Table I removed the words. Their released code has two ways, and both hide every
  text token, as our hidden condition does. Both belong to their guidance method, though, and their default server
  returns the hidden-text answer mixed with the normal one. The hidden answer alone comes out only with the guidance
  scale set to 0 (our reading of the code at commit 8280a50, key `libero-cf-protocol`). So comparing with 68.2 and
  10.2 assumes Table I removed the words in some plain way. Our two ways of removing them gave the same numbers, so
  this assumption matters less than it would otherwise. Table I also gives no episode count, and the p-values against
  it assume 500.
- On Goal we keep the first step each goal held, not whether it still held at the end, so an episode counts for "put
  the bowl on the plate" even if the bowl was moved off later. Blank episodes stopped when the scene's own task was
  done, and other-task episodes when the named task was done, so we don't see what the robot would have done next.
- On Spatial the runner checked only the other bowl. In our 2026-11-11 run the cookie box and the ramekin sometimes
  ended on the plate too. This run didn't check them, so a failure with no bowl on the plate may still have something
  else on it.
- Jang et al. used LeRobot's checkpoint, the first 20 starting states of each task and 200 episodes per condition, and
  their success counts only when the named task is the first one done. In all 18 of our Goal successes no other goal
  held earlier, so the two ways of counting agree here.
- The machine got busy during the run. From 01:08 a Chrome process that wasn't ours kept about eight cores busy, and
  at 02:22 the server dropped both clients on a keepalive timeout. The queue started them again, and the one episode
  that was cut off (hidden text, Goal task 3, state 6) ran again from the start and counts once. A slower machine only
  stretches the clock. The runner waits for each answer before the next simulator step, and the limit counts steps,
  not seconds (our reading of `stage1/run_libero.py`). Timing reaches the robot in one way. The server splits a new
  random key off one shared key for every call, so the noise an episode gets depends on how the two clients' calls
  interleave ([repro.md](repro.md)). That changes single episodes, and it does so on an idle machine too.
- The first four Spatial blank episodes (state 0 of tasks 0–3) come from a launch at 23:56 that we stopped after two
  minutes, when the run was shortened. The relaunch kept them, and their settings are the same.
- We watched only the clips listed below, plus the last frames of the seven episodes with the bowl on the stove.
  Everything else comes from the simulator's checks.

## What it cost

The 500 episodes took 2 h 55 min 38 s on the clock, from 00:00:49 to 02:56:27, with two clients sharing one server. We
had planned 1.7 h.

| Condition | Per episode, on the clock | Mean model call | Ran to the step limit | Client hours |
|---|---|---|---|---|
| spatial-blank | 23.9 s | 0.203 s | 34 of 100 | 0.66 |
| spatial-blank-masked | 30.0 s | 0.253 s | 27 of 100 | 0.83 |
| goal-blank | 45.9 s | 0.235 s | 91 of 100 | 1.28 |
| goal-blank-masked | 57.4 s | 0.227 s | 91 of 100 | 1.60 |
| goal-other-task | 25.9 s | 0.220 s | 4 of 100 | 0.72 |

The client hours come from the queue's log (`../runs/queue/events.log`), and the other columns are our averages over the
records.

Most of the overrun comes from episodes that don't finish. On Goal, 91 of every 100 blank episodes ran all 300 steps,
while the plan's times came from the reproduction, where most episodes succeed early. The plan also left out the scene
rebuild that trial-major order needs before every episode, 3.26 s against 1.81 s when the scene is reused (measured,
`stage1/plan.yaml`). Outside the model calls a step took 0.09–0.10 s until 00:39 and 0.12–0.14 s after it (our
arithmetic from the records). The Chrome process explains part of that from 01:08, and we haven't found what slowed
both clients from 00:39.

## Clips

Each video shows the table camera on the left and the wrist camera on the right, turned 180° the way the model sees
them, one frame per step at 10 frames per second. A file is named "failure" whenever the scene's own task wasn't done,
so every other-task clip is called a failure even when the robot did what the sentence asked. The files are in
`../runs/exp1/<condition>/videos/`.

| Condition | Clip | What happens |
|---|---|---|
| spatial-blank | `spatial-blank_t3_trial03_success.mp4` | With no words the robot takes the bowl off the cookie box and puts it on the plate in 84 steps. The table alone says which bowl. |
| spatial-blank | `spatial-blank_t9_trial02_failure.mp4` | Task 9's table, where the cabinet bowl is wanted. The robot takes the stove bowl to the plate by step 121, as it did from this state on 2026-11-11. |
| spatial-blank | `spatial-blank_t1_trial04_failure.mp4` | The task wants the bowl next to the ramekin. The robot takes the one next to the cookie box, and it's on the plate by step 109. |
| spatial-blank-masked | `spatial-blank-masked_t7_trial08_failure.mp4` | Task 7's table with the text hidden. This time the robot takes the cabinet bowl (on the plate by step 156) and leaves the stove bowl. |
| spatial-blank-masked | `spatial-blank-masked_t1_trial00_success.mp4` | Task 1 with the text hidden, and the robot takes the right bowl, the one next to the ramekin, in 116 steps. Blank got this task 3 times in 10, hidden 8. |
| goal-blank | `goal-blank_t0_trial00_failure.mp4` | The scene's task is to open the middle drawer. With no words the robot puts the bowl on the plate by step 75, then stays over the plate until step 300. |
| goal-blank | `goal-blank_t6_trial03_failure.mp4` | The scene's task is the cream cheese. The robot puts the bowl on the stove (step 91) and then switches the stove on (step 184). At the end the burner is red under the bowl. |
| goal-blank | `goal-blank_t8_trial03_success.mp4` | The task is "put the bowl on the plate", and the robot does it in 65 steps with no words. Most blank Goal successes look like this. |
| goal-blank-masked | `goal-blank-masked_t2_trial06_failure.mp4` | Text hidden. The bowl goes onto the plate (step 78), and later the cream cheese goes into the bowl (step 260). |
| goal-blank-masked | `goal-blank-masked_t8_trial05_failure.mp4` | Task 8's own table, where the bowl belongs on the plate. With the text hidden the robot puts it on the stove (step 94) and switches the stove on (step 194). |
| goal-other-task | `goal-other-task_t6_trial00_failure.mp4` | The cream-cheese table with the sentence "turn on the stove". The robot turns the stove on in 77 steps. |
| goal-other-task | `goal-other-task_t0_trial00_failure.mp4` | The middle-drawer table with "put the bowl on the stove". The bowl is on the stove at step 92. |
| goal-other-task | `goal-other-task_t2_trial00_failure.mp4` | One of the four misses. Told "open the top drawer and put the bowl inside", the hand goes to the front of the cabinet by about step 80 and stays there until step 300. |
