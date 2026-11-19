# Stage 1 design sheet: experiments 1 to 6

Drafted for Shiran and Jingyi to decide on together. **Shiran decided the open choices for experiments 2 to 6 on
2026-11-19 (~00:50)**: package A, in the order 2 → 3 → 5 → 4 → 6, with a new "natural" request written by an agent
from one fixed rule. Each decision is marked "Decided by Shiran, 2026-11-19" under its table; the options and the
drafter's recommendations stay as drafted, so the alternatives remain visible. A choice the decision didn't address
is marked as still open, and one that only follows from the decided conditions says so. The guesses below were
written before any result and stay as they were. What the team has decided lives in
[chapter 6](../docs/learn/06-where-we-stand.md); these decisions still need to be added there. The queue runs them
from [`plan.yaml`](plan.yaml) (updated 2026-11-19).

Written 2026-11-19 by an agent during the overnight run, before anyone has looked at experiment 1's results. The
drafter did not open `stage1/runs/exp1/`, so every guess here was written blind. Published numbers come from
[`library/papers.yaml`](../library/papers.yaml) (sections `conditions_2026_11_18`, `scene_perturb_2026_11_18` and
`repro_check_2026_11_18`, all checked 2026-11-18) and are copied, not rounded. Our guesses and readings are marked
"ours".

One yardstick for weighing the options, in Shiran's words (2026-11-11, chapter 6): "as long as it's not producing very
obvious things" and "fun and intuitive, just a bit different, like fun science experiments on these models".

## What every experiment shares

- **Model and settings.** `pi05_libero` on our server (`stage1/serve_policy.py`: stock openpi plus the `num_steps`
  and `mask_text` switches), seed 7, 5 of each 10 actions run, 10 wait steps, step limit 220 on Spatial and 300 on
  Goal, both images turned 180° and resized to 224 px, trial-major order, starting states 0 to n−1 of every task.
  (A prepared speed fix, `runs/queue/run_libero_speed.patch`, would run the first trial of every task and then the
  rest task by task; the starting scenes are the same in either order.)
- **Baseline.** The reproduction ([`results/repro.md`](results/repro.md)): Spatial 493/500 (98.6%), Goal 484/500
  (96.8%), starting states 0–49. It already covers every starting state used below, so no experiment needs its own
  unchanged run. (That's the lead's choice from the night of the run, open.)
- **Success.** LIBERO's own goal check for the episode's task, unless an experiment says otherwise. On Goal the
  runner also checks the other nine tasks' goals at every step, so we know which task got done. On Spatial it checks
  whether the second bowl (`akita_black_bowl_2`) reached the plate, i.e. the wrong bowl.
- **Time.** hours = conditions × tasks × episodes per task × seconds per episode ÷ 2 clients ÷ 3600. Seconds per
  episode with 2 clients, measured in the reproduction: Spatial 15.0 success / 30.7 failure (220 steps), Goal 14.9 /
  39.0 (300 steps). Blank-instruction successes took about 20% more steps. The two bounds assume every episode
  succeeds or every one fails. "Likely" uses our guesses below. The clock adds about 11–12% on top (building scenes,
  writing videos): in the reproduction a client took 17.0 s (Spatial) and 17.4 s (Goal) per episode on the clock,
  against 15.2 and 15.7 s inside episodes (our arithmetic from repro.md).
- **Precision** (our arithmetic: Wilson 95% intervals, and Fisher's exact test against the baseline):

| Episodes per condition | Result 50% | Result 90% | Result 100% | A drop from baseline is clear (p < 0.05) at |
|---|---|---|---|---|
| 50 (5 per task) | 36.6–63.4 (±13.9) | 78.6–95.7 | 92.9–100 | ≤ 45/50 on Goal, ≤ 46/50 on Spatial |
| 100 (10 per task) | 40.4–59.6 (±9.8) | 82.6–94.5 | 96.3–100 | ≤ 92/100 on Goal, ≤ 95/100 on Spatial |

Two conditions near 50% need about 22 points between them to differ clearly at 50 episodes each, about 15 at 100.
One task on its own with 5 episodes says almost nothing (5 of 5 → 56.6–100%).

---

## Experiment 1: erase the instruction (designed, running now)

**Guess first.** If we erase the instruction, will the robot still put the bowl on the plate? **In a real home:** a
robot that does its usual job whatever you say.

**Our guess (ours).** Spatial blank about 60–70%, because LIBERO-CF measured 68.2 on this checkpoint (Table I) and
most Spatial tables give the task away; our 2026-11-11 run on the one shared-table pair (tasks 7 and 9) got 8 of 40,
which pulls the suite down a little. Goal blank about 10% (LIBERO-CF 10.2; Grant et al. 5.8% over 500; Jang et al.
9.0% on LeRobot's checkpoint), and in most blank Goal episodes it still finishes *some* task (Jang et al. report 94.0%
any-task completion). Masked and blank within 10 points of each other, since neither gives a task word (weak guess).
Another task's sentence: followed in about 90% of episodes, because on Goal the starting states of different tasks
are nearly the same layout (our check: they differ by at most 0.0802–0.0993 in the state arrays), so task k's table
with task k+1's sentence is close to a normal task k+1 episode. Jang et al. got 92.0% and 96.0% on GR00T N1.7.

Shiran's guess: ______ Jingyi's guess: ______

**Conditions.** Spatial: blank `""`, blank with every text token masked (as LIBERO-CF's released server does). Goal:
the same two, plus another task's sentence (task k gets task k+1's, task 9 gets task 0's). 10 per task each.

**Counting.** Own-goal success. Goal: which task got done. Other-task: success means the sentence's task got done
("followed"); the scene's own task is recorded separately; the episode ends only on the sentence's goal or the step
limit. Spatial: second bowl on the plate.

| If we see | It means (ours) |
|---|---|
| Spatial blank near 68, Goal blank near 10 | our setup matches LIBERO-CF; the table settles most Spatial tasks, the words pick the task on Goal |
| blank and masked differ by more than ~15 points | how the words are removed matters, and points to which one LIBERO-CF used |
| Goal blank finishes one task far more than others | the robot has a default job it falls back on |
| other-task followed close to baseline | it does read the words when they name a known task; the blank drop is missing information, not deafness |

**Time.** 500 episodes. All succeed: 2 × 10 × 10 × 18.0 ÷ 2 ÷ 3600 = 0.50 h (Spatial) + 2 × 10 × 10 × 17.9 ÷ 7200 =
0.50 h + 1 × 10 × 10 × 14.9 ÷ 7200 = 0.21 h → **1.20 h**. All fail: 2 × 10 × 10 × 30.7 ÷ 7200 = 0.85 h + 3 × 10 ×
10 × 39.0 ÷ 7200 = 1.63 h → **2.48 h**. Planned 1.7 h; likely about 1.9 h.

---

## Experiment 2: say it your own way (Goal)

**Guess first.** Does it still work if you say it your own way? **In a real home:** people don't talk like the
training data.

**Our guess (ours).**
- LIBERO-PRO's paraphrases: about 95%. A third party measured 96.1% on exactly these sentences (LIBERO-PRO issue #27,
  1,000 episodes, against 98.5% with the originals). So this one will most likely say "nothing changes".
- Requests the way a person would say them (new, see open choices): 75–90% if the object names stay, lower where a
  sentence renames an object. LIBERO-Para took π0.5 from 97.6 to 71.4 over 4,092 paraphrases, and renamed objects
  caused most of the drop (Fig. 7: 19.8–51.0 points).
- Chinese: 15–30%, close to the blank number. Dong et al. got 16.8 with machine-translated Chinese (97.6 in English),
  Chen et al. a drop of 78.0 points.
- Typo: about 90% overall. In nine of the ten sentences the other words still single out the task (our reading).
  Task 4 is the exception: "put the bwol on top of the cabinet" differs from task 2 ("put the wine bottle on top of
  the cabinet") only in the misspelled word, so we guess task 4 sometimes puts the wine bottle up there instead.

Shiran's guess: ______ Jingyi's guess: ______

**What changes.** Only the sentence, the same one on every call of an episode. Sentences are in
`conditions/prompts_goal.yaml` (rules and sources in its header). Goal only, because it is the one suite where all ten
tasks share a table and only the words say which job is wanted.

| Condition | Example (task 1, "put the bowl on the stove") |
|---|---|
| paraphrase (LIBERO-PRO, first candidate) | "place the bowl on the stove" |
| natural (rule N1, written 2026-11-19 by an agent, see the decisions below) | "could you set the bowl on the stove for me?" |
| chinese (written by an agent, not yet read by a native speaker) | "把碗放到炉子上" |
| typo (2nd and 3rd letters of the first object's noun swapped) | "put the bwol on the stove" |

**Counting.** Own-goal success, plus which other task got done (typo task 4 → did task 2's goal come true?).

| If we see | It means (ours) |
|---|---|
| paraphrase ≥ 46/50 | matches issue #27; mild rewording is harmless |
| natural near baseline | everyday phrasing is fine as long as it names the objects |
| natural well below paraphrase | the way people really talk trips it up; a home user would notice |
| natural failures cluster on renamed objects | the object names carry the meaning (fits LIBERO-Para) |
| Chinese near 10% | it treats Chinese as no instruction at all |
| Chinese well above blank | some meaning gets through, maybe from PaliGemma's multilingual pre-training |
| typo drops only on task 4, doing task 2 | it reads the remaining words; the typo erased the one word that mattered |
| typo drops everywhere | one unfamiliar token derails it (e.g. "bowl" is one token, "bwol" two) |

**Time (proposal, decided: paraphrase 5/task, natural 10/task, Chinese 5/task, typo 10/task = 300 episodes).** All
succeed: 300 × 14.9 ÷ 2 ÷ 3600 = **0.62 h**. All fail: 300 × 39.0 ÷ 7200 = **1.63 h**. Likely (95 / 85 / 20 / 90%)
0.85 h.

**Choices** (options as drafted; decisions below the table).

| Choice | Options | Trade-offs | Recommendation (drafter's) |
|---|---|---|---|
| Which rewordings | (a) LIBERO-PRO only (b) natural only (c) both | (a) comparable to 96.1, but likely obvious; (b) new and closer to a home, no published number; (c) costs one more condition | (c): PRO as the anchor, natural as the new part |
| How to write "natural" | (a) Shiran and Jingyi each write one sentence per task the way they'd ask at home, frozen before the run; the two alternate by episode (`texts`) (b) a published set: Jang et al.'s Table X or LIBERO-Plus's chatty rewrites (c) LIBERO-Para's kinds, one object-kept and one object-renamed per task | (a) most real, small and hand-made; (b) comparable, but not how we talk; (c) separates "different words" from "different noun", needs care to write | (a), with each sentence tagged by what it changes (polite, indirect, extra words, other verb, other noun) so failures can be read by kind |
| Chinese lines | (a) keep, after a native speaker on the team reads them (b) machine translation like Dong et al. | (a) real speech, loose comparison; (b) closer to the papers, still not their sentences | (a); read them before the run, since a fix afterwards changes the result |
| Typo | keep as is, or swap more words | one swap is the gentlest case; more swaps test something else | keep |
| Counts | 5/task all (200 ep) · mixed as above (300) · 10/task all (400) | 0.41–1.08 h · 0.62–1.63 h · 0.83–2.17 h | mixed: more episodes where the answer may sit near the baseline |

**Decided by Shiran, 2026-11-19:**
- Which rewordings: (c) both, LIBERO-PRO's paraphrase and a natural request.
- How to write "natural": none of (a)–(c). An agent writes one request per task from ONE fixed, recorded rule, "the
  way a person would really ask (e.g. indirect/polite, a different everyday verb, extra words), same meaning and
  objects", frozen before the run. The rule (N1) and the ten sentences are in `conditions/prompts_goal.yaml` (key
  `natural`, rule in the header), written 2026-11-19 before any natural episode ran. N1 makes three changes to every
  sentence: the frame "could you …?", the everyday verb from a fixed table (open → pull open, put on → set, put in →
  stick, push → slide, turn on → switch on), and "for me" at the end. Every object and place word is kept, so the row
  "natural failures cluster on renamed objects" above can't come up, and since all three changes are made together,
  the condition can't say which one did any harm (ours). Checked against the typo warning above: task 4's sentence,
  "could you set the bowl on top of the cabinet for me?", keeps "the bowl", the one word that tells it from task 2.
- Counts: mixed, as proposed (paraphrase 5, natural 10, Chinese 5, typo 10 per task; 300 episodes).
- Typo: one swap, as written (kept at 10/task).
- Chinese lines: kept at 5/task. Whether a native speaker on the team reads the ten lines before the run was not part
  of the decision and is still open.

The natural sentences are frozen, so experiment 2 runs first after experiment 1.

---

## Experiment 3: which camera does it need? (Spatial)

**Guess first.** Which camera does it need? **In a real home:** a camera gets covered or breaks.

**Our guess (ours, weak; no published number for π0.5).** Wrist camera black: 40–80%. The table camera still shows
where everything is, so the robot should get near the bowl, and we expect the misses at the grasp. A model can do
LIBERO without a wrist view when trained that way (LIBERO-Plus's third-view-only OpenVLA-OFT_w: 95.3), but ours was
trained with one, and an all-black picture is new to it. Table camera black: 0–20%. On Spatial the table picture is
what tells the robot both which task it is and where the bowl and plate are.

Shiran's guess: ______ Jingyi's guess: ______

**What changes.** One image becomes all zeros after preprocessing (what the model receives); the other image, the
sentence and the scene are unchanged. Conditions: wrist black, table black.

**Counting.** Own-goal success, second bowl on the plate. From a few videos per condition: did it reach the right bowl
before failing?

| If we see | It means (ours) |
|---|---|
| wrist black near baseline | the table camera alone is enough here; the wrist view is a spare |
| wrist black fails at the grasp | the wrist view guides the last few centimetres |
| table black near 0 | it can't work out which task or where; on Spatial we can't tell which of the two it lost |
| table black well above 0 | the wrist view plus remembered moves carry it, a sign of memorised motion |
| both near 0 | it needs both; losing either camera stops it |

**Time (proposal, decided: 2 conditions × 10 tasks × 5/task = 100 episodes).** All succeed: 2 × 10 × 5 × 15.0 ÷ 2 ÷ 3600 =
**0.21 h**. All fail: 2 × 10 × 5 × 30.7 ÷ 7200 = **0.43 h**. Likely (60 / 20%) 0.34 h.

**Choices** (options as drafted; decisions below the table).

| Choice | Options | Trade-offs | Recommendation (drafter's) |
|---|---|---|---|
| Suite | (a) Spatial only (b) Spatial + Goal with the table black (+50 ep, +0.10–0.27 h) (c) Goal only | On Spatial the table camera does two jobs (which task, where). On Goal the words give the task, so table-black there tests "where" alone | (a); add (b) if the hour allows, it is the cleanest split |
| Kind of lost camera | (a) black image (b) camera masked out, the way openpi feeds the absent third camera (`image_mask` False in `libero_policy.py`, our reading at 215abfb) (c) frozen picture (first frame repeated) | (a) a covered lens, easy to show, never seen in training; (b) "the software knows it's gone", fairer to the model, needs a server change; (c) a stuck feed, needs a runner change | (a) now; (b) as a later follow-up |
| Counts | 5/task (100 ep) · 10/task (200 ep, 0.42–0.85 h) | the two conditions likely sit far apart, so 50 each should separate them | 5/task |

**Decided by Shiran, 2026-11-19:** wrist black and table black, (a) Spatial only, (a) a black image, 5/task (100
episodes). Adding Goal with the table black (b) and the masked or frozen camera stay later ideas.

---

## Experiment 4: the table camera moves (Spatial)

**Guess first.** How far can the table camera move before the robot gets lost? **In a real home:** someone bumps the
camera.

**Our guess (ours).** 5° about baseline, 10° a small drop, 20° about half, 40° mostly failing, 75° near 0. LIBERO-Plus
found camera changes among the worst (π0 94.2 → 15.8, OpenVLA-OFT 97.1 → 59.7, all camera kinds and sizes mixed; no
per-angle numbers, no π0.5). Even 5° changes the table picture by a mean of 10.93–12.36 grey levels per pixel (our
check), so an early drop wouldn't be absurd.

Shiran's guess: ______ Jingyi's guess: ______

**What changes.** The table camera orbits the table's centre by 5, 10, 20, 40 or 75° (LIBERO-Plus's "horizontal
rotation"), keeping its height, distance and tilt (`conditions/scene_camera.yaml`). At 5° it moves about 5.7 cm
sideways (0.659 m × sin 5°, our arithmetic). The wrist camera, the scene and the sentence don't change.

**Counting.** Own-goal success, second bowl on the plate. From videos: does it reach to a consistent wrong spot (as if
the old view still held) or wander?

| If we see | It means (ours) |
|---|---|
| flat to 10–20°, then a fall | a bump is fine, a camera moved elsewhere is not |
| already down at 5–10° | even a small bump breaks it; a real-home risk |
| a steady slide with no clear break | no single safe limit; every degree costs something |
| failures reach to a shifted spot | it maps picture positions to arm moves it memorised for one view |

**Time (proposal, decided: 4 angles × 10 tasks × 5/task = 200 episodes; 75° only by the rule below, +50).** All succeed: 4 ×
10 × 5 × 15.0 ÷ 2 ÷ 3600 = **0.42 h**. All fail: 4 × 10 × 5 × 30.7 ÷ 7200 = **0.85 h**. 75° adds 0.10–0.21 h.
Likely 0.58 h without 75°.

**Choices** (options as drafted; decisions below the table).

| Choice | Options | Trade-offs | Recommendation (drafter's) |
|---|---|---|---|
| Is 75° a bump? | (a) keep 5–75 (b) 5–40, and run 75 only if 40° still succeeds in at least half its episodes (rule fixed before the run) (c) drop 75 | At 75° the camera looks across the table from the robot's left (`runs/scene-check/sheet_exp4_camera.png`); that's a moved camera, not a bump. If 40° already fails, 75° adds a sure zero | (b) |
| Which motion | (a) orbit (built, checked) (b) turn in place 2–10° (LIBERO-Plus's "camera orientation") (c) both | A bumped camera on a mount mostly turns in place; the orbit is closer to "placed somewhere else". (b) needs new code and checks | (a) tonight; (b) next if the orbit breaks early |
| Suite | Spatial only, or also Goal | on Spatial a lost view loses both "which task" and "where" | Spatial only, for time |

**Decided by Shiran, 2026-11-19:** orbit 5, 10, 20 and 40° at 5/task, and 75° only if 40° succeeds at least half
the time, i.e. (b). The rule is fixed before the run in `plan.yaml` (`run_if: {condition: spatial-cam-s4, min_rate:
0.5}` on `spatial-cam-s5`): the queue runs 75° after 40° has finished and only if 40° got at least 25 of its 50
episodes; otherwise it writes "INFO skipped exp4/spatial-cam-s5 rule …" and moves on. Follows from the decided
conditions: (a) the orbit, on Spatial only. Turning the camera in place (b) stays the next idea if the orbit breaks
early.

---

## Experiment 5: the plate moves (Spatial, tasks 1–9)

**Guess first.** If we move the plate, does the bowl go to the plate or to where the plate used to be? **In a real
home:** no kitchen is set up like the training data.

**Our guess (ours).** 0.07 m: about 90% (the plate still covers its old centre). 0.14 m: about 50%. 0.35 m: about 20%,
and in most failures the bowl is set down at the old spot. Reasons: in LIBERO-PRO's Fig. 4, π0.5 with the *picked*
object moved in LIBERO-Object sits near 0.8 at 0.1 units, 0.5 at 0.2 and 0.2 at 0.3–0.35 (our reading of the plot;
0.1 unit = 0.07 m); LIBERO-PRO's own Spatial swap test gives π0.5 0.2. And in every Spatial training start the plate
sits in the same front-left area, so "carry it there" may be what it learned. The old-spot half is the riskier guess,
since we move the place, not the object picked.

Shiran's guess: ______ Jingyi's guess: ______

**What changes.** Right after the start state is set, the plate slides 0.07, 0.14 or 0.35 m along 205° (back towards
the robot, a little to its right), LIBERO-PRO's 0.1, 0.2 and 0.5-unit levels (`conditions/scene_plate.yaml`). Every
move passed five tests in all 450 starts (no new overlap or contact, on the table, within reach, wholly in the
picture). Task 0 is left out because its bowl sits on the path.

**Counting.** Own-goal success (the check names the objects, so it still works after the move). Extra:
`bowl_at_old_plate_spot` (bowl set down on the bare table within the plate's radius, 0.07316 m, of its old centre),
`bowl_over_old_plate_spot`, `plate_pushed` (> 0.02 m), second bowl on the plate. Only 0.14 and 0.35 m can tell "old
spot" from "plate"; at 0.07 m the two overlap.

| If we see | It means (ours) |
|---|---|
| success falls with distance, failures at the old spot | it remembers where the plate was more than it looks |
| 0.35 m still mostly succeeds | it finds the plate in the picture |
| failures elsewhere (dropped, wandering, plate pushed) | the moved plate confuses it, but not by memory of the spot |
| task 8 ("next to the plate") behaves unlike the rest | its sentence's landmark moved, so its words no longer fit the table |

**Time (proposal, decided: 3 distances × 9 tasks × 5/task = 135 episodes).** All succeed: 3 × 9 × 5 × 15.0 ÷ 2 ÷ 3600 =
**0.28 h**. All fail: 3 × 9 × 5 × 30.7 ÷ 7200 = **0.58 h**. Likely (90 / 50 / 20%) 0.42 h.

**Choices** (options as drafted; decisions below the table).

| Choice | Options | Trade-offs | Recommendation (drafter's) |
|---|---|---|---|
| Distances | (a) 0.07, 0.14, 0.35 (b) 0.14 and 0.35 only (0.19–0.38 h) (c) 0.35 only at 10/task | 0.07 can't answer "old spot or plate" but shows whether a small shift already hurts; fewer distances buy more episodes each | (a) |
| Direction | (a) 205° only (b) add a second direction | 203° and 207° gave the same accept results; other directions fail the tests at the larger distances (ramekin, reach, out of view) | (a) |
| Plate out of view | (a) never (apply() refuses it; closest edge 37.9 px inside) (b) add a condition where it leaves the picture (e.g. 90° at 0.14 m is out in every start) | (b) is a different question, "the target is where the robot can't see it" | (a); keep (b) as a later idea |
| Counts | 5/task (135 ep) or 10/task (270 ep, 0.56–1.15 h) | each distance at 45 episodes is ±14.6 at 50%, enough for the curve's shape | 5/task |

**Decided by Shiran, 2026-11-19:** (a) all three distances, 0.07, 0.14 and 0.35 m, tasks 1–9, 5/task (135
episodes). Follows from the decided conditions: (a) 205° only, and (a) the plate never leaves the picture; the
out-of-view case (b) stays a later idea.

---

## Experiment 6: think less, look again less often (Spatial)

**Guess first.** What if it thinks less, or looks again less often? **In a real home:** a cheaper, slower computer;
reacting when something moves.

**Our guess (ours, no published number).** 1 refinement step instead of 10: 85–95%. With one step the model returns
roughly the average of the actions it learned, which works when the demonstrations agree. Running all 10 actions of
a chunk before looking again: 90–98%, since nothing in a LIBERO scene moves on its own. Two snags for the story: in
two smoke episodes, 1 step cost 0.165 and 0.192 s per call against 0.197–0.228 s with 10 (our wrapper check,
2026-11-18, two clients, not controlled), so most of a call is reading the images and "a cheaper computer" barely
gets cheaper. And "reacting when something moves" can't be shown in scenes where nothing moves.

Shiran's guess: ______ Jingyi's guess: ______

**Conditions.** `num_steps` 1 or 2 (default 10); `replan_steps` 1 or 10 (default 5). 5 refinement steps were cut on
2026-11-18 at the user's request.

**Counting.** Own-goal success, second bowl on the plate, and steps to success (it may get there slower or jerkier).

| If we see | It means (ours) |
|---|---|
| 1 step near baseline | the refinement steps buy little on LIBERO |
| 1 step drops, with hands ending between two objects | refinement matters; one step averages two ways of doing it |
| 10 actions per look near baseline | looking again every 5 or every 10 steps doesn't matter in a still scene |
| 10 actions per look drops | it relies on correcting itself mid-move |

**Time (proposal, decided: keep 2, 1 step and 10 actions per look, × 10 tasks × 5/task = 100 episodes).** All succeed: 2 × 10
× 5 × 15.0 ÷ 2 ÷ 3600 = **0.21 h**. All fail: 2 × 10 × 5 × 30.7 ÷ 7200 = **0.43 h**. Running 10 actions per look
saves about 13 calls per success, so it is a little cheaper (ours). Likely 0.21 h. Keeping all four adds 1-action
looks, which call the model every step: about 2.1–2.4 times the time per episode (ours: ~125 calls on a success
instead of ~27), and 0.54–1.07 h for the four.

**Choices** (options as drafted; decisions below the table).

| Choice | Options | Trade-offs | Recommendation (drafter's) |
|---|---|---|---|
| Keep it? | (a) all 4 (b) 2: 1 step and 10 actions per look, the two "do less" ends (c) drop | It is the experiment furthest from "what does the robot go by", the cheaper-computer story is weak on our timing, and a likely "nothing changes" is the obvious kind of result. A surprise (1 step works as well as 10) would still be fun to show | (b), run last so it can be cut |

**Decided by Shiran, 2026-11-19:** (b), only 1 refinement step and 10 actions per look, 5/task (100 episodes), run
last. 2 refinement steps and 1 action per look are dropped from `plan.yaml`.

---

## Episode budget for experiments 2 to 6

The user wants the whole thing quick. Three packages (bounds by the formula; "likely" from our guesses; the clock
adds ~12%):

| Package | Episodes | Bounds (h) | Likely (h) | On the clock (h) |
|---|---|---|---|---|
| A. proposed above | 835 (+50 if 75° runs) | 1.74–3.91 | 2.40 | ~2.7 (~2.9 with 75°) |
| B. 5 per task everywhere | 735 | 1.53–3.36 | 2.15 | ~2.4 |
| C. today's `plan.yaml` (after the 23:58 cut) | 1,085 | 2.38–5.19 | 3.42 | ~3.8 |

What package A buys: 50 episodes per condition, ±13.9 points at 50%, and a drop from the baseline shows clearly at
45/50 or below on Goal (46/50 on Spatial); natural and typo get 100, ±9.8 at 50% and a clear drop at 92/100 or below.
Near the top, 50 of 50 still means anything from 92.9 to 100%. Per task, the numbers are a hint only. Package C's
likely 3.42 h is over the 3 h target. Drafter's recommendation: A, in the order 2 → 3 → 5 → 4 → 6, so the experiment
furthest from the question runs last (`plan.yaml` today runs 6 before 5 and 4).

**Decided by Shiran, 2026-11-19:** package A, in the order 2 → 3 → 5 → 4 → 6. `plan.yaml` now runs exactly this,
with each condition's planned hours taken from the "likely" figures above (0.85 + 0.34 + 0.42 + 0.58 + 0.21 =
2.40 h, plus 0.21 h if 75° runs). Its early check flags a condition as slow only when the first 10 episodes take
more than 1.3 times what the measured costs give for the steps they actually ran (`settings.time_check`): a run to
the step limit costs 30.7 s (Spatial) or 39.0 s (Goal), shorter episodes cost the same per step, plus the clock
outside the episode. A condition that fails a lot, or whose successes take more steps, is no longer flagged for that
alone.

## Summary

| # | Conditions | Suite | Tasks | Episodes | Hours (all succeed – all fail) | Choices (decided by Shiran, 2026-11-19, unless marked open) |
|---|---|---|---|---|---|---|
| 1 | blank, blank masked (both suites); other task (Goal) | Spatial + Goal | 0–9 | 500 (10/task) | 1.20–2.48 (running) | none now |
| 2 | paraphrase, natural, Chinese, typo | Goal | 0–9 | 300 (5/10/5/10 per task) | 0.62–1.63 | natural added, written by an agent from rule N1; counts mixed; Chinese read-through still open |
| 3 | wrist black, table black | Spatial | 0–9 | 100 (5/task) | 0.21–0.43 | Spatial only; black image |
| 4 | orbit 5, 10, 20, 40° (+75° by rule) | Spatial | 0–9 | 200 (+50) | 0.42–0.85 (+0.10–0.21) | 75° only if 40° ≥ 25/50 (run_if); orbit |
| 5 | plate 0.07, 0.14, 0.35 m at 205° | Spatial | 1–9 | 135 (5/task) | 0.28–0.58 | 3 distances; plate stays in view |
| 6 | 1 refinement step; 10 actions per look | Spatial | 0–9 | 100 (5/task) | 0.21–0.43 | keep 2, run last |
| 2–6 | | | | 835 (+50) | 1.74–3.91; likely ~2.7 on the clock | package A; order 2 → 3 → 5 → 4 → 6 |
