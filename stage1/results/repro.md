# Reproduction: does our setup give openpi's numbers?

Run on 2026-11-18 from 21:27 to 23:52 on our desktop GPU, with the official `pi05_libero` checkpoint, openpi's own
policy server (`scripts/serve_policy.py --env LIBERO`) and openpi's evaluation settings. Raw records are in
`../runs/repro/spatial/episodes.jsonl` and `../runs/repro/goal/episodes.jsonl`, with the logs next to them. The
videos stay on our machine.

## The question

openpi reports that `pi05_libero` succeeds in 98.8% of LIBERO-Spatial episodes and 98.0% of LIBERO-Goal episodes
(`examples/libero/README.md`, read 2026-11-14). Each of our experiments changes one thing, such as the sentence or a
camera, and compares the result with an unchanged run. If our machine, our simulator build or our runner already lose
points on the unchanged run, a later drop could come from the setup and not from the change. So before anything else
we ran both suites the way openpi does and checked whether we get its numbers.

## What we ran

| | LIBERO-Spatial | LIBERO-Goal |
|---|---|---|
| Tasks | 10 | 10 |
| Episodes per task | 50 (starting states 0–49) | 50 (starting states 0–49) |
| Step limit | 220 | 300 |
| Instruction | each task's own sentence | each task's own sentence |

Everything else follows openpi's `examples/libero/main.py`. The seed is 7, the robot waits 10 steps at the start while
the objects settle, and it runs 5 of the 10 actions it gets back from each model call. Both camera images are turned
180° and resized to 224 px with padding. We also kept openpi's order, which runs all 50 episodes of task 0, then all
of task 1, and so on. The runner was experiment 1's `stage1/run_libero.py` as committed on 2026-11-12, and a copy is in
`../runs/repro/run_libero_7db4e1a.py`.

Afterwards we checked all 1,000 records. Every one sent its task's own sentence with seed 7 and 5 actions per call,
and no episode ended in an error. Our simulator packages match openpi's pins (mujoco 3.2.3, robosuite 1.4.1,
numpy 1.22.4).

The two suites ran at the same time, as two LIBERO clients sharing one policy server. Two things differ from
openpi's own setup, the renderer and a cap on the server's GPU memory, and both are under Limits.

## Results

| Suite | Our success | 95% interval | openpi's number |
|---|---|---|---|
| LIBERO-Spatial | 493 of 500 (98.6%) | 97.1–99.3% | 98.8 |
| LIBERO-Goal | 484 of 500 (96.8%) | 94.9–98.0% | 98.0 |

The intervals are Wilson 95% intervals from `stage1/summarise.py`. openpi gives no episode count, seed or interval
for its numbers.

Other people have run π0.5 on the original sentences, most of them with openpi's checkpoint. We read these on
2026-11-18, and they are recorded in `library/papers.yaml`.

| Who | Spatial | Goal | Episodes | Note |
|---|---|---|---|---|
| Bifrost blog (2026-10-06) | 96.6 (483/500) | 97.6 (487/499) | 50 per task | |
| kiwi142857, LIBERO-PRO issue #27 (2026-08-12) | 96.9 | 98.5 | 100 per task | seed 7; posted in an issue, not reviewed |
| LIBERO-Para (arXiv 2603.28301), Table 2 | | 97.6 | | |
| LIBERO-PRO README | 0.96 | 0.97 | 50 per task in the paper | |
| Dong et al. (ACL 2026), Table 1(b) | 97.8 | 97.6 | | checkpoint not stated |
| Jang et al. (arXiv 2610.41609), Table II | | 96.0 | 200 | LeRobot's checkpoint, not openpi's |

LIBERO-CF's Table I gives the same 98.8 and 98.0 as openpi's README, so we don't count it as a separate run.

### Task by task

Every Spatial sentence reads "pick up the black bowl … and place it on the plate", so the table gives only the part
that changes.

| Spatial task | Which bowl | Success |
|---|---|---|
| 0 | between the plate and the ramekin | 49/50 |
| 1 | next to the ramekin | 50/50 |
| 2 | from table center | 50/50 |
| 3 | on the cookie box | 50/50 |
| 4 | in the top drawer of the wooden cabinet | 47/50 |
| 5 | on the ramekin | 49/50 |
| 6 | next to the cookie box | 50/50 |
| 7 | on the stove | 50/50 |
| 8 | next to the plate | 50/50 |
| 9 | on the wooden cabinet | 48/50 |

openpi publishes no per-task numbers. For LIBERO-Goal the only per-task table for π0.5 we found is Zhou et al.'s
(arXiv 2610.12231, Table 21). It comes from their own π0.5 fine-tune with LeRobot's recipe, run with 10 actions per
call and 1,000 episodes per task, so it is a different model from ours. We show it because it says which tasks are
hard for π0.5 in general.

| Goal task | Sentence | Our success | Zhou et al., their own fine-tune (%) |
|---|---|---|---|
| 0 | open the middle drawer of the cabinet | 48/50 | 96.10 |
| 1 | put the bowl on the stove | 50/50 | 98.20 |
| 2 | put the wine bottle on top of the cabinet | 48/50 | 89.90 |
| 3 | open the top drawer and put the bowl inside | 44/50 | 92.50 |
| 4 | put the bowl on top of the cabinet | 49/50 | 99.40 |
| 5 | push the plate to the front of the stove | 49/50 | 98.80 |
| 6 | put the cream cheese in the bowl | 49/50 | 97.70 |
| 7 | turn on the stove | 50/50 | 100.00 |
| 8 | put the bowl on the plate | 50/50 | 98.90 |
| 9 | put the wine bottle on the rack | 47/50 | 94.00 |

Goal task 3 holds 6 of the 16 Goal failures, and its interval runs from 76.2% to 94.4%. Task 9 has 3 failures and
tasks 0 and 2 have 2 each.

### How the failures look

All 23 failures ran to the step limit. We looked at every failure's video, mostly as frames 25 steps apart, so the
step numbers below are rough.

In LIBERO-Goal:
- **Task 3, "open the top drawer and put the bowl inside"** (starting states 5, 17, 20, 32, 37 and 42). It got stuck
  on one of the two steps. In state 20 the hand reached the closed top drawer's handle by about step 25 and stayed
  there until step 300. In state 37 the drawer never opened and the arm went for the bowl. In states 5, 17 and 32 the
  drawer was open by step 60–150, and then the hand reached for the bowl again and again without carrying it. In 17
  the bowl tipped at about step 210 and fell. In state 42 the hand finally held the bowl at about step 280, with the
  arm twisted, and time ran out while it was carrying it. The successful episodes of this task took 169–278 steps
  (median 189.5), the slowest of any Goal task. Still, the videos show these failures stuck, not on their way to a
  late success; only state 42 came close.
- **Task 9, "put the wine bottle on the rack"** (states 21, 30 and 47). The robot picked up the bottle and carried it
  to the rack each time. In 21 and 47 it let go while the bottle lay crooked on top of the rack, not settled into it
  the way it is in the successful episodes, and LIBERO's success check for this task never came true. In 30 the bottle
  slipped in the hand at about step 130 and fell between the rack and the cabinet.
- **Task 0, "open the middle drawer of the cabinet"** (states 1 and 31). The hand went toward the cabinet, didn't get
  the middle drawer open, and spent the rest of the episode wandering over the plate and the table.
- **Task 2, "put the wine bottle on top of the cabinet"** (states 7 and 17). The hand came down over the standing
  bottle by about step 75 and hovered there to the end without lifting it.
- **Task 4, "put the bowl on top of the cabinet"** (state 2). The robot carried the bowl toward the cabinet, dropped it
  beside the cabinet at about step 100, and then hovered over the cabinet with nothing in hand.
- **Task 5, "push the plate to the front of the stove"** (state 44). The hand went to the plate, then spent most of
  the episode over the empty table to the left of it. The plate stayed about where it started.
- **Task 6, "put the cream cheese in the bowl"** (state 17). The robot brought the cream cheese to the bowl by about
  step 100 and held it upright over the bowl until the limit without letting go.

In LIBERO-Spatial, three of the seven failures are task 4, the bowl in the open top drawer (states 23, 34 and 46).
There the hand kept reaching into the drawer at the bowl and never lifted it out. In the other four (task 0 state 7,
task 5 state 20, task 9 states 4 and 42) the robot had a bowl in its hand and was at the plate or next to it when time
ran out. In task 0 state 7, for example, it was still holding the bowl tipped on the plate's rim at step 219.

## What we read from it

These readings are ours.
- **Spatial matches openpi.** We got 98.6% against openpi's 98.8%. openpi's script runs 50 episodes per task by
  default, so if its number also came from 500 episodes, that is 493 successes against 494.
- **Goal is 1.2 points below openpi's 98.0%, and chance alone can explain that.** openpi's number sits on the top edge
  of our interval. If it came from 500 episodes, it means 490 successes against our 484, and two runs of 500 often
  land that far apart (Fisher's exact test, p = 0.32). Three of the four other runs of openpi's checkpoint got
  97–97.6% on Goal, and Bifrost's 487 of 499 is close to ours. Only kiwi142857's 98.5% over 1,000 episodes is far
  enough above ours that chance alone is unlikely (p = 0.034).
- **On Spatial we are higher than everyone except openpi.** The other runs got 96–97.8%. Chance could still explain
  our gap to Bifrost's 483 of 500 (p = 0.061) or to kiwi142857's 96.9% (p = 0.055). Bifrost's Spatial score was 2.2
  points below openpi's, and they wrote that this was "probably real setup differences rather than chance". So this
  checkpoint's score seems to move by a point or two from one setup to another, and on Spatial ours lands with
  openpi's.
- **The Goal failures sit in the tasks that are hard for π0.5 anyway.** In Zhou et al.'s table the four weakest Goal
  tasks are 2 (89.90), 3 (92.50), 9 (94.00) and 0 (96.10). Ours are the same four: 3 (44/50), 9 (47/50), 0 and 2
  (48/50 each). A fault in our setup, such as an image turned the wrong way, would more likely hurt every task.
- **We found no fault in the setup**, so we use these two runs as the baseline for the later experiments. That's a
  choice we made on the night of the run, and the team can revisit it.
- **One episode is one draw.** The same starting state doesn't give the same episode twice. On the 27 starting states
  that both of our attempts ran cleanly (see below), only 4 episodes ended at the same step, and Spatial task 0's
  state 7 succeeded in 78 steps the first time and timed out the second. One reason, from our reading of openpi's code
  (`src/openpi/policies/policy.py`, lines 65 and 75, commit 215abfb), is that the server keeps one random key and
  splits a new one off it for every call. With two clients, the noise an episode gets depends on how the two clients'
  calls interleave. We haven't tested this. So only counts over many episodes mean something, never a single episode.

## What went wrong first

Our first attempt started at 20:31 and was stopped after about 20 minutes. Its records are in
`../runs/repro-attempt1/` and aren't counted above.

**What we saw.** For the first few minutes a model call took 0.19–0.22 s, as planned. At about 20:35 both clients
slowed down at once. Calls went to 1.9 s and then 7.0 s, and an episode took 94–259 s. At 20:43:54 the server closed
the Spatial client's connection with "keepalive ping timeout" (openpi issue #1011 describes the same drop). The runner
of that time then logged every later Spatial episode as a failure with 0 steps and an error, 18 of them before we
stopped it. The 27 episodes that finished without an error are valid. Spatial task 0 went 16 of 16 and Goal task 0
went 10 of 11.

**The cause** was GPU memory. The card has 12,282 MiB, and Windows shares it with WSL. When the server starts, JAX
reserves 75% of the card for itself, so our server held 9,428 MiB. Each LIBERO client takes another 410–490 MiB,
because glx renders on the GPU through WSLg, and Windows itself was using 4,362 MiB when the run started. That put the
card at its ceiling. When something else asked for GPU memory, Windows moved part of our model out to shared system
memory without any error, and from then on every call waited on copies. Windows' own counters showed 5.6 GB of GPU
memory sitting in shared system memory, the GPU 100% busy at about 59 W with no load on its memory controller, and the
copy engine at 17.5%. We made it happen again on purpose at 21:24:49. Chrome on Windows grew by about 150–210 MB, the
card went to 11,313–11,370 MiB, and calls averaged 1.036 s. We still don't know what set it off at 20:35.

**The fix** has three parts.
- `stage1/gpu_env.sh` sets `XLA_PYTHON_CLIENT_MEM_FRACTION=0.6`, a fixed 7.4 GB pool for JAX (the weights are
  6.2 GiB in bfloat16). The server then holds 7,586 MiB, the card sits at 9,559–10,050 MiB with two clients, and a
  call takes 0.150 s. If a later server needs more memory, JAX fails with an error instead of spilling without one.
- `stage1/start_server.sh` won't load the model while the card already uses more than 2,400 MiB. It waits up to 10
  minutes for the card to free up and then gives up. After a warm-up call it times 10 calls and fails if their mean is
  above 1 s.
- `stage1/gpu_guard.py` watches the episodes as they're logged and stops the clients when the mean call goes above
  1.0 s over 20 calls, when no episode finishes for 300 s, or when an episode logs an error.

The cap doesn't make us safe from everything. When another process held 3,267–3,395 MiB of the card, one call still
took 188.4 s, which is why the guard exists. During the second attempt the guard never had to act. The measurements
are in `library/environments.yaml` and in the headers of the three scripts.

## Limits

- With 50 episodes per task, a task that went 50 of 50 still has an interval of 92.9–100%.
- We ran each suite once. openpi doesn't say how many episodes, runs or seeds its numbers come from, and it gives no
  per-task numbers, so we can't compare with it task by task.
- We render with glx through WSLg, while openpi's Docker setup uses egl. We haven't compared the pixels the two give.
- The server ran with JAX's memory capped at 60% of the card. That changes how much memory JAX reserves, not the
  model, but we haven't compared outputs with and without the cap.
- Two clients shared one server, so the noise each episode got differs from a one-client run (see above).
- The failure descriptions come from frames 25 steps apart, plus single frames where that wasn't clear.
- This run used experiment 1's runner. The experiment queue uses the newer `run_libero.py`, which is meant to behave
  the same when its new options are left off. The queue's first block, one Spatial episode per task through the new
  runner and our own server, is there to check that.

## What it cost

Both clients started at 21:27:38. Spatial finished at 23:49:26 and Goal at 23:52:30, so the 1,000 episodes took
2 h 25 min, the 2.4 h we had planned. Before that, the server took 51 s to get ready, including a first call of
16.86 s while JAX compiled.

Each client averaged 17.0 s per Spatial episode and 17.4 s per Goal episode on the wall clock. That includes building
the scene (1.4 s and 1.22 s on average) and writing the video. Inside the episode a success took 14.96 s (Spatial) and
14.95 s (Goal), a 220-step Spatial timeout 30.67 s and a 300-step Goal timeout 39.00 s. Together the two clients
finished an episode every 8.7 s.

With two clients sharing the server, a model call averaged 0.202 s in Spatial and 0.211 s in Goal, over 22,486 calls.
After Spatial finished, Goal's last episodes ran alone at 0.149–0.156 s per call. A success here took 3.3 s longer than
in experiment 1 (11.7 s with one client), and we haven't measured why.
