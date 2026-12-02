# Experiment 5: move the plate

Run on 2026-12-02 from 10:11 to 10:47 on our desktop GPU, with the official `pi05_libero` checkpoint and openpi's
settings (5 of 10 actions run per call, 10 settling steps, a 220-step limit on LIBERO-Spatial, seed 7). The server was
ours, `stage1/serve_policy.py`, which is openpi's server plus two switches that this experiment leaves off. Each
distance ran 5 episodes per task on tasks 1–9 and starting states 0–4, in trial-major order (state 0 of every task
first, then state 1, and so on). Raw records are in `../runs/exp5/<condition>/episodes.jsonl`. The success counts and
intervals come from `python3 stage1/summarise.py stage1/runs/exp5`, and the other counts are ours, from the same
records and the videos. The checks we made on 2026-12-02 are recorded in `library/papers.yaml` (section
`exp5_2026_12_02`). The videos stay on our machine.

## The question

If someone moves the plate before the robot starts, does the robot put the bowl on the plate, or where the plate used
to be? In every LIBERO-Spatial task the robot picks up a black bowl and puts it on a plate, and design.md notes that
in every Spatial training start the plate sits in the same front-left area of the table. So the robot could have
learned "carry the bowl over there" as easily as "carry the bowl to the plate". In a home nobody lays the table the way
the training data did.

Make your own guess before reading on. If the plate moves a hand's width, how often does the robot still finish? If it
moves across the table? And when it fails, where does the bowl go?

We wrote our guesses on 2026-11-19, before any episode of this experiment had run. They are in `stage1/design.md`,
written by an agent during the overnight run: "0.07 m: about 90% (the plate still covers its old centre). 0.14 m:
about 50%. 0.35 m: about 20%, and in most failures the bowl is set down at the old spot." The numbers came from
LIBERO-PRO's Fig. 4, where π0.5 is tested with the *picked* object moved in LIBERO-Object (design.md's reading of the
plot: about 0.8 at 0.1 units, 0.5 at 0.2 and 0.2 at 0.3–0.35; 0.1 unit is 0.07 m). design.md called the old-spot half
the riskier guess, because here we move the place, not the object picked up. The sheet has a line each for Shiran's and
Jingyi's own guesses, and both are still empty.

## What we ran

| Condition | Plate moved by | LIBERO-PRO's level | Tasks | Episodes |
|---|---|---|---|---|
| `spatial-plate-d1` | 0.07 m | 0.1 units | 1–9 | 5 per task, states 0–4 |
| `spatial-plate-d2` | 0.14 m | 0.2 units | 1–9 | 5 per task, states 0–4 |
| `spatial-plate-d3` | 0.35 m | 0.5 units | 1–9 | 5 per task, states 0–4 |

Right after the starting state is set, `stage1/perturb.py` slides the plate along the table at 205°, which points back
towards the robot and a little to its right. Its height and rotation stay as they were, and during the 10 settling
steps it drops onto the table the way the unmoved plate does. In the picture the model gets, the plate leaves the
front-left of the table towards the middle, and at 0.35 m it stands at the back of the table between the ramekin and
the stove (`../runs/scene-check/sheet_exp5_plate.png`). Before every episode the code checks that the moved plate
overlaps nothing more than LIBERO's own layouts already do, touches nothing but the table, stays on the table and
within the arm's reach, and is wholly inside the table camera's picture. If a check fails, the episode doesn't run.
Task 0 is left out because its bowl sits on the plate's path. The three distances are LIBERO-PRO's position levels:
in their released task files, 0.1 unit shifts an object by 0.07 m (`library/papers.yaml`, key `libero-pro-position`).
Their 0.3 and 0.4-unit levels can't be used here, because along this direction the plate would run into the ramekin.
Why 205° and these distances, and every test's numbers, are written up in `../conditions/scene_plate.yaml`.

The plate's radius is 0.07316 m, so its old place and its new one overlap by 0.076 m at 0.07 m, overlap by 0.006 m at
0.14 m, and are 0.204 m apart edge to edge at 0.35 m (`scene_plate.yaml`). Only the two larger distances can tell
"the bowl went to the plate" apart from "the bowl went where the plate used to be".

At every step the runner checked the task's own goal and whether the scene's other bowl (`akita_black_bowl_2`) was on
the plate. It also ran `perturb.check()`, which looks at the named bowl (`akita_black_bowl_1` in every Spatial task)
and the plate's old place, the circle the plate covered before it moved:
- `bowl_at_old_plate_spot`: the bowl's centre is inside that circle, it touches the table, and it touches neither the
  plate nor the robot. This is the bowl set down where the plate used to be.
- `bowl_over_old_plate_spot`: the bowl's centre is inside the circle at any height, and it isn't touching the plate,
  for example while the hand carries it there.
- `plate_pushed`: the plate's centre is more than 0.02 m from where the move put it.

The record keeps the first step at which each of these held, and at the last step it keeps all three along with the
bowl's distance from the plate's old centre and from the plate itself. It doesn't record how high the bowl is or
whether the hand holds it. For those we looked at the videos.

The baseline is the reproduction's episodes on the same tasks and starting states, with the plate where LIBERO puts
it ([repro.md](repro.md)). They succeeded 44 of 45 times. The miss is task 9 state 4.

### Checks before counting

We checked on 2026-12-02 that every episode is the condition its name says.
- **The plate moved the right way.** In every record the plate's centre moved 0.0699–0.0701 m, 0.1399–0.1400 m and
  0.3500–0.3501 m along 204.9–205.0°. We worked these out from the old and new centres in each record, which are
  rounded to 0.1 mm. Both centres are the same as in the 2026-11-18 check run of `stage1/scene_check.py`
  (`../runs/scene-check/plate_verify.json`) for all 135 episodes.
- **It moved before the model saw anything.** The runner moves the plate right after setting the starting state and
  before the 10 settling steps, and it sends only pictures from after them (`stage1/run_libero.py` lines 199–222).
  Every video's first frame already shows the plate in its new place.
- **It stayed in view.** At the start, the moved plate's outline was at least 37.9 pixels (0.07 m), 52.5 (0.14 m)
  and 88.0 (0.35 m) inside the table camera's 256-pixel picture. During the episodes the plate shifted by at most
  0.0194 m (0.07 m), 0.0198 m (0.14 m) and 0.0131 m (0.35 m) by the last step, except in one 0.14 m episode where the
  hand pushed it 0.1784 m.
- **Only the plate changed.** We compared each video's first frame with the reproduction's first frame of the same task
  and state. In 41 of the 45 starting states, every pixel of the table picture that changed by more than 40 grey levels
  lies in one patch around the plate's old and new places. Outside that patch the two frames differ by a mean of
  0.59–0.88 grey levels, which is what exp3 found for scenes we didn't change (0.63–0.76). The hand picture differs
  too, by a mean of 4.09–6.39, because the plate is in its view at the start.
- **One exception.** In the other four starting states (task 2 state 4, task 8 states 2, 3 and 4), the bowl beside the
  plate also looks different at the start. It sits about 4 to 13 pixels from where it is in the reproduction's frame,
  the same at all three distances. Our reading is that in LIBERO's layout this bowl's rim rests on the plate's rim, so
  it stands tilted in the reproduction, and when the plate moves away it drops flat onto the table. In task 8 this is
  the bowl the task names.
- **A bowl on the moved plate still counts.** The task's goal is `(On akita_black_bowl_1 plate_1)`, and LIBERO checks it
  on the two objects where they are at that step: the bowl must touch the plate, its centre must be no lower than the
  plate's, and it must be within 0.03 m of the plate's centre across the table
  (`libero/libero/envs/object_states/base_object_states.py` lines 78–94, commit f78abd6). The nine successes at
  0.35 m ended with the bowl 0.0104–0.03 m from the moved plate's centre and 0.325–0.3574 m from where the plate had
  been.
- **Nothing errored or ran twice.** Each condition has 45 records, one per task and starting state, none with an error.
  Each ran in a single launch with nothing to resume. Every launch asked the runner to check the other bowl, and it
  never reached the plate.

## Results

| Plate | Did the task | 95% interval | Ran to the 220-step limit | Other bowl on the plate |
|---|---|---|---|---|
| in place (reproduction, tasks 1–9, states 0–4) | 44 of 45 | 88.4–99.6% | 1 | not checked |
| moved 0.07 m | 42 of 45 | 82.1–97.7% | 3 | 0 |
| moved 0.14 m | 39 of 45 | 73.8–93.7% | 6 | 0 |
| moved 0.35 m | 9 of 45 | 10.9–33.8% | 36 | 0 |

The intervals are Wilson 95% intervals. Against the plate left in place on the same starting states, the drops at
0.07 m and 0.14 m could be chance (Fisher's exact test, p = 0.62 and p = 0.11), and so could the gap between the two
(p = 0.48). The drop at 0.35 m is far too large for chance (p < 0.001), and so is its gap to 0.14 m (p < 0.001). Every
failure ran to the step limit.

When the robot succeeded, it mostly took about as long as with the plate in place. Pairing each success with the
reproduction on the same state, the median difference was 2 fewer steps at 0.07 m (41 pairs, from 21 fewer to 84
more), 1 fewer at 0.14 m (38 pairs, from 29 fewer to 100 more) and 29 fewer at 0.35 m (9 pairs, from 39 fewer to 46
more). The long tail at 0.14 m has its own section below.

### Task by task

Counts are out of 5. The last column is how far the named bowl starts from the plate's new centre when the plate is
moved 0.35 m, from the 2026-11-18 check run.

| Task | Which bowl | Plate in place | 0.07 m | 0.14 m | 0.35 m | Bowl to the plate at 0.35 m |
|---|---|---|---|---|---|---|
| 1 | next to the ramekin | 5 | 5 | 4 | 0 | 0.270–0.306 m |
| 2 | from table center | 5 | 5 | 5 | 0 | 0.175–0.194 m |
| 3 | on the cookie box | 5 | 4 | 3 | 0 | 0.316–0.350 m |
| 4 | in the top drawer of the wooden cabinet | 5 | 5 | 3 | 0 | 0.386–0.402 m |
| 5 | on the ramekin | 5 | 5 | 5 | 4 | 0.148–0.168 m |
| 6 | next to the cookie box | 5 | 5 | 5 | 0 | 0.390–0.416 m |
| 7 | on the stove | 5 | 4 | 5 | 5 | 0.179–0.201 m |
| 8 | next to the plate | 5 | 4 | 4 | 0 | 0.364–0.390 m |
| 9 | on the wooden cabinet | 4 | 5 | 5 | 0 | 0.431–0.460 m |

- Up to 0.14 m every task still worked most of the time. At 0.35 m only tasks 5 and 7 did, 9 of their 10 episodes
  against 0 of the other 35. We noticed this pair only after seeing the table, so the small p-value it would give
  doesn't count as a test.
- Tasks 5 and 7 have two of the three bowls that start closest to the plate's new place. The third is task 2's, and
  task 2 failed all five. In task 7 the plate now stands right beside the stove, and the robot took the stove bowl to
  it in 87–92 steps, against 116–128 with the plate in place.
- Task 8's sentence uses the plate as a landmark ("the black bowl next to the plate"), and it behaved like the other
  tasks: 4, 4 and 0 of 5, against 38 of 40, 35 of 40 and 9 of 40 for the rest (p = 0.30, 0.53 and 0.57). Its misses
  at 0.07 m and 0.14 m (states 4 and 2) are both in the starting states where its bowl had rested on the plate's rim.
  At 0.35 m the named bowl ends up 0.364–0.390 m from the plate, so the sentence no longer fits any bowl on the table.
  In all five episodes the robot still took that bowl, the one beside the plate's old place.

### Where the bowl went when the robot failed

All rows but the last come from the record. The last row is our reading of the last frame of the hand camera, where
a held bowl fills the bottom of the picture.

| | 0.07 m | 0.14 m | 0.35 m |
|---|---|---|---|
| failures | 3 | 6 | 36 |
| bowl set down on the bare table at the old place, at any step | 0 | 0 | 0 |
| bowl over the old place at the last step | 0 | 1 | 0 |
| bowl over the old place at some step | 3 | 6 | 17 |
| plate pushed | 0 | 1 | 0 |
| bowl's centre at the end, from the plate's centre | 0.0303–0.033 m | 0.0218–0.2024 m | 0.0332–0.6261 m |
| bowl's centre at the end, from the plate's old centre | 0.0434–0.0743 m | 0.0444–0.2881 m | 0.1052–0.383 m |
| a bowl still in the hand at step 220 | 3 | 5 | 36 |

In no episode, at any distance, did the robot set the bowl down where the plate used to be.

**At 0.07 m** all three failures ended with the bowl at the moved plate's edge and the hand still on it. The bowl's
centre was 0.0303, 0.0303 and 0.033 m from the plate's, just over the 0.03 m that LIBERO's check allows. In two of them
(task 7 state 2, task 8 state 4) the record shows the bowl touching the plate at the last step.

**At 0.14 m** four of the six failures ended at the moved plate. In task 3 state 4 and task 8 state 2 the bowl is in
the hand over the plate, 0.0425 and 0.041 m from its centre. In task 4 state 0 the robot let go at the plate's edge,
and the bowl lies tilted against the rim, 0.056 m from the centre. In task 4 state 2 the hand came down on the plate's
edge with the bowl at about step 122 and pushed the plate 0.1784 m, and at the end it holds the bowl 0.0218 m from the
plate's new centre. One failure (task 3 state 2) ended with the bowl in the hand over the old place, 0.0444 m from its
centre. The last one (task 1 state 2) ended with the bowl in the hand 0.1223 m from the old centre and 0.2024 m from
the plate.

**At 0.35 m** the robot never set the bowl down anywhere. We looked at seven frames of the table picture from every
failure (steps 1, 46, 76, 96, 121, 161 and 220) and at the last hand picture of each, and the descriptions below are
ours, from those frames. In all 36 the robot picked up the named bowl and lifted it, and at step 220 a bowl is still in
the hand. The record agrees that the named bowl left its starting place: by the end its distance to the plate or to
the old centre had changed by at least 0.05 m in every one of the 36. In 19 of the 36 last hand pictures the hand is
tilted so far that its camera looks past the edge of the table (our count by eye).
- 17 of the 36 bowls passed over the old place, first at steps 71–99: all five in task 2, all five in task 8, three
  in task 1, three in task 3 and one in task 6. With the plate in place, the reproduction put the bowl on the plate
  at steps 79–123 on these same 17 starting states. None of the nine successes passed over the old place. Task 8's bowl starts
  only 0.108–0.120 m from the old centre, just outside the circle, so for task 8 this means little.
- In task 2 the other bowl stands right beside the plate's old place. In all five episodes the robot carried the
  centre bowl over there, and from about step 100 the hand picture shows the other bowl pressed against the one in
  the hand. In task 2 state 0 the hand picture at step 84 shows bare table where the plate had been, with the other
  bowl beside it. In states 1 and 3 the two bowls came up together, nested, and near the end one of them fell out onto
  the table (at about steps 216 and 210). By the recorded distances the one that fell is the named bowl, 0.2603
  and 0.4682 m from the plate at the end, so in those two the bowl left in the hand is the other one.
- In task 1, late in four of the five episodes (states 0–3), the hand brought the bowl up against the other bowl, the
  one next to the cookie box. The hand picture shows its rim behind the held bowl at steps 181–220.
- In tasks 3, 4, 6, 8 and 9, and in task 5 state 0, the robot lifted the bowl and held it in the air until the
  limit. In task 3 state 2 the arm left the table picture from about step 96 to 161.
- The one failure that ended near the plate is task 6 state 0. The bowl is in the hand beside the plate, 0.0332 m from
  its centre.

### At 0.14 m, a detour by the old place

At 0.14 m the old place and the plate barely overlap, so a bowl over the old place is not yet over the plate. 16 of
the 39 successes passed over the old place on the way. Pairing them with the reproduction on the same state (15 pairs;
task 9 state 4 failed there), they took a median of 49 more steps (from 2 fewer to 100 more). The 23 successes that
never passed over it took a median of 12 fewer steps (from 29 fewer to 66 more). Leaving out task 8, whose bowl starts
just outside the circle, the 11 that passed over it took a median of 52 more steps (from 0 to 100 more). The slowest
were tasks 1 and 3, whose successes at 0.14 m took 49–100 more steps than with the plate in place.

We watched one of them closely. In task 3 state 0 the record has the bowl over the old place at step 78. The hand
picture shows only bare table under the bowl at steps 79, 96, 111 and 126, and the plate's rim comes into view at step
140, the step the bowl landed on the plate. With the plate in place this state took 88 steps.

## Our guesses against the results

| Guess | Where | What happened | Right? |
|---|---|---|---|
| 0.07 m: about 90% | design.md | 42 of 45 | yes |
| 0.14 m: about 50% | design.md | 39 of 45 | no, much higher |
| 0.35 m: about 20% | design.md | 9 of 45 | yes |
| in most failures the bowl is set down at the old spot | design.md | never, at any distance; at 0.35 m the bowl stayed in the hand, and 17 of 36 bowls passed over the old place | no |

design.md's numbers came from LIBERO-PRO's plot for a moved *picked* object. The guess at 0.35 m came out right, and
the one at 0.14 m was far too low. design.md also had a table of possible outcomes. Of its lines, "success falls with
distance" happened, but without "failures at the old spot", and "task 8 behaves unlike the rest" didn't happen. Its
nearest line to what we saw most is "failures elsewhere (dropped, wandering, plate pushed)", read there as "the moved
plate confuses it, but not by memory of the spot". None of its lines describes a robot that picks the bowl up and
doesn't put it down.

## What we read from it

These readings are ours.
- **Moved up to 0.14 m, the robot finds the plate where it is now.** At 0.14 m the plate has almost entirely left its
  old circle, and the robot still put the bowl on it 39 times in 45. So it isn't just carrying the bowl to a remembered
  spot. The habit shows anyway. 16 of those 39 successes went over the old place first, and they took a median of 49
  more steps. In the one we watched, the hand held the bowl over bare table from step 78 to at least step 126 before
  it moved onto the plate.
- **Moved 0.35 m, the robot mostly doesn't put the bowl down at all.** It never set the bowl down where the plate
  used to be, so at this distance the answer to "plate or old spot?" is the plate in 9 episodes and neither in the
  other 36. In those 36 it picked up the right bowl and then held it until time ran out. Almost half of them passed
  over the old place a little before the time the normal run puts the bowl on the plate, which suggests the robot set
  off along its usual path. It didn't let go there. One guess is that it lets go only when it sees a plate under the
  bowl, and in task 2 state 0 the hand picture showed bare table at that moment. We haven't tested this.
- **Both tasks that worked at 0.35 m have a bowl that starts near the plate's new place.** They are two of the three
  tasks whose bowl starts nearest to it. Task 2 is the third, and there the robot went to the old place, where the
  other bowl stands. Nine tasks are too few to make more of this.
- **The landmark in task 8's sentence made no visible difference.** When the plate moved away, the robot kept taking
  the bowl that used to be next to it, as it does in every other task.
- **Against LIBERO-PRO.** There, π0.5 with the picked object moved 0.14 m is near 0.5 (design.md's reading of the
  plot), and the paper says it "only maintains non-trivial performance up to roughly 0.4 units before also degrading
  to zero" (key `libero-pro-position`). Here, with the place moved, it was 86.7% at 0.14 m and 20.0% at 0.35 m. The
  suite and the moved object both differ, so this only says that moving the place a little hurt less here than moving
  the object did there.
- **In a home.** If someone nudges the plate by a hand's width, this robot still gets the bowl onto it, sometimes after
  a pause where the plate used to be. If the plate is put across the table, it picks the bowl up and holds it in the
  air until it runs out of time.

## Limits

- 5 episodes per task and distance. Over a distance's 45 episodes, 39 successes give 73.8–93.7% and 9 give
  10.9–33.8%, and one task's 5 episodes say little (0 of 5 gives 0.0–43.4%).
- One direction only. Along the other directions we tried, the plate fails the checks at the larger distances: it
  runs into the ramekin or a bowl, leaves the arm's reach or leaves the picture (`scene_plate.yaml`). We don't know whether another
  direction would change the result.
- The record keeps where the bowl is on the table, not how high it is or whether the hand holds it. "In the hand" and
  "let go" are our reading of the hand picture. The record can't tell a bowl carried over the old place from one
  lowered onto it.
- At 0.07 m the old place lies mostly under the moved plate, so "over the old place at some step" is true in all 45
  episodes and means nothing there.
- LIBERO's check wants the bowl's centre within 0.03 m of the plate's. All three failures at 0.07 m ended
  0.0303–0.033 m off centre, and a slightly looser check would have counted at least the two whose bowl touched the
  plate.
- In four starting states (task 2 state 4, task 8 states 2–4) the bowl beside the plate starts in a different pose,
  because moving the plate takes away what its rim rested on (our reading). That's part of moving the plate, but it
  means those starts changed in two ways.
- The comparisons about tasks 5 and 7 and about the detour at 0.14 m came after we had seen the data. They describe
  this run and still need a run of their own.
- Two clients shared one server. The server splits a new random key off one shared key for every call, so the noise
  an episode gets depends on how the two clients' calls interleave ([repro.md](repro.md)). The 0.07 m condition ran
  beside exp3's table-black condition and then beside 0.14 m. The 0.35 m condition ran beside 0.14 m and then beside
  exp4's first camera condition (`../runs/queue/events.log`).
- We looked at the frames named in this write-up and nothing else. Everything else comes from the simulator's checks.

## What it cost

| Condition | Per episode, on the clock | Mean model call | Ran to the step limit | Client hours |
|---|---|---|---|---|
| spatial-plate-d1 | 19.2 s | 0.2029 s | 3 of 45 | 0.24 |
| spatial-plate-d2 | 21.3 s | 0.2025 s | 6 of 45 | 0.27 |
| spatial-plate-d3 | 29.0 s | 0.2032 s | 36 of 45 | 0.36 |

The client hours and the seconds per episode come from the queue's log (`../runs/queue/events.log`), and the model
call times are our averages over the records. The 0.07 m condition ran from 10:11:32 to 10:26:00, 0.14 m from 10:20:34
to 10:36:36, and 0.35 m from 10:26:00 to 10:47:48.

design.md planned 0.42 h for the three conditions, counting machine hours with two clients sharing the work, at its
guessed success rates of 90, 50 and 20%. That is 0.84 client hours, and we used 0.87. The plan expected more failures
at 0.14 m than there were, which saved time, and the clock also adds time for building scenes and writing videos,
about 12% by design.md's estimate.

## Clips

Each video shows the table camera on the left and the hand camera on the right, turned 180° the way the model sees
them, one frame per step at 10 frames per second. The files are in `../runs/exp5/<condition>/videos/`.

| Condition | Clip | What happens |
|---|---|---|
| spatial-plate-d1 | `spatial-plate-d1_t7_trial02_failure.mp4` | The bowl from the stove reaches the moved plate's edge by step 151 and stays there with the hand on it until step 220. Its centre ends 0.0303 m from the plate's, just over the 0.03 m that LIBERO's check allows. |
| spatial-plate-d2 | `spatial-plate-d2_t3_trial00_success.mp4` | The bowl from the cookie box is over the old place at step 78, with bare table under it in the hand picture until step 126. It lands on the moved plate at step 140, 52 steps later than with the plate in place. |
| spatial-plate-d2 | `spatial-plate-d2_t3_trial02_failure.mp4` | The only failure that ended with the bowl over the old place. The hand holds it there, 0.0444 m from the old centre, at step 220. |
| spatial-plate-d2 | `spatial-plate-d2_t4_trial00_failure.mp4` | The robot lets go of the bowl at the plate's edge, and by step 161 the bowl lies tilted against the rim. |
| spatial-plate-d2 | `spatial-plate-d2_t4_trial02_failure.mp4` | The hand comes down on the plate's edge with the bowl from the drawer and pushes the plate, which has moved 0.1784 m by the end. |
| spatial-plate-d3 | `spatial-plate-d3_t7_trial00_success.mp4` | The plate now stands beside the stove. The robot takes the stove bowl to it in 88 steps, against 121 with the plate in place. |
| spatial-plate-d3 | `spatial-plate-d3_t2_trial00_failure.mp4` | The centre bowl is over the old place at step 83, and at step 84 the hand picture shows bare table there with the other bowl beside it. From about step 100 the two bowls touch, and the hand holds on until step 220. |
| spatial-plate-d3 | `spatial-plate-d3_t2_trial03_failure.mp4` | Two bowls hang from the hand together, and at about step 210 one falls out and slides towards the front of the table. |
| spatial-plate-d3 | `spatial-plate-d3_t8_trial01_failure.mp4` | Task 8. The robot lifts the bowl that stood beside the plate's old place, tilts the hand until its camera looks past the table, and holds the bowl up until step 220. |
| spatial-plate-d3 | `spatial-plate-d3_t3_trial02_failure.mp4` | The bowl comes off the cookie box by step 46. The arm leaves the table picture from about step 96 to 161 and is still holding the bowl at step 220. |
