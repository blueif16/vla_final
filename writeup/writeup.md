# Words, eyes or habit? What π0.5 relies on in LIBERO's kitchen

Jingyi Fu and Shiran Wang · Group 19 · CS 6180, Khoury College

Our code, the run plan and every episode's record are at https://github.com/blueif16/vla_final.

## Abstract

π0.5 is a vision-language-action model, which looks at camera pictures, reads an instruction and sends a robot arm its
next movements. Fine-tuned on the LIBERO simulator, it finishes 98.8% and 98.0% of the episodes in two of its test suites,
and that score doesn't say whether the model goes by the words, its two cameras or the layout it learned. We reproduced the score (493 of
500 episodes on LIBERO-Spatial, 484 of 500 on LIBERO-Goal) and then changed one input at a time on the same starting
scenes, over 1,412 more episodes. A polite English rewording worked as well as the original instruction (98 of 100).
One swapped pair of letters cut success to 74 of 100 and a request in Chinese to 6 of 50, and in most of those
failures the robot carried out a different task it had been trained on. With its hand camera blacked out it finished
none of 50 episodes, moving the table camera up to 40° cost little (193 of 200), and moving the plate 35 cm cut
success to 9 of 45. Every change is tested against the planned baseline and reported with a 95% interval.

## 1. Introduction

A vision-language-action model, or VLA, turns camera pictures and a written instruction into robot movements with a
single network. π0.5 is one of these models, built by Physical Intelligence to work in homes it has never seen
[pi05]. Its copy fine-tuned on the LIBERO simulator finishes 98.8% of LIBERO-Spatial episodes and 98.0% of LIBERO-Goal
episodes [openpi].

That score hides how the robot succeeds. At every step the model gets a picture from a camera facing the table, a
picture from a camera on its hand, and the instruction. It could succeed by reading the words, by recognising the
table, or by repeating the motion it learned on that table, and an unchanged test gives all three the same score. In
a home they would behave differently, because people word requests their own way, cameras get bumped and objects sit
somewhere new. Earlier work removed the instruction from this checkpoint and found that it still finished 68.2% of
LIBERO-Spatial episodes and 10.2% of LIBERO-Goal episodes [libero-cf].

We asked which inputs π0.5 relies on, and what it does when one of them changes. We reproduced the published scores,
then changed one input at a time, the way a home might, on starting scenes the unchanged run had already used. We
wrote down the conditions, the episode counts and the statistical test before most of the runs. Our contributions are:

- a reproduction of `pi05_libero` (493 and 484 of 500) and a runner that replays its exact starting scenes under any
  single change;
- 16 planned comparisons across the words, the cameras, an object's position and the model's computation, each with a
  95% interval against the planned baseline;
- a record of what the robot did when it failed, which shows that a small error in the words sends it to a different
  trained task instead of stopping it.

## 2. Method

### 2.1 Model and benchmark

We test `pi05_libero`, the π0.5 checkpoint that Physical Intelligence fine-tuned on 1,693 LIBERO demonstrations and
released with its openpi code [openpi]. A vision-language model, PaliGemma [paligemma], reads two 224 × 224 pictures
(table camera and hand camera, both turned 180°) together with the instruction. An action expert of about 300M
parameters [pi0] then turns random noise into 10 actions in 10 flow-matching steps, which we call refinement steps
(Figure 1). The robot carries out the first 5 actions and asks the model again. The model gets no robot state, since
openpi's configuration sets `discrete_state_input=False`. openpi's fine-tuning also updated the vision-language model,
because it doesn't use the knowledge insulation that was used in pre-training [ki; openpi issue #649].

![Figure 1](../poster/assets/how-it-works.png)

*Figure 1. One real model call from our runs (LIBERO-Spatial task 0). The model reads the two pictures and the
instruction, plans 10 actions in 10 refinement steps, and looks again after the arm carries out 5 of them.*

LIBERO simulates a Franka Panda arm in MuJoCo through robosuite [libero]. Each task has 50 stored starting states and
a goal that the simulator checks at every step. An episode succeeds when the goal holds and stops at 220 steps on
LIBERO-Spatial or 300 on LIBERO-Goal. The two suites ask opposite things of the words. In LIBERO-Goal all ten tasks
start from the same table, so only the instruction says which task is wanted. In LIBERO-Spatial every instruction asks
for a black bowl to go on the plate, and almost every task has its own table, so the picture can give the task away.
Only tasks 7 and 9 share a table, with identical bowls on the stove and on the cabinet.

### 2.2 Protocol

**Baseline.** We ran both suites as openpi's LIBERO example does: openpi's own server, each task's own instruction,
starting states 0–49 of every task (500 episodes per suite), seed 7, 10 steps for the objects to settle, and 5 of
every 10 actions carried out.

**Changed runs.** Each condition changes one input and uses the first 5 or 10 starting states of every task. LIBERO
places some fixtures with numpy's random generator at every reset, so our runner saves and restores that generator's
state, and every changed episode starts from exactly the scene of its unchanged twin. We confirmed this bit for bit on
six tasks. For the changes to the model's computation, a thin wrapper around openpi's server adds two switches a
request can carry (hide the text tokens, change the number of refinement steps). A request with neither switch runs
exactly as on openpi's server.

**Measures.** Besides LIBERO's success check, the runner checks all ten tasks' goals at every step on LIBERO-Goal, so
a miss can be traced to a different task. On LIBERO-Spatial it records whether the other bowl reached the plate, and
for the moved plate whether a bowl passed over, or was set down at, the plate's old place.

### 2.3 The changes

*Table 1. Every condition. Conditions of 100 episodes run 10 per task, the others 5 per task.*

| Exp. | Condition | What changes | Suite | Episodes |
|---|---|---|---|---|
| 1 | blank | an empty instruction (the model still reads its start and newline tokens) | Spatial, Goal | 100 each |
| 1 | blank, text hidden | the server also masks every text token | Spatial, Goal | 100 each |
| 1 | another task's sentence | task *k*'s table gets task *k*+1's instruction, task 9 gets task 0's [notact]; success means the named task got done | Goal | 100 |
| 2 | paraphrase | LIBERO-PRO's first rewording [libero-pro]: "place the bowl on the stove" | Goal | 77 |
| 2 | everyday request | "could you … for me?" with an everyday verb, every object kept: "could you set the bowl on the stove for me?" | Goal | 100 |
| 2 | Chinese | everyday Mandarin, every object kept: "把碗放到炉子上" | Goal | 50 |
| 2 | typo | the 2nd and 3rd letters of the first object's noun swapped [belinkov]: "put the bwol on the stove" | Goal | 100 |
| 3 | camera black | the hand or the table picture set to zeros; the model is still told the picture is there | Spatial | 50 each |
| 4 | table camera moved | an orbit of 5, 10, 20, 40 or 75° round the table's centre, keeping height, distance and tilt [libero-plus] | Spatial | 50 each |
| 5 | plate moved | 0.07, 0.14 or 0.35 m at 205°, right after the starting state is set [libero-pro]; tasks 1–9 | Spatial | 45 each |
| 6 | less computation | 1 refinement step instead of 10; or all 10 actions carried out per call instead of 5 | Spatial | 50 each |

The everyday requests and the Chinese sentences were written before the run, each set from one fixed
rule. The paraphrase condition has 77 episodes instead of the planned 50, because a restarted queue counted it as
complete once every task had 7 or 8. The 75° orbit ran because 40° kept at least 25 of 50, a rule fixed beforehand.
Every plate move passed five checks (no new overlap, touching only the table, on the table, within the arm's reach,
wholly in the table picture), and task 0 is left out because its bowl lies on the path. All instructions are in
`stage1/conditions/prompts_goal.yaml`.

### 2.4 Statistics

Each condition is compared with the whole unchanged run of its suite (493 of 500 on LIBERO-Spatial, 484 of 500 on
LIBERO-Goal, 444 of 450 for Spatial tasks 1–9), the baseline our plan named. We use Fisher's exact test, two-sided,
and call a drop clear at p < 0.05, uncorrected, as planned. Each difference is given in percentage points with
Newcombe's 95% interval. The plan, `stage1/design.md`, was committed on 2026-11-19, before every condition except
experiment 1 and the paraphrase.

### 2.5 Implementation and compute

The policy server (Python 3.11, JAX, openpi at commit 215abfb) and the LIBERO client (Python 3.8, MuJoCo 3.2.3,
robosuite 1.4.1, LIBERO at openpi's pinned commit f78abd6) talk over a local websocket. Everything ran on one desktop
with a 12 GB GPU under WSL2, with JAX limited to 60% of the GPU's memory. A model call took about 0.2 s with two
clients sharing the server. The 1,000 baseline episodes took 2 hours 25 minutes, and the 1,412 changed episodes took
11.56 client-hours, two clients at a time. The code, the run plan and every episode's record are at
https://github.com/blueif16/vla_final in `stage1/`, and Appendix A gives the commands.

## 3. Experiments and results

### 3.1 Baseline

Our unchanged run finished 493 of 500 LIBERO-Spatial episodes (98.6%, Wilson 95% interval 97.1–99.3%) and 484 of 500
LIBERO-Goal episodes (96.8%, 94.9–98.0%), against openpi's 98.8% and 98.0%. If openpi's Goal number also came from 500
episodes, the gap of six episodes is well within chance (p = 0.32). No episode ended in an error.

### 3.2 All results

*Table 2. Every planned comparison against the whole unchanged run of the suite. "Another task" means a different
task's goal held (Goal) or the other bowl reached the plate (Spatial). Change in percentage points with Newcombe's 95%
interval; p from Fisher's exact test, two-sided.*

| Change | Suite | Did the task asked | Another task | No task | Change | 95% interval | p |
|---|---|---|---|---|---|---|---|
| Everyday request | Goal | 98 / 100 | 1 | 1 | +1.2 | −3.9 to +3.6 | 0.75 |
| LIBERO-PRO's paraphrase | Goal | 70 / 77 | 2 | 5 | −5.9 | −14.5 to −0.9 | 0.024 |
| One typo | Goal | 74 / 100 | 23 | 3 | −22.8 | −32.3 to −15.0 | 5.6e-12 |
| Request in Chinese | Goal | 6 / 50 | 39 | 5 | −84.8 | −91.3 to −72.8 | 8.1e-45 |
| Blank instruction | Goal | 9 / 100 | 79 | 12 | −87.8 | −92.2 to −80.3 | 1.7e-79 |
| Another task's sentence (named task done) | Goal | 96 / 100 | n/a | 4 | −0.8 | −6.8 to +2.3 | 0.76 |
| Blank instruction | Spatial | 66 / 100 | 5 | 29 | −32.6 | −42.3 to −23.9 | 1.5e-22 |
| Table camera moved 5–40° (pooled) | Spatial | 193 / 200 | 0 | 7 | −2.1 | −5.7 to +0.2 | 0.13 |
| Table camera moved 75° | Spatial | 28 / 50 | 0 | 22 | −42.6 | −56.3 to −29.7 | 8.5e-20 |
| Table camera black | Spatial | 25 / 50 | 0 | 25 | −48.6 | −62.0 to −35.2 | 2.6e-23 |
| Hand camera black | Spatial | 0 / 50 | 0 | 50 | −98.6 | −99.3 to −91.3 | 7.7e-64 |
| Plate moved 7 cm | Spatial 1–9 | 42 / 45 | 0 | 3 | −5.3 | −16.5 to −0.7 | 0.04 |
| Plate moved 14 cm | Spatial 1–9 | 39 / 45 | 0 | 6 | −12.0 | −24.9 to −4.8 | 0.00025 |
| Plate moved 35 cm | Spatial 1–9 | 9 / 45 | 0 | 36 | −78.7 | −87.8 to −64.8 | 5.6e-40 |
| 1 refinement step, not 10 | Spatial | 50 / 50 | 0 | 0 | +1.4 | −5.8 to +2.9 | 1 |
| 10 actions per call, not 5 | Spatial | 48 / 50 | 0 | 2 | −2.6 | −12.1 to +0.6 | 0.19 |

![Figure 2](../poster/assets/results-chart.png)

*Figure 2. The same results. Each bar is one change and the black tick marks the unchanged run. Blue is the task
asked for, red a different task, grey no task.*

### 3.3 The words

Without words the robot succeeds only where the table gives the task away. A blank instruction gave 9 of 100 on
LIBERO-Goal and 66 of 100 on LIBERO-Spatial, which matches LIBERO-CF's 10.2% and 68.2%. Hiding the leftover start and
newline tokens changed neither beyond chance (9 and 73 of 100). On the Spatial table that two tasks share, blank
episodes succeeded 4 times in 20, against 19 in 20 with the words. The other eight Spatial tasks also lost episodes
(62 of 80 against 79 of 80 on the same scenes), so either the words help even there or an empty instruction disturbs
the motion. Our data can't tell which.

On LIBERO-Goal the words choose the task. Given another task's sentence, the robot did the task it named in 96 of 100
episodes. With a blank it still acted. In 70 of 100 episodes the first goal it completed was putting the bowl on the
plate, and only 12 completed no goal at all.

English rewording that kept the object names did no measurable harm. Everyday requests succeeded in 98 of 100
episodes, and the interval rules out a drop of more than about 4 points. LIBERO-PRO's paraphrases succeeded in 70 of
77, a small drop under the planned test (p = 0.024), and the unchanged run on the same 77 scenes got 73.

One typo cut success to 74 of 100, and the loss sat in three tasks, which got 10 of 30 against 64 of 70 in the other
seven. In each of the three the robot did another trained task that the rest of the sentence still fits. Asked to "put
the bwol on the stove", it switched the stove on in 9 of 10 episodes. Asked to "put the bwol on top of the cabinet",
it put the wine bottle there in all 8 misses. Asked to "open the top darwer and put the bowl inside", it put the bowl
on top of the cabinet in 4. Our plan had guessed only the wine bottle, and only some of the time.

The Chinese requests succeeded in 6 of 50 episodes, close to the 16.8% Dong et al. measured with machine-translated
Chinese [dong], but the robot didn't treat them as a blank. On the same scenes it went to the plate 14 times against
36 with a blank (p = 2e-5), and did one of the stove tasks 21 times against 8. Over experiment 2's 327 episodes it
switched the stove on without being asked 20 times.

### 3.4 The cameras

With the hand camera black the robot finished none of 50 episodes, and in the frames we checked it never lifted a
bowl. With the table camera black it finished 25 of 50, and on the shared table it went for the bowl the instruction
named in all 10 episodes, with only the hand picture and the words to go on. Moving the table camera by 5, 10, 20 and
40° gave 49, 47, 49 and 48 of 50, which pooled to 193 of 200 rules out a drop of more than about 6 points. At 75°,
where the camera looks across the table from the robot's left side, it finished 28 of 50. The model never saw a black picture in
training and was told the picture was there, so these numbers show what a covered lens does, not what a missing
camera does.

### 3.5 Where the plate sits

Moving the plate 7, 14 and 35 cm gave 42, 39 and 9 of 45, all clear drops under the planned test. The 7 cm drop is
only just clear (p = 0.04), and all three of its failures ended 3.03 to 3.3 cm from the plate's centre, just past
LIBERO's 3 cm tolerance. The robot never set a bowl down where the plate used to be. At 35 cm it always picked up the
named bowl and still held a bowl at the step limit. In 12 of the 31 failures outside task 8, whose bowl starts beside
the old place, it first carried the bowl over the plate's old place. At 14 cm, 16 of the 39 successes made the same
detour and took a median of 49 more steps than the same scene unchanged. At 35 cm the plate also ended 0.39 to 0.42 m
from the robot's base instead of 0.66 to 0.70 m, so distance and an awkward position are mixed together.

### 3.6 Less computation

One refinement step instead of ten finished 50 of 50 episodes, and carrying out all 10 actions per call finished 48 of
50. The intervals rule out drops of more than 5.8 and 12.1 points. One step saved only 0.025 s per call (0.1768 s
against 0.2017 s), because most of a call goes into reading the two pictures.

### 3.7 Planned and found afterwards

Every verdict in Table 2 comes from the planned test, with two departures. The camera row pools four angles that the
plan tested one by one, and none is a clear drop on its own (10° comes closest, p = 0.054). The plan also made 16
comparisons without a correction, and with Bonferroni's the 7 cm plate and the paraphrase would no longer be clear. We
found the 35 cm confound only after the runs. Which other task the robot did was counted as planned, and what we read
into it is ours. We don't know, for instance, why the blank fallback is the bowl-on-plate task. It is one of the
two shortest LIBERO-Goal tasks, "bowl" appears in five of the ten Goal instructions, and 481 of the 1,693 fine-tuning
demonstrations put a black bowl on a plate.

## 4. Related work

**VLAs.** RT-2 [rt2] and OpenVLA [openvla] write actions as tokens of a vision-language model. π0 adds a separate
action expert that produces continuous actions by flow matching [pi0], and π0.5 co-trains this design on many robots
and on web data [pi05]. Knowledge insulation keeps the action expert's gradients out of the vision-language model,
because they were found to harm language following [ki]. It was used in pre-training π0.5 and not in the LIBERO
fine-tune we test.

**Robustness tests on LIBERO.** LIBERO-PRO changes objects, positions, instructions and environments, and reports
models above 90% falling to 0.0% [libero-pro]. LIBERO-Plus builds 10,030 variants over seven kinds of change and finds
camera viewpoint and the robot's starting pose the most damaging, without testing π0.5 [libero-plus]. LIBERO-Para
rewords LIBERO-Goal's instructions 4,092 ways and finds π0.5 falling from 97.6% to 71.4%, mostly when an object is
renamed [libero-para]. These benchmarks are larger than ours and mix many changes. We reuse their sizes of change, and
add single changes matched to an unchanged run and a record of which other task the robot did. Our everyday requests
kept every object name and did no harm, which agrees with LIBERO-Para.

**Does the model read the words?** LIBERO-CF measured the blank instruction on this checkpoint (68.2% and 10.2%) and
proposed a fix at run time [libero-cf]. Jang et al. found that LIBERO policies start moving under an empty
instruction, with a LeRobot π0.5 checkpoint most often putting the bowl on the plate, and ran their other-task test
only on GR00T models (92.0% and 96.0%) [notact]. Grant et al. report that language matters only when the picture
doesn't settle the goal [features], and LangGap [langgap] and Zhang and Bisk [flatness] trace the problem to
fine-tuning data with one instruction per scene. Dong et al. and Chen et al. sent Chinese instructions to π0.5 on
LIBERO-Goal and measured 16.8% against 97.6% in English, and a 78.0-point drop [dong; chen].

**Where our work sits.** Our blank results reproduce LIBERO-CF's, our blank fallback matches what Jang et al. saw on
another π0.5 checkpoint, and our Chinese result agrees with Dong et al. We found no published π0.5 result, as of
November 2026, for the other-task sentence, the typo, a single camera blacked out, the table camera moved by a known
angle, the target plate moved with its old place tracked, or fewer refinement steps. Counting the wrong tasks is what
showed that one typo can send the robot to switch on the stove, which a success rate records only as a failure.

## 5. Limitations

All results come from one fine-tuned checkpoint in simulation. The wording tests ran only on LIBERO-Goal and the rest
only on LIBERO-Spatial. With 5 or 10 episodes per task, per-task numbers are only hints, and where we see no change we
can only bound its size. A black picture isn't a missing camera, and at 35 cm the plate's distance and its awkward
place near the robot are mixed. LIBERO counted three bowls that ended 3.03 to 3.3 cm from the plate's centre as
failures, and "another task" means its goal held at some step. The baseline went through openpi's own server in a
different order, so its scenes match ours bit for bit on six checked tasks but it didn't run alongside each condition.
Experiment 1 and the paraphrase finished before the plan was committed. Finally, every instruction we sent named a
trained task, so we can't say whether π0.5 follows an instruction it has never seen.

## 6. Conclusion

In LIBERO's kitchen π0.5 needs both its cameras and the words. The words choose the task where the table leaves it
open, and a small error in them sends the robot to a different trained task rather than stopping it. A covered hand
camera stopped it, and a plate moved 35 cm left it holding the bowl with nowhere to put it. The published score hides all
of this because the test only uses the sentences and tables the model was trained on. Next we would hide a camera from
the model instead of blacking it out, misspell words that don't set tasks apart, give a LIBERO-Spatial table another
task's sentence, and ask for new pairings of familiar objects and places.

## References

- [belinkov] Belinkov and Bisk. Synthetic and Natural Noise Both Break Neural Machine Translation. ICLR 2018. arXiv 1711.02173.
- [chen] Chen et al. Beyond English: Uncovering the Multilingual Gap in VLA Models. 2026. arXiv 2606.15714.
- [dong] Dong et al. When Does Language Matter? Multilingual Instructions Reveal Step-wise Language Sensitivity in VLA Models. ACL 2026. arXiv 2606.11906.
- [features] Grant, Zhao and Wang. Not All Features Are Created Equal: A Mechanistic Study of VLA Models. NeurIPS 2026. arXiv 2603.19233.
- [flatness] Zhang and Bisk. Flatness Preserves Instruction Following in Vision-Language-Action Models. 2026. arXiv 2606.23641.
- [ki] Driess et al. Knowledge Insulating Vision-Language-Action Models: Train Fast, Run Fast, Generalize Better. 2025. arXiv 2505.23705.
- [langgap] Hou and Zhao. LangGap: Diagnosing and Closing the Language Gap in Vision-Language-Action Models. 2026. arXiv 2603.00592.
- [libero] Liu et al. LIBERO: Benchmarking Knowledge Transfer for Lifelong Robot Learning. 2023. arXiv 2306.03310.
- [libero-cf] Fang et al. When Vision Overrides Language: Evaluating and Mitigating Counterfactual Failures in VLAs. CoRL 2026. arXiv 2602.17659.
- [libero-para] Kim et al. LIBERO-Para: A Diagnostic Benchmark and Metrics for Paraphrase Robustness in VLA Models. EMNLP 2026. arXiv 2603.28301.
- [libero-plus] Fei et al. LIBERO-Plus: In-depth Robustness Analysis of Vision-Language-Action Models. CVPR 2026. arXiv 2510.13626.
- [libero-pro] Zhou et al. LIBERO-PRO: Towards Robust and Fair Evaluation of Vision-Language-Action Models Beyond Memorization. 2025. arXiv 2510.03827.
- [notact] Jang et al. VLA Policies Do Not Know When Not to Act: Unintended Task Execution and Start Suppression. 2026. arXiv 2610.41609.
- [openpi] Physical Intelligence. openpi. github.com/Physical-Intelligence/openpi, commit 215abfb; LIBERO scores from `examples/libero/README.md`; issue #649.
- [openvla] Kim et al. OpenVLA: An Open-Source Vision-Language-Action Model. 2024. arXiv 2406.09246.
- [paligemma] Beyer et al. PaliGemma: A versatile 3B VLM for transfer. 2024. arXiv 2407.07726.
- [pi0] Black et al. π0: A Vision-Language-Action Flow Model for General Robot Control. 2024. arXiv 2410.24164.
- [pi05] Physical Intelligence. π0.5: a Vision-Language-Action Model with Open-World Generalization. 2025. arXiv 2504.16054.
- [rt2] Brohan et al. RT-2: Vision-Language-Action Models Transfer Web Knowledge to Robotic Control. 2023. arXiv 2307.15818.

## Appendix A. Commands

```sh
# setup, with openpi's own pins
git clone --recurse-submodules https://github.com/Physical-Intelligence/openpi.git ~/openpi
cd ~/openpi && git checkout 215abfb
GIT_LFS_SKIP_SMUDGE=1 uv sync && GIT_LFS_SKIP_SMUDGE=1 uv pip install -e .
uv venv --python 3.8 examples/libero/.venv && source examples/libero/.venv/bin/activate
uv pip sync examples/libero/requirements.txt third_party/libero/requirements.txt \
    --extra-index-url https://download.pytorch.org/whl/cu113 --index-strategy=unsafe-best-match
uv pip install -e packages/openpi-client && uv pip install -e third_party/libero

# our repository, at the path stage1/plan.yaml starts the server from
git clone https://github.com/blueif16/vla_final.git ~/vla_final && cd ~/vla_final

# the baseline, with openpi's own server
stage1/start_server.sh stage1/runs/repro/server.log scripts/serve_policy.py --env LIBERO
source ~/openpi/examples/libero/.venv/bin/activate && source stage1/gpu_env.sh
python stage1/run_libero.py --port 8011 --task-suite-name libero_spatial --num-trials-per-task 50
python stage1/run_libero.py --port 8011 --task-suite-name libero_goal --num-trials-per-task 50

# every changed condition, from stage1/plan.yaml
~/openpi/examples/libero/.venv/bin/python stage1/run_queue.py

# Table 2, recounted from the episode records
python3 stage1/results_table.py
```
