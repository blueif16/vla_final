# Experiment 4: move the table camera

Run on 2026-12-02 from 10:36 to 11:35 on our desktop GPU, with the official `pi05_libero` checkpoint and openpi's
settings (5 of 10 actions run per call, 10 settling steps, a 220-step limit on LIBERO-Spatial, seed 7). The server was
ours, `stage1/serve_policy.py`, which is openpi's server plus two switches that this experiment leaves off. Each angle
ran 5 episodes per task on starting states 0–4, in trial-major order (state 0 of every task first, then state 1, and
so on). Raw records are in `../runs/exp4/<condition>/episodes.jsonl`. The success counts and intervals come from
`python3 stage1/summarise.py stage1/runs/exp4`, and the other counts are ours, from the same records and the videos.
The checks we made on 2026-12-02 are recorded in `library/papers.yaml` (section `exp4_2026_12_02`). The videos stay on
our machine.

## The question

How far can the table camera move before the robot gets lost? At every step `pi05_libero` gets two pictures together
with the sentence. One comes from a camera that faces the robot from the other side of the table, and the other from a
camera on the robot's hand. In a home someone might bump the table camera. So before each episode we moved the table
camera round the table by a fixed angle, and counted how often the robot still put the named bowl on the plate. The
hand camera, the scene and the sentence stayed as they were.

Experiment 3 ([exp3.md](exp3.md)) asked the same thing from the other end. On these same starting states the robot
still finished 25 of 50 with the table picture black, and none with the hand picture black. So this experiment also
asks what a moved table picture does compared with no table picture at all.

Make your own guess before reading on. At what angle does the robot start to fail? And when it fails, does it take
the wrong bowl, or reach for the right one in the wrong place?

We wrote our guesses on 2026-11-19, before any episode of this experiment had run. They are in `stage1/design.md`,
written by an agent during the overnight run: "5° about baseline, 10° a small drop, 20° about half, 40° mostly failing,
75° near 0". It based them on LIBERO-Plus, which found camera changes among the worst (π0 94.2 → 15.8, OpenVLA-OFT
97.1 → 59.7, "all camera kinds and sizes mixed; no per-angle numbers, no π0.5"), and on its own check that "even 5°
changes the table picture by a mean of 10.93–12.36 grey levels per pixel". It also asked a question of the videos.
When the robot fails, "does it reach to a consistent wrong spot (as if the old view still held) or wander?" The sheet
has a line each for Shiran's and Jingyi's own guesses, and both are still empty.

## What we ran

| Condition | Table camera moved round the table by | First table picture against the unmoved one, mean difference per pixel | Episodes |
|---|---|---|---|
| `spatial-cam-s1` | 5° | 10.35–11.82 grey levels | 5 per task, states 0–4 |
| `spatial-cam-s2` | 10° | 16.07–18.21 | 5 per task, states 0–4 |
| `spatial-cam-s3` | 20° | 22.81–26.26 | 5 per task, states 0–4 |
| `spatial-cam-s4` | 40° | 32.72–39.20 | 5 per task, states 0–4 |
| `spatial-cam-s5` | 75° | 40.42–43.86 | 5 per task, states 0–4 |

The third column compares the first frame of each video with the reproduction's first frame of the same task and
state (our measure, from the videos).

Right after the starting state is set, `stage1/perturb.py` swings the table camera round the vertical line through the
table's centre. The camera keeps its height (1.610 m), its distance from that line (0.659 m) and its downward tilt
(38.9°), and its direction turns by the same angle, so it still faces the table. This is the move LIBERO-Plus calls
"horizontal rotation". Positive angles swing the camera from the front of the table towards the robot's left, and at
75° it looks across the table from the robot's left side (`../runs/scene-check/sheet_exp4_camera.png`). At 5° the
camera moves about 5.7 cm sideways (design.md's arithmetic). The angles double from 5°, the gap LIBERO-Plus used
between its training and test views, and stop at 75°, LIBERO-Plus's largest. Why this move and these sizes is written
up in `../conditions/scene_camera.yaml`. Only the camera's position and direction change. Nothing in the scene moves.

The move happens before the 10 settling steps, and the runner sends the model only pictures from after them
(`stage1/run_libero.py` lines 199–222), so every picture the model got came from the moved camera.

75° ran only because 40° passed a rule that Shiran set on 2026-11-19, before the run. 75° would run only if 40°
succeeded in at least 25 of its 50 episodes (`run_if` in `stage1/plan.yaml`). 40° got 48, and at 11:16:46 the queue
logged "run_if met for exp4/spatial-cam-s5: exp4/spatial-cam-s4 succ=48/50 rate=0.96 >= 0.5"
(`../runs/queue/events.log`).

At every step the runner checked the task's own goal and whether the scene's other bowl (`akita_black_bowl_2`) was on
the plate. The camera move adds no checks of its own. The baseline is the reproduction's episodes on the same starting
states, with the camera where LIBERO puts it ([repro.md](repro.md)). They succeeded 49 of 50 times. The miss is task 9
state 4.

### Checks before counting

We checked on 2026-12-02 that every episode is the condition its name says.
- **The camera moved by the stated angle.** Every record stores the camera's pose before and after the move. Before
  the move it is LIBERO's own pose in all 250 records. After it, the camera sits at 5.00, 10.00, 20.00, 40.00 or
  75.00° round the table's centre, 0.6586 m from it (0.6587 at 75°, from rounding) and at the same height of 1.6104 m,
  and its direction has turned by the same angle about the vertical. We worked these angles out from the stored pose,
  which is rounded to four decimals. All 50 records of a condition hold the same pose.
- **The model got the moved picture from its first call.** The runner saved the request of the first call of each
  condition (task 0, state 0). We compared each with the same request from a run where the camera didn't move (exp6's,
  whose table picture is identical to the ones in exp1's and exp3's saved requests). The table picture differs by a
  mean of 11.26, 17.41, 24.14, 34.88 and 43.61 grey levels per pixel at 5, 10, 20, 40 and 75°. The hand picture, the
  robot's state and the sentence are identical to the last digit. In the videos the first table picture differs from
  the reproduction's by the amounts in the table above. The check run of 2026-11-18 found 10.35–11.75 at 5° and
  40.9–43.55 at 75° on tasks 7 and 8 (`scene_camera.yaml`).
- **The hand picture didn't change.** In the first frame of every video the hand picture differs from the
  reproduction's by 0.87–1.26 grey levels per pixel. In exp3, scenes we didn't touch differed by 0.96–1.24 in the same
  comparison, which we put down to video compression.
- **The camera stayed moved for the whole episode.** The move changes the camera's pose in the simulator's model, and
  only LIBERO's rebuild of the scene for the next episode puts it back (`scene_camera.yaml`). The videos agree. For
  each episode we took the pixels where its first frame differs from the reproduction's first frame by more than 30
  grey levels (5,456 to 22,361 of the 50,176 pixels, more at larger angles). In every frame of every video, at least
  66.5% of those pixels were closer to the episode's own first frame than to the unmoved one, and at 5–40° at least
  73.9%. When we ran the same test on the reproduction's videos, whose camera never moved, against the moved first
  frames of 5°, 20° and 75°, the share was never above 33.6%. So no frame in any episode went back to the old view.
- **Nothing errored or ran twice.** Each condition has 50 records, one per task and starting state, none with an error,
  and each video has one frame per step. Each condition ran in a single launch, and all five used one server, started
  at 09:48:10 that morning and stopped at 11:35:19. Every launch asked the runner to check the other bowl, and it never
  reached the plate.

## Results

| Table camera | Did the task | 95% interval | Ran to the 220-step limit | Other bowl on the plate |
|---|---|---|---|---|
| where LIBERO puts it (reproduction, states 0–4) | 49 of 50 | 89.5–99.6% | 1 | not checked |
| moved 5° | 49 of 50 | 89.5–99.6% | 1 | 0 |
| moved 10° | 47 of 50 | 83.8–97.9% | 3 | 0 |
| moved 20° | 49 of 50 | 89.5–99.6% | 1 | 0 |
| moved 40° | 48 of 50 | 86.5–98.9% | 2 | 0 |
| moved 75° | 28 of 50 | 42.3–68.8% | 22 | 0 |

The intervals are Wilson 95% intervals. Up to 40°, no difference from the unmoved camera is larger than chance would
give (Fisher's exact test, p = 1.0 at 5°, 20° and 40°, and p = 0.62 at 10°). Together the four angles finished 193 of
200 (93.0–98.3%). The drop at 75° is far too large for chance (p < 0.001), and so is the gap between 40° and 75°
(p < 0.001). Every failure ran to the step limit.

Up to 40° the successes also took as long as with the camera unmoved. Pairing each success with the reproduction on
the same state, the median difference was 1 step fewer at 5° (48 pairs, from 27 fewer to 70 more), 1 fewer at 10° (47
pairs, from 32 fewer to 28 more), 1 fewer at 20° (48 pairs, from 32 fewer to 49 more) and 2 fewer at 40° (47 pairs,
from 29 fewer to 35 more). At 75° the successes were slower. The median was 121 steps against 102 on the same states,
and the same state took a median of 13 steps longer (27 pairs, from 16 fewer to 85 more). The 28th success at 75° is
task 9 state 4, the state the reproduction failed, and it took 167 steps.

### Task by task

Counts are out of 5. The last column is experiment 3's run with the table picture black, on the same states.

| Task | Which bowl | Unmoved | 5° | 10° | 20° | 40° | 75° | Table picture black |
|---|---|---|---|---|---|---|---|---|
| 0 | between the plate and the ramekin | 5 | 5 | 5 | 5 | 5 | 1 | 5 |
| 1 | next to the ramekin | 5 | 5 | 5 | 5 | 5 | 0 | 2 |
| 2 | from table center | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| 3 | on the cookie box | 5 | 4 | 5 | 4 | 4 | 5 | 5 |
| 4 | in the top drawer of the wooden cabinet | 5 | 5 | 3 | 5 | 4 | 0 | 1 |
| 5 | on the ramekin | 5 | 5 | 5 | 5 | 5 | 1 | 1 |
| 6 | next to the cookie box | 5 | 5 | 5 | 5 | 5 | 4 | 4 |
| 7 | on the stove | 5 | 5 | 5 | 5 | 5 | 5 | 0 |
| 8 | next to the plate | 5 | 5 | 5 | 5 | 5 | 3 | 0 |
| 9 | on the wooden cabinet | 4 | 5 | 4 | 5 | 5 | 4 | 2 |

- Up to 40° the seven failures fell on three tasks. Task 3 failed once each at 5°, 20° and 40° (states 0, 3 and 2).
  Task 4 failed states 0 and 4 at 10° and state 0 at 40°. Task 9 failed state 4 at 10°, the state the reproduction
  failed too. Task 4 also fails with nothing changed. It failed 3 of its 50 episodes in the reproduction
  ([repro.md](repro.md)), and state 0 failed in a check run of 2026-11-18 with the camera where LIBERO puts it
  (`library/papers.yaml`, key `our-exp6-checks`). Task 3 never failed in the reproduction's 50, and three failures in
  20 against none in 50 would give p = 0.021. We picked task 3 out after seeing the table, so that isn't a test.
- At 75° tasks 2, 3 and 7 still went 5 of 5, and tasks 0, 1, 4 and 5 finished 1 of 20 between them.
- Tasks 7 and 9 start from the same table, with one bowl on the stove and one on the cabinet
  ([exp1-shared-table.md](exp1-shared-table.md)), and only the sentence says which one to take. They went 20 of 20 and
  19 of 20 at 5–40°, and 5 and 4 of 5 at 75°. At 75° we looked at the table picture at steps 35 and 70 of all ten
  episodes. In every one the hand was at the sentence's bowl by step 35, the stove bowl in task 7 and the cabinet bowl
  in task 9. Task 7 was slower than usual at 75°, 126–169 steps against 116–128.

### The failures up to 40°

We looked at both pictures at steps 1, 40, 80, 120, 170 and 220 of all seven. In the three task 3 failures and the
task 9 one, the robot carried the bowl to the plate and was still holding it at the plate's edge at step 220. In the
three task 4 failures the hand stayed over the open drawer, and the bowl never came out of it.

### How the robot failed at 75°

The record says only that LIBERO's check never counted the named bowl as on the plate, and that the other bowl never
got there either. The rest of this section is our reading of the videos. We looked at both pictures at steps 1, 40,
80, 120, 170 and 220 of all 22 failures, and at more frames, some enlarged, of the failures in tasks 0, 1, 4, 5 and 9.

| What we saw | Failures | Where |
|---|---|---|
| lifted the named bowl and still held it at the plate's edge at step 220 | 7 | task 0 states 1, 2, 4; task 4 states 0, 1, 3; task 6 state 3 |
| lifted the named bowl, carried it to the right of the plate and held it until the limit | 4 | task 5 states 1–4 |
| lifted the named bowl out of the drawer and dropped it on the table | 1 | task 4 state 2 |
| set the named bowl on the plate, by our eye, and LIBERO's check still didn't count it | 1 | task 9 state 2 |
| picked up the ramekin that stands next to the named bowl | 3 | task 1 states 0, 3, 4 |
| picked up the other bowl | 1 | task 1 state 1 |
| never lifted the named bowl, with the hand next to it | 4 | task 0 state 3; task 4 state 4; task 8 states 0, 1 |
| we can't tell | 1 | task 1 state 2 |

**In 13 of the 22 the robot lifted the right bowl, and it never counted as on the plate.** In task 0 the named bowl
stands between the ramekin and the plate. In states 1 and 4 the open hand came down beside the bowl on the plate's
side at about step 60, and the bowl was in the hand only after step 110. State 2 had it by step 110. In all three the
bowl was still in the hand at step 220, and the hand picture shows the plate just beyond it. Task 4 states 0, 1 and 3
had the bowl out of the drawer by step 90 and ended the same way, and so did task 6 state 3.

In task 5 the robot lifted the bowl off the ramekin by about step 90 in all four failures, then carried it away to the
right of the plate in the table picture, and in states 2, 3 and 4 the hand camera ends up looking at the wall. In task
5 state 2 the hand picture shows the other bowl pressed against the held one from about step 120, and at step 220 the
cookie box that bowl stood on is bare in the table picture. Task 4 state 2 lifted its bowl out of the drawer by step
90, had it lying on the table beside the cookie box by step 150, and ended with the hand above it. In task 9 state 2
the robot lifted the cabinet bowl by step 80, and from about step 190 the bowl sits on the plate in the table picture
with the hand gone. LIBERO counts a bowl as on the plate only when the two touch, the bowl's centre is no lower than
the plate's and the two centres are within 0.03 m of each other across the table (key `libero-ontop-check`). From this
angle we can't see which of these failed.

**In 4 the hand took something else.** The named bowl in task 1 stands next to the ramekin, a small dish. In the hand
picture the ramekin has a plain white inside, and the black bowls have a patterned one. In states 0, 3 and 4 the hand
went to that corner of the table and lifted the ramekin, and in state 0 it carried the ramekin over the plate. In state
1 the hand went to the other bowl, beside the cookie box, and held it until the limit with the camera looking at the
wall. In state 2 the ramekin and the named bowl were both under the hand from about step 60 to 160, and we couldn't
tell what it held. The runner doesn't check the ramekin, so all of this comes from the frames.

**In 4 the robot never lifted the named bowl.** In task 0 state 3 the hand came down beside the bowl on the plate's side
by step 60 and stayed there, empty, until the limit. In task 4 state 4 the hand stayed over the open drawer with the
bowl inside. In task 8 the named bowl stands next to the plate. In states 0 and 1 the hand was over the plate by step
40 and stayed over it or near it until the limit, and we didn't see a bowl lifted. In the reproduction of task 8
state 0 the hand passes over the plate first too, and it has the bowl in hand by step 80.

So design.md's question gets a mixed answer. We didn't see one consistent wrong spot, and in most failures the robot
found the right bowl and then failed to finish. The nearest thing to a shifted reach is in tasks 0, 1 and 8, where the
hand came down next to the named bowl, on the plate's side of it, on the ramekin or over the plate. We didn't measure
where the hand went, so this is a reading by eye.

### Next to experiment 3

At 75° the robot did about as well as with the table picture black, 28 against 25 of 50 on the same states (p = 0.69).
It didn't fail on the same states, though. 14 states failed in both runs, 8 failed only at 75° and 11 failed only with
the table picture black. The biggest gaps are task 7, 5 of 5 at 75° against 0 of 5 with the table picture black
(p = 0.0079), and task 0, 1 of 5 against 5 of 5 (p = 0.048). We picked these two out after seeing the table, so they
describe this run and aren't tests.

## Our guesses against the results

| Guess | Where | What happened | Right? |
|---|---|---|---|
| 5°: about baseline | design.md | 49 of 50 | yes |
| 10°: a small drop | design.md | 47 of 50, which chance could give (p = 0.62) | no clear drop |
| 20°: about half | design.md | 49 of 50 | no |
| 40°: mostly failing | design.md | 48 of 50 | no |
| 75°: near 0 | design.md | 28 of 50 | no |
| failures reach to one wrong spot, or wander | design.md | mostly the right bowl lifted and not put down; in tasks 0, 1 and 8 the hand often came down next to the named bowl | partly |

design.md also had a table of possible outcomes. The nearest line is "flat to 10–20°, then a fall", read there as "a
bump is fine, a camera moved elsewhere is not". What we saw stays flat further out, to 40°, and the fall comes
somewhere between 40° and 75°.

## What we read from it

These readings are ours.
- **Moving the table camera up to 40° round the table made no difference we could measure.** The robot finished 193 of
  200 jobs, and its successes took as many steps as with the camera unmoved. At 40° the table picture in the first
  request of task 0 differs from the unmoved one by a mean of 34.88 grey levels per pixel. Experiment 3 showed that the
  table picture isn't worthless here, since without it the robot finished only 25 of 50. So whatever the table picture
  gives the robot, it still got it from a camera 40° away. This run can't tell which part of the picture that is.
- **At 75° the moved picture was worth about as much as no picture, but it didn't act like no picture.** The robot
  still took the right bowl in task 7 every time, where a black table picture failed every time. In tasks 0 and 1 it
  did worse than with a black picture, and those are the tasks where the hand came down beside the bowl or on the
  ramekin next to it. One guess, which we haven't tested, is that at 75° the table picture still tells the robot which
  object to go for and roughly where it is, and "roughly" isn't good enough when something else stands right beside
  the bowl.
- **Most failures came after the grasp.** In 13 of the 22 the robot had the right bowl in its hand and then didn't get
  it counted on the plate. It held it at the plate's edge, carried it away, dropped it on the table, or set it on the
  plate in a way LIBERO's check didn't count.
- **The sentence still chose the bowl.** On the shared table of tasks 7 and 9, the hand went to the bowl the sentence
  named in all ten 75° episodes, and the other bowl never reached the plate in any of the 250 episodes.
- **In a home.** If someone knocks the table camera round the table by up to 40°, this robot does its job on these
  tables as well as before. If the camera ends up at the side of the table, the robot fails 22 of 50 jobs, about as
  many as the 25 it fails with the camera covered.

### Against LIBERO-Plus

LIBERO-Plus reports camera changes as one of the factors that hurt most. In its Table 1, π0 fell from 94.2 to 15.8
under camera changes and OpenVLA-OFT from 97.1 to 59.7 (`library/papers.yaml`, key `libero-plus-camera`). Our π0.5 lost
nothing we could measure up to 40° and fell to 56.0% at 75°. The two results can't be lined up, for reasons that come
from the paper and its released code.
- π0.5 isn't among the models LIBERO-Plus tested.
- Its camera column mixes every kind and size of camera change. It moves the camera further away (1.01 to 2.00
  times the distance), moves it round the scene on a sphere ("altering azimuth and elevation within 15-75 degree
  cones"), and turns it in place by 2 to 10°. Of its 376 camera tasks on LIBERO-Spatial, 108 change the angle round the
  table alone, which is the move we made, and 130 change it together with 15° of elevation (key `libero-plus-camera`,
  our count from their task list).
- It doesn't report success per angle, so there is no number to put next to ours at any of our five angles.
- Its angles go both ways round the table, 114 positive and 124 negative on Spatial, and ours went one way only.

The same table has one more pair that touches our question. OpenVLA-OFT_w, the version that LIBERO-Plus lists as
seeing only the third-person view, the one from the table's side, fell from 95.3 to 16.8. That is much further than
OpenVLA-OFT's fall from 97.1 to 59.7. If the hand camera is what separates the two, then there too the model with a
hand camera held up better when the table camera moved. That reading is ours, and we haven't checked what else
differs between the two versions. During fine-tuning, openpi turns the table picture in its own plane by up to 5° and
crops it to 95% (key `openpi-image-input-exp3`), which is a smaller and different change from moving the camera round
the table. What π0.5 saw in pre-training isn't public. So our result says that π0.5 on Spatial
came through this one kind of move far better than π0 came through LIBERO-Plus's mix. It doesn't say which of the
differences explains that.

## Limits

- 5 episodes per task and angle. Over a condition's 50 episodes, 28 successes give 42.3–68.8%, and one task's 5
  episodes say little (5 of 5 gives 56.6–100%, 0 of 5 gives 0.0–43.4%).
- One kind of move, in one direction. Turning the camera in place, design.md's next idea, and the other direction
  round the table haven't been run, and nobody has decided to run them. We have no angle between 40° and 75°, so we
  don't know where the drop starts.
- Spatial only. On Spatial each starting table belongs to one task, except tasks 7 and 9, and the sentence names the
  bowl. So the robot may lean on the table picture less here than on Goal (our guess, as in exp3).
- The kinds of failure come from frames, by eye. The runner records only whether the named bowl and the other bowl were
  on the plate. It doesn't record where the hand went or what it held, and it doesn't watch the ramekin. "Held at the
  plate's edge" means that the hand picture showed the bowl in the hand with the plate just beyond it. In task 9 state
  2 we can't see why LIBERO's check didn't count the bowl.
- The comparisons about task 3, about tasks 0 and 7 against exp3, and about bowls with a close neighbour came after we
  had seen the data. They describe this run and still need a run of their own.
- Two clients shared one server. The server splits a new random key off one shared key for every call, so the noise
  an episode gets depends on how the two clients' calls interleave ([repro.md](repro.md)). 5° ran beside exp5's 0.35 m
  condition and then beside 10°. 10° ran beside 5° and then 20°, and 20° beside 10° and then 40°. 40° ran beside 20°
  and then exp6's one-step condition, and 75° beside exp6's two conditions and then alone for its last 2.5 minutes
  (`../runs/queue/events.log`). Exp3's table-black run had other neighbours, earlier the same morning.
- We looked at the frames named in this write-up and nothing else. Everything else comes from the simulator's checks.

## What it cost

| Condition | Per episode, on the clock | Mean model call | Ran to the step limit | Client hours |
|---|---|---|---|---|
| spatial-cam-s1 | 17.8 s | 0.208 s | 1 of 50 | 0.25 |
| spatial-cam-s2 | 17.5 s | 0.2041 s | 3 of 50 | 0.24 |
| spatial-cam-s3 | 17.0 s | 0.2015 s | 1 of 50 | 0.24 |
| spatial-cam-s4 | 17.1 s | 0.202 s | 2 of 50 | 0.24 |
| spatial-cam-s5 | 22.2 s | 0.1948 s | 22 of 50 | 0.31 |

The client hours and the seconds per episode come from the queue's log (`../runs/queue/events.log`), and the model
call times are our averages over the records. 5° ran from 10:36:36 to 10:51:30, 10° from 10:47:48 to 11:02:27, 20°
from 10:51:31 to 11:05:44, 40° from 11:02:27 to 11:16:46 and 75° from 11:16:46 to 11:35:18.

design.md planned 0.58 h for 5–40°, counting machine hours with two clients sharing the work, at its guessed success
rates. That is 1.16 client hours, and we used 0.97. For 75° it planned 0.21 h, the time if every episode failed, which
is 0.42 client hours, and we used 0.31. The robot failed far less often than the guesses expected, and a success ends
early. The clock also adds time for building scenes and writing videos, about 12% by design.md's estimate.

## Clips

Each video shows the table camera on the left and the hand camera on the right, turned 180° the way the model sees
them, one frame per step at 10 frames per second. The files are in `../runs/exp4/<condition>/videos/`.

| Condition | Clip | What happens |
|---|---|---|
| spatial-cam-s4 | `spatial-cam-s4_t8_trial00_success.mp4` | At 40° the robot, the stove and the cabinet all sit in other places in the table picture. The robot still puts the bowl beside the plate onto it in 104 steps, against 118 with the camera unmoved. |
| spatial-cam-s1 | `spatial-cam-s1_t3_trial00_failure.mp4` | At 5° the bowl from the cookie box is over the plate by step 80, and at step 220 it's still in the hand at the plate's edge. |
| spatial-cam-s5 | `spatial-cam-s5_t7_trial02_success.mp4` | At 75° the hand is at the stove bowl by step 35, and the bowl is on the plate at step 169, against 128 with the camera unmoved. |
| spatial-cam-s5 | `spatial-cam-s5_t1_trial03_failure.mp4` | Task 1 wants the bowl next to the ramekin. The hand lifts the ramekin instead, and carries it until step 220 while the bowl stays where it was. |
| spatial-cam-s5 | `spatial-cam-s5_t1_trial01_failure.mp4` | The hand goes to the other bowl, beside the cookie box, lifts it and ends with its camera looking at the wall. |
| spatial-cam-s5 | `spatial-cam-s5_t0_trial03_failure.mp4` | The open hand comes down beside the bowl, on the plate's side, by step 60, and stays there, empty, until step 220. |
| spatial-cam-s5 | `spatial-cam-s5_t4_trial01_failure.mp4` | The bowl is out of the drawer by step 90, and at step 220 it's still in the hand at the plate's edge. |
| spatial-cam-s5 | `spatial-cam-s5_t5_trial03_failure.mp4` | The bowl comes off the ramekin by about step 90. The hand carries it over to the right of the plate and holds it until step 220, with its camera looking at the wall. |
| spatial-cam-s5 | `spatial-cam-s5_t9_trial02_failure.mp4` | The cabinet bowl sits on the plate from about step 190 by our eye, with the hand gone, and the episode still counts as a failure. |
| spatial-cam-s5 | `spatial-cam-s5_t8_trial00_failure.mp4` | The hand goes over the plate by step 40, next to the named bowl, and stays over it or near it until step 220 without lifting a bowl. |
