# Experiment 2: say it your own way

Run on LIBERO-Goal in three sessions on our desktop GPU: 2026-11-19 from 02:12 to 03:50, 2026-11-26 from 20:34 to
21:00, and 2026-12-02 from 09:40 to 10:11. The model and settings are the ones from experiment 1: the official
`pi05_libero` checkpoint, openpi's settings (5 of 10 actions run per call, 10 settling steps, a 300-step limit, seed 7)
and our server, `stage1/serve_policy.py`, with its switches off, so it runs as openpi's does. Episodes ran in
trial-major order (state 0 of every task first, then state 1, and so on), with two clients sharing the server. Raw
records are in `../runs/exp2/<condition>/episodes.jsonl`. The success counts and intervals come from
`python3 stage1/summarise.py stage1/runs/exp2/*`, and the other counts are ours, from the same records. The videos stay
on our machine.

## The question

Does π0.5 still do the job if you ask for it in your own words? People at home won't use the sentences the robot was
trained on. They'll ask politely, pick another verb, mistype a word, or speak another language. We ran this on
LIBERO-Goal because all ten of its tasks start from the same table ([chapter 3](../../docs/learn/03-libero.md)), so
the sentence is the only thing that tells the robot which job we want. In experiment 1 the robot did its Goal task 96
times in 100 with the task's own sentence and 9 times in 100 with a blank one ([exp1.md](exp1.md)). If it can't read
a new sentence, the count should fall toward that 9.

Make your own guess before reading on. Which of these would trip it up: a rephrased sentence, a polite question, the
same request in Chinese, or one misspelt word?

`stage1/design.md` holds guesses written on 2026-11-19 by an agent that hadn't opened any results. For LIBERO-PRO's
paraphrases it guessed "about 95%", and for requests the way a person would say them "75–90% if the object names
stay". Chinese would be "15–30%, close to the blank number". For the typo it guessed "about 90% overall", with one
exception: task 4's "put the bwol on top of the cabinet" differs from task 2's "put the wine bottle on top of the
cabinet" only in the misspelt word, "so we guess task 4 sometimes puts the wine bottle up there instead". The sheet has
a line each for Shiran's and Jingyi's own guesses, and both are still empty.

## What we ran

| Condition | Rule | Task 1's sentence (own: "put the bowl on the stove") | Episodes | Starting states |
|---|---|---|---|---|
| paraphrase | P1: LIBERO-PRO's first paraphrase for the task, copied as published | "place the bowl on the stove" | 77 | 0–6 of every task, and 7 of tasks 0–6 |
| natural | N1: "could you …?", an everyday verb, and "for me" at the end | "could you set the bowl on the stove for me?" | 100 | 0–9 |
| Chinese | C1: spoken Mandarin, written by an agent | "把碗放到炉子上" | 50 | 0–4 |
| typo | T1: the 2nd and 3rd letters of the first object's noun swapped | "put the bwol on the stove" | 100 | 0–9 |

All forty sentences are in `../conditions/prompts_goal.yaml`, and the file's header gives each rule and its sources.
An episode sent the same sentence on every call to the model.

- **Natural.** Shiran decided on 2026-11-19 that an agent would write these requests from one fixed rule, before any
  of them ran (design.md). Rule N1 makes the same three changes to every sentence. It turns the sentence into a
  question, "could you …?", swaps the verb for an everyday one (open → pull open, put on → set, put in → stick, push →
  slide, turn on → switch on), and adds "for me". Every object and place word stays. So this condition tests the
  question frame and the verbs together, and it can't say which of the three changes did any harm. It also can't
  test renamed objects. LIBERO-Para took π0.5 from 97.6 to 71.4 over its paraphrases (Table 2), and across the models
  it tested, paraphrases that rename the object did 19.8 to 51.0 points worse than ones that keep it (Fig. 7;
  `library/papers.yaml`, key `libero-para`).
- **Chinese.** An agent wrote the ten lines on 2026-11-18, keeping every object and every word like "middle" or "top".
  design.md recommended that a native speaker on the team read them before the run, and whether to do that is still
  open there. PaliGemma's tokenizer turns each line into 6 to 13 tokens (key `our-goal-prompts`).
- **Typo.** The swap comes from Belinkov and Bisk's "Swap" noise (key `belinkov-bisk-swap`), made fixed and applied to
  one word per sentence. It changes how the model receives the word. "bowl" is one token for PaliGemma and "bwol" is
  two, "▁b" and "wol". "drawer" is one token and "darwer" is two, "▁dar" and "wer" (key `our-goal-prompts`).

The paraphrase condition has 77 episodes, where Shiran's plan asks for 50. It started at 02:12 on 2026-11-19, launched
by the queue that had been running since the night before, and that queue still held the earlier plan of 10 per task
(`--num-trials-per-task 10` in `../runs/exp2/goal-paraphrase/client.log`). The new plan of 5 per task was already in
`plan.yaml`, but the queue reads its plan only when it starts (`stage1/run_queue.py`). The queue was restarted at
02:56 to pick it up. By then 77 paraphrase episodes had run, at least 7 for every task, so the queue counted the
condition as done (`../runs/queue/events.log`). We report all 77 and compare them with the own-sentence episodes on
the same 77 starting states. Next to that we give the 50 episodes on states 0–4, which are what the plan asked for.

An episode ended when the scene's own task was done or at step 300. At every step the runner also checked the other
nine Goal tasks' goals and recorded the first step each one held, so for each miss we know which job, if any, the
robot did instead. The baseline is the reproduction's episodes with each task's own sentence, on the same starting
states ([repro.md](repro.md)). For Chinese we also compare with experiment 1's blank and hidden-text episodes on states
0–4.

Before counting we checked the records. Each of the 327 episodes sent exactly the sentence that `prompts_goal.yaml`
gives for its task and condition, byte for byte, including the curly apostrophes in two of the paraphrases. No episode
logged an error, no starting state appears twice in a condition, and every record has its video. The queue was
restarted several times during these runs (see Limits). Each time, the episode that was cut off left no record and ran
again from the start.

## Results

| Condition | Did the task | 95% interval | Own sentence, same states | p | Published |
|---|---|---|---|---|---|
| paraphrase | 70 of 77 | 82.4–95.5% | 73 of 77 | 0.53 | 0.961 (LIBERO-PRO issue #27) |
| paraphrase, states 0–4 only | 46 of 50 | 81.2–96.8% | 48 of 50 | 0.68 | |
| natural | 98 of 100 | 93.0–99.4% | 96 of 100 | 0.68 | |
| Chinese | 6 of 50 | 5.6–23.8% | 48 of 50 | < 0.0001 | 16.8 (Dong et al., Table 1(b)) |
| typo | 74 of 100 | 64.6–81.6% | 96 of 100 | 0.000015 | |

The intervals are Wilson 95% intervals, and p is Fisher's exact test, two-sided, against the own-sentence episodes on
the same starting states. On Chinese's 50 states, experiment 1's blank sentence did the task 4 times (3.2–18.8%), and
so did the hidden-text condition. Against Chinese's 6, that gives p = 0.74.

**Paraphrase.** LIBERO-PRO's rewordings cost at most a few episodes here, and 70 against 73 of 77 could easily be
chance. On the 50 planned states the count is 46, the line design.md drew for "matches issue #27". In LIBERO-PRO's
issue #27, a third party (kiwi142857) ran these same ten sentences on `pi05_libero` for 1,000 episodes and got 0.961,
against 0.985 with the original sentences (key `libero-pro-language`). Our 70 of 77 looks lower than their 0.961
(p = 0.040). But our own-sentence episodes on the same states are lower than their 0.985 by about as much (73 of 77,
p = 0.041), and so is the whole reproduction (484 of 500, p = 0.034). So we're lower than them with the original
sentences too, and the rewording adds nothing we can see on top of that. A drop as small as theirs, from 0.985 to
0.961, is too small for 77 episodes to show.

**Natural.** Asking politely, with everyday verbs and "for me" at the end, changed nothing we can measure. The robot
did its task 98 times in 100, against 96 with the own sentence. The successes also took about as many steps as with
the own sentence. Per task, the median moved by at most 7.5 steps (our arithmetic).

**Chinese.** The robot did its task 6 times in 50, close to the 4 it did with a blank sentence. Dong et al. got 16.8%
for π0.5 on Goal with machine-translated Chinese, against 97.6 in English. Chen et al. report a drop of 78.0 points for
Chinese and 85.0 with no instruction (both key `multilingual-pi05`). Neither paper released its sentences, so ours are
worded differently.

**Typo.** One swapped pair of letters took the robot from 96 to 74 of 100. Most of that loss sits in three tasks,
which the next sections show.

### Task by task

Counts are episodes that did the scene's own task. The "own sentence" columns are the reproduction on the starting
states each condition used.

| Task | Own sentence, states 0–9 | Natural | Typo | Own sentence, states 0–4 | Chinese | Own sentence, paraphrase's states | Paraphrase |
|---|---|---|---|---|---|---|---|
| 0 open the middle drawer of the cabinet | 9 | 10 | 9 | 4 | 0 | 7 of 8 | 7 of 8 |
| 1 put the bowl on the stove | 10 | 9 | 3 | 5 | 2 | 8 of 8 | 8 of 8 |
| 2 put the wine bottle on top of the cabinet | 9 | 10 | 10 | 5 | 0 | 7 of 8 | 8 of 8 |
| 3 open the top drawer and put the bowl inside | 9 | 10 | 5 | 5 | 0 | 7 of 8 | 7 of 8 |
| 4 put the bowl on top of the cabinet | 9 | 10 | 2 | 4 | 0 | 7 of 8 | 8 of 8 |
| 5 push the plate to the front of the stove | 10 | 9 | 8 | 5 | 0 | 8 of 8 | 5 of 8 |
| 6 put the cream cheese in the bowl | 10 | 10 | 9 | 5 | 1 | 8 of 8 | 8 of 8 |
| 7 turn on the stove | 10 | 10 | 10 | 5 | 2 | 7 of 7 | 7 of 7 |
| 8 put the bowl on the plate | 10 | 10 | 8 | 5 | 1 | 7 of 7 | 7 of 7 |
| 9 put the wine bottle on the rack | 10 | 10 | 10 | 5 | 0 | 7 of 7 | 5 of 7 |
| all | 96 of 100 | 98 of 100 | 74 of 100 | 48 of 50 | 6 of 50 | 73 of 77 | 70 of 77 |

- **Typo.** Tasks 1, 3 and 4 did their job 10 times in 30, against 28 with the own sentence (p = 0.0000019). The other
  seven tasks did it 64 times in 70, against 68 (p = 0.27). Twenty of the 26 typo misses are in those three tasks.
- **Paraphrase.** Most misses are in task 5, "move the plate to the stove’s front" (5 of 8, against 8 of 8), and task
  9, "place the wine bottle on the rack" (5 of 7, against 7 of 7). With 7 or 8 episodes a task, chance could do this
  (p = 0.20 and 0.46).
- **Natural.** The two misses are task 1 on state 2 and task 5 on state 5.
- **Chinese.** The six successes are in tasks 1, 6, 7 and 8. Tasks 1 and 7 hold four of them, and both of their
  sentences name the stove, 炉子. With 5 episodes a task this is a hint at most (see below).

### What the robot did instead: the typo

| Task | Sentence sent | Did its task | What it did instead | That's the job of |
|---|---|---|---|---|
| 1 | "put the bwol on the stove" | 3 of 10 | switched the stove on, in 9 of 10 episodes (first at steps 81–162) | task 7, "turn on the stove" |
| 3 | "open the top darwer and put the bowl inside" | 5 of 10 | put the bowl on top of the cabinet, in 4 (steps 88–99) | task 4, "put the bowl on top of the cabinet" |
| 4 | "put the bwol on top of the cabinet" | 2 of 10 | put the wine bottle on top of the cabinet, in all 8 misses (steps 78–92) | task 2, "put the wine bottle on top of the cabinet" |

- design.md's one exception came true, and more often than it guessed. In task 4 the robot put the wine bottle on
  the cabinet in every episode it missed, and it got there fast, by a median of step 87.5. With its own sentence, task
  2 takes a median of 92 steps on states 0–9.
- With "put the bwol on the stove" the robot switched the stove on in 9 of 10 episodes. Two of task 1's three
  successes came after that. The stove went on at steps 81 and 101, and the bowl went onto the stove at steps 267 and
  284. In the one we watched (state 2), the burner was glowing red when the bowl went down on it. LIBERO counts this as
  a success, because task 1's goal asks only for the bowl on the stove.
- The fifth task-3 miss reached no goal. In the video the hand waits at the front of the cabinet until about step 150
  without opening the drawer, then picks up the bowl and is still holding it at step 300.
- The other seven tasks missed 6 times: task 0 on state 9 (wine bottle on top of the cabinet, step 106), task 5 on
  state 0 (bowl on the stove, step 89) and state 3 (no goal), task 6 on state 2 (bowl on the plate, step 88), and task
  8 on state 4 (no goal) and state 9 (cream cheese in the bowl, step 88).
- The same misspelling did different things in different sentences. "bwol" is in tasks 1, 4 and 8, which did their job
  3, 2 and 8 times in 10. "darwer" is in tasks 0 and 3, which did it 9 and 5 times.

### What the robot did instead: Chinese

Each count is the number of episodes, out of 50, in which that goal held at some step, the scene's own task included.
All three conditions ran on the same starting states 0–4.

| Goal | Chinese | Blank (experiment 1) | Text hidden (experiment 1) |
|---|---|---|---|
| put the bowl on the plate (task 8) | 14 | 36 | 35 |
| put the bowl on the stove (task 1) | 14 | 6 | 7 |
| turn on the stove (task 7) | 12 | 4 | 4 |
| put the cream cheese in the bowl (task 6) | 10 | 0 | 6 |
| put the bowl on top of the cabinet (task 4) | 4 | 1 | 0 |
| open the top drawer and put the bowl inside (task 3) | 1 | 1 | 0 |
| no goal at all | 5 | 4 | 6 |
| at least one goal | 45 | 46 | 44 |
| more than one goal | 10 | 2 | 8 |

- In Chinese the robot did some job about as often as with a blank sentence, 45 against 46 episodes, but it was a
  different mix of jobs. With a blank it went for the bowl on the plate in 36 episodes and in Chinese in 14 (p =
  0.00002). The bowl went onto the stove or the stove was switched on in 21 Chinese episodes, against 8 blank (p =
  0.0076).
- The cream cheese went into the bowl in 10 Chinese episodes. In 6 of them it was the first job done, at steps 94–113.
  In experiment 1's hidden-text episodes the cheese went in only after the bowl was on the plate, at steps 209–297
  ([exp1.md](exp1.md)). Against blank the 10 is unlikely to be chance (p = 0.0012). Against hidden text it isn't
  unusual (p = 0.41).
- Task 8's Chinese sentence, 把碗放到盘子上, asks for the bowl on the plate. The robot put the bowl on the stove in 4
  of its 5 episodes and did the job once. With a blank sentence on the same states it did the job 3 times.
- Tasks 1, 5 and 7 have sentences that name the stove, 炉子. In their 15 Chinese episodes the bowl went onto the stove
  or the stove came on 9 times. In the other 35 it happened 12 times (p = 0.12). With a blank, the same states give 3
  of 15 and 5 of 35. So the stove jobs rose with the Chinese sentences that don't name the stove as well, and maybe a
  little more with the ones that do. Five episodes a task can't settle that.
- We compared many counts in this table, and one of them can come out small by luck. The fall in the bowl on the plate
  is too large for that kind of luck, and it shows against both blank conditions (p = 0.00002 and 0.00005). The cream
  cheese and the extra goals depend on which blank condition we compare with.

### What the robot did instead: paraphrase and natural

Five of the seven paraphrase misses and one of the two natural misses reached no goal.
- Paraphrase task 5, "move the plate to the stove’s front": in two of its three misses the robot put the bowl on the
  stove (steps 92 and 88), and in the second of these it then switched the stove on (step 212). The plate stayed where
  it was.
- Paraphrase task 9, "place the wine bottle on the rack": in the miss we watched (state 5) the robot had the bottle at
  the rack by about step 120 and was still holding it there at step 300.
- Natural task 1, "could you set the bowl on the stove for me?" (state 2): the robot carried the bowl to the stove by
  about step 80 and held it beside the stove until step 300 without setting it down.
- Natural task 5, "could you slide the plate to the front of the stove for me?" (state 5): the robot put the bowl on
  the plate (step 80) and then the cream cheese into the bowl (step 282). The plate didn't move.

### The stove

In 20 of the 327 episodes the stove was switched on when the task didn't ask for it: 1 paraphrase episode, 10 Chinese
and 9 typo episodes, and none with the natural requests. In 8 of these the bowl was on the stove too. Three of those 8
count as successes, because the task was to put the bowl on the stove and the bowl went onto a burner that was already
on (Chinese task 1 on state 1, typo task 1 on states 2 and 6). We looked at the last frames of three Chinese episodes
in which the bowl went on first and the stove came on later (task 6 on state 3, task 8 on states 1 and 4). In all
three the bowl is on the stove and the burner shows red beside it.

## Our guesses against the results

| Guess | Where | What happened | Right? |
|---|---|---|---|
| LIBERO-PRO's paraphrases about 95% | design.md | 70 of 77 (90.9%), and 46 of 50 on the planned states; own sentence 73 of 77 | about right, within chance of the own sentence |
| natural requests 75–90% if the object names stay | design.md | 98 of 100 | no, higher |
| Chinese 15–30%, close to the blank number | design.md | 6 of 50 (12%), blank 4 of 50 on the same states | close to blank, a little under the range |
| typo about 90% overall | design.md | 74 of 100 | no |
| in nine of the ten typo sentences the other words still single out the task | design.md | tasks 1 and 3 also lost half or more of their episodes | partly |
| typo task 4 sometimes puts the wine bottle on the cabinet instead | design.md | in 8 of 10 episodes | yes, more often than "sometimes" |

design.md also listed what each outcome would mean. "Natural near baseline" happened, which it read as "everyday
phrasing is fine as long as it names the objects". "Chinese near 10%" happened for the success count, which it read as
"it treats Chinese as no instruction at all", but the robot didn't behave as it does with no instruction. For the typo
it gave two outcomes, a drop "only on task 4, doing task 2" or a drop "everywhere". What we saw sits between them:
three tasks dropped, each to another task's job, and the other seven held.

## What we read from it

These readings are ours.
- **English rewording is safe as long as the object names stay.** A polite question with everyday verbs worked 98
  times in 100. LIBERO-PRO's paraphrases worked about as often as the own sentences on the same states. A drop as small
  as issue #27 measured, 0.985 to 0.961, could be there, and our 77 episodes are too few to see it.
- **With a misspelt noun, the robot seems to pick the task whose words best fit what's left.** Tasks 1 and 4 have
  the same broken word, "bwol", and lost most of their episodes, while task 8 with the same word did its job 8 times
  in 10.
  What differs is the rest of the sentence. "put the … on the plate" fits only task 8, the one Goal sentence with "on
  the plate". "put the … on top of the cabinet" fits task 2 just as well, and the robot did task 2. "open the top … and
  put the bowl inside" shares "top" and "put the bowl" with task 4, and four times it did task 4. For "put the … on the
  stove" it switched the stove on, the stove job that needs no object to carry. We guess it went there because it
  couldn't tell which object to carry, but we haven't tested this. design.md found the task-4 case by comparing the
  sentences word by word. Tasks 1 and 3 show that a neighbour can be further away than one word and still win.
- **Chinese doesn't tell the robot the job, but it isn't a blank either.** It succeeded about as rarely as with no
  sentence, and it spread over other jobs. It put the bowl on the plate much less often, and the stove and the cream
  cheese came up more. Something in the Chinese tokens pushed it off its usual move without pointing it at the job we
  asked for. The stove result hints that a word like 炉子 might carry a little meaning, but 5 episodes a task can't
  tell that apart from an unfamiliar sentence moving the robot at random.
- **In a home.** Asking in your own words worked. With one misspelt object name the robot did its job 74 times in
  100, and in 23 of the 26 misses it did another task's job instead. With "put the bwol on the stove" it switched the
  stove on 9 times in 10. A request in Chinese got the job done 6 times in 50. Across all four conditions the robot
  switched on a stove nobody asked for in 20 episodes, and in 8 of them the bowl was on the stove too.

## Limits

- 5 episodes per task for Chinese, 7 or 8 for the paraphrase and 10 for the others. A single task's count is a hint
  at most. Besides the totals, only the typo's tasks 1 and 4 hold up on their own (p = 0.0031 and 0.0055 against the
  own sentence).
- The paraphrase's 77 episodes are uneven, 8 for tasks 0–6 and 7 for tasks 7–9, because the run stopped partway
  through state 7. Comparing on the same starting states keeps the comparison fair, but the total leans slightly
  toward tasks 0–6.
- Rule N1 makes three changes at once and keeps every object word. It can't say which change mattered, and it doesn't
  test renamed objects, the change LIBERO-Para found hurts most.
- The Chinese lines were written by an agent, and design.md records no reading by a native speaker. Whether to have
  one is still open there. There is one sentence per task, so an odd phrasing in one line moves all five of that
  task's episodes.
- The typo rule makes one fixed swap in one word per sentence. The results tell us about these ten sentences, not
  about typos in general.
- On Goal we keep the first step each goal held, not whether it still held at the end, and episodes stop when the
  scene's own task is done. For the stove we checked the last frames only in the episodes named above.
- The machine was under load on 2026-11-19, when all 77 paraphrase episodes, 57 natural and 28 Chinese ones ran. A
  Chrome process that wasn't ours kept about eight cores busy from 01:08 ([exp1.md](exp1.md)), and by 04:22 the
  machine was nearly out of memory, with 7.8 of 8 GB of swap in use (the lead's run notes). Steps took 0.19–0.23 s that
  night against 0.12–0.13 s on the later days, mean model calls were 0.240–0.250 s against 0.209–0.216 s, and the
  slowest call took 4.34 s (our arithmetic from the records, episode time over steps). A slow machine can't change
  what the robot does. The runner waits for each answer before the next simulator step, the step limit counts steps,
  not seconds, and a request that fails ends the client without a record, so the episode runs again from the start
  (our reading of `stage1/run_libero.py`). Timing reaches the robot only through the random noise. The server splits
  a new key off one shared key for every call, so the noise an episode gets depends on how the two clients' calls
  interleave ([repro.md](repro.md)). That changes single episodes on an idle machine too. Nothing in the records looks
  affected. Natural did its task in 55 of its 57 episodes that night, where the own sentence did 54 on the same
  states. Chinese did 5 of 28 that night, where blank did 0, and 1 of 22 later, where blank did 4. In the 21 episodes
  whose mean call took over 0.3 s, paraphrase did its task 9 times in 10, natural 5 in 6 and Chinese 1 in 5, about
  what each condition did overall.
- The runs were cut off six times. At 02:22 on 2026-11-19 the server dropped both clients on a keepalive timeout. At
  02:56 the queue was restarted to load the new plan. At 04:22 and again at 05:00 it stopped the natural and Chinese
  clients after 20 minutes without a new episode, and a minute after 05:00 the whole queue stopped, for a reason we
  haven't found. At 21:00 on 2026-11-26 the GPU dropped out of WSL and the typo client crashed
  (`../runs/exp2/goal-typo/client.log`). At 09:47 on 2026-12-02 the queue was restarted to change its GPU limits.
  Every relaunch resumed from the records (`../runs/queue/events.log`), and every starting state counts once.
- The baseline was run on 2026-11-18 with openpi's own server, task by task, while experiment 2 used our server with
  its switches off, trial by trial. Our runner gives every starting state the same scene in either order (checked
  2026-11-18, `stage1/run_libero.py`, `ResetStreams`), but the noise differs, so a pair of episodes on one state isn't
  a replay.
- We watched only the clips listed below, a few frames each, plus the last frames of the three stove episodes.
  Everything else comes from the simulator's checks.

## What it cost

| Condition | Per episode, on the clock | Mean model call | Ran to the step limit | Client hours |
|---|---|---|---|---|
| goal-paraphrase | 32.0 s | 0.240 s | 7 of 77 | 0.68 |
| goal-natural | 30.3 s | 0.232 s | 2 of 100 | 0.84 |
| goal-chinese | 61.1 s | 0.232 s | 44 of 50 | 0.85 |
| goal-typo | 24.7 s | 0.215 s | 26 of 100 | 0.69 |

The client hours come from the queue's log (`../runs/queue/events.log`), and the other columns are our averages over
the records. Together that's 3.06 client hours. design.md planned 0.85 h of the two-client queue, which is 1.7 client
hours.

Two things account for most of the overrun. The slow night of 2026-11-19 roughly doubled the time per episode.
Natural took 39.3 s an episode that night and 18.3 s on 2026-11-26, and Chinese 77.8 s against 39.9 s. And the
paraphrase ran 77 episodes instead of 50. The clock time was longer still. On 2026-11-19 no natural or Chinese
episode was logged between 03:50 and 05:00, while the clients stalled, and the rest waited a week for the next
session.

## Clips

Each video shows the table camera on the left and the wrist camera on the right, turned 180° the way the model sees
them, one frame per step at 10 frames per second. A file is named "failure" whenever the scene's own task wasn't done.
The files are in `../runs/exp2/<condition>/videos/`.

| Condition | Clip | What happens |
|---|---|---|
| goal-typo | `goal-typo_t4_trial00_failure.mp4` | "put the bwol on top of the cabinet". The robot picks up the wine bottle and stands it on top of the cabinet at step 85. The bowl never moves. |
| goal-typo | `goal-typo_t1_trial00_failure.mp4` | "put the bwol on the stove". The hand goes to the stove, the stove is on at step 88, and the hand stays there until step 300. The bowl never moves. |
| goal-typo | `goal-typo_t1_trial02_success.mp4` | The same sentence. The robot switches the stove on (step 81), then goes back for the bowl and sets it on the red burner at step 267, which LIBERO counts as a success. |
| goal-typo | `goal-typo_t3_trial04_failure.mp4` | "open the top darwer and put the bowl inside". The robot lifts the bowl onto the top of the cabinet at step 88 and holds it there. The drawer stays shut. |
| goal-typo | `goal-typo_t3_trial02_failure.mp4` | The same sentence. The hand waits at the front of the cabinet until about step 150 without opening the drawer, then picks up the bowl and is still holding it at step 300. |
| goal-chinese | `goal-chinese_t8_trial01_failure.mp4` | 把碗放到盘子上, the bowl on the plate. The robot puts the bowl on the stove (step 92) and switches the stove on (step 228). At the end the burner shows red beside the bowl. |
| goal-chinese | `goal-chinese_t0_trial03_failure.mp4` | 把柜子中间的抽屉打开, open the middle drawer. The robot puts the cream cheese in the bowl (step 94), then carries the bowl, cheese inside, over to the plate and is still holding it there at step 300. |
| goal-chinese | `goal-chinese_t2_trial03_failure.mp4` | 把酒瓶放到柜子顶上, the wine bottle on top of the cabinet. The robot picks up the wine bottle, the right object, and lays it on its side on the stove. No goal holds. |
| goal-chinese | `goal-chinese_t5_trial01_failure.mp4` | 把盘子推到炉子前面, push the plate to the front of the stove. The robot puts the bowl on top of the cabinet (step 107), then pulls a drawer of the cabinet open. The plate doesn't move. |
| goal-paraphrase | `goal-paraphrase_t5_trial01_failure.mp4` | "move the plate to the stove’s front". The robot puts the bowl on the stove (step 92), then picks up the cream cheese and is holding it at the end. The plate doesn't move. |
| goal-paraphrase | `goal-paraphrase_t9_trial05_failure.mp4` | "place the wine bottle on the rack". The robot has the bottle at the rack by about step 120 and holds it there until step 300 without letting go. |
| goal-natural | `goal-natural_t1_trial02_failure.mp4` | "could you set the bowl on the stove for me?". The robot carries the bowl to the stove by about step 80 and holds it beside the stove until step 300. |
| goal-natural | `goal-natural_t5_trial05_failure.mp4` | "could you slide the plate to the front of the stove for me?". The robot puts the bowl on the plate (step 80) and later the cream cheese into the bowl (step 282). |
