# Conditions: what we tell the robot instead of its own sentence

Every LIBERO task comes with one sentence, and π0.5 was fine-tuned on exactly those sentences. In experiments 1 and 2
we send something else in its place and watch what the robot does. `prompts_goal.yaml` holds every sentence we send on
LIBERO-Goal, task by task, with the rule that produced it. The rules and their sources are written out in that file's
header, and the numbers we compare with are also in [`library/papers.yaml`](../../library/papers.yaml).

Task numbers follow LIBERO's benchmark (0 is "open the middle drawer of the cabinet", 9 is "put the wine bottle on
the rack"). The Hugging Face dataset numbers the same tasks differently. The original sentence is the one openpi sends,
which LIBERO builds from each task's file name. The `(:language ...)` line inside the task file is worded differently
for five of the ten tasks, and we never send it.

All ten LIBERO-Goal tasks start from the same table, so the sentence is the only thing that tells the robot which job
is wanted. That's why the wording tests run on this suite.

## The conditions

| Key | What we send | Example (task 1, "put the bowl on the stove") | Where the rule comes from |
|---|---|---|---|
| blank | an empty string | "" | LIBERO-CF's test with the instruction removed (Fang et al. 2026) |
| other_task | the next task's own sentence; task 9 gets task 0's | "put the wine bottle on top of the cabinet" | Jang et al. 2026 |
| paraphrase | LIBERO-PRO's rewording, same objects | "place the bowl on the stove" | LIBERO-PRO (Zhou et al. 2025) |
| chinese | the same request in everyday Mandarin | "把碗放到炉子上" | written by us |
| typo | two letters swapped in the first object's name | "put the bwol on the stove" | Belinkov and Bisk 2018 |

**Blank.** LIBERO-CF ran the same checkpoint with the instruction removed and got 10.2% on LIBERO-Goal and 68.2% on
LIBERO-Spatial (Table I). Our runner sends an empty string. openpi still wraps that in a start token and a line break,
so the model reads two text tokens. LIBERO-CF's paper doesn't say how it removed the words, and its released code can
do it two ways: send an empty string as we do, or hide every text token so the model sees the two pictures and nothing
else. We don't know which one Table I used, so if our number differs from theirs, this is the first place to look.

**Another task's sentence.** On LIBERO-Goal any of the ten sentences can be done from any starting table. If the robot
follows the words, it should do the task the sentence names. If it goes by the table, it will do whatever it did
before. LIBERO-CF has no rule for this on LIBERO-Goal, so we use the one from Jang et al.: an episode that starts from
task *k*'s table gets task *k*+1's sentence, and task 9 wraps round to task 0. Their full rule cycles each task's
starting tables through all nine other sentences, and `other_task_rotation` holds that version too. Success here means
the named task got done, so the runner has to check every task's goal, and doing the table's own task counts
separately.

**Paraphrase.** A person rarely uses the training sentence word for word. We send LIBERO-PRO's rewording, which keeps
every object and changes the verb or the word order ("switch on the stove" for "turn on the stove"). We picked it over
LIBERO-Plus's rewrites. Two of LIBERO-Plus's three kinds of rewrite either add unrelated chatter or replace the object
names with descriptions, which changes more than the wording, and its files don't say which kind each sentence is.
Someone has also already run our checkpoint on LIBERO-PRO's exact sentences. In a GitHub issue, a user outside the
LIBERO-PRO team reports 96.1% on LIBERO-Goal with them, against 98.5% with the original sentences, over 1,000
episodes each. LIBERO-PRO's own leaderboard shows 0.97 for π0.5, but that issue
shows its loader never handed the reworded sentence to the robot, so the 0.97 was measured on the original sentences.

**Chinese.** Every sentence π0.5 saw while it was fine-tuned on LIBERO was English. We wrote each request the way
someone at home would say it in Mandarin, kept every object and every "middle", "top" and "front", and added nothing.
Two 2026 papers sent machine-translated Chinese to π0.5 on LIBERO-Goal. One reports 16.8% against 97.6% in English (Dong et al., Table 1),
and the other a drop of 78.0 points (Chen et al., Table 1). Neither released its sentences, so ours are worded
differently. A native speaker on the team should read the ten lines before the run.

**Typo.** We swap the second and third letters of the main noun in the first object the sentence names, so "drawer"
becomes "darwer", "bowl" becomes "bwol" and "bottle" becomes "btotle". It's the "swap" noise from Belinkov and Bisk,
who swap one pair of inner letters per word because people do that when they type fast. We swap one word only, and
always the same letters, so every episode gets the same typo. To the model this matters more than it looks. "drawer"
is one token, and "darwer" is two pieces it never saw in training.

## Sizes

With openpi's tokenizer, every sentence here is between 6 and 13 tokens long, including the start token and the line
break. The model has room for 200, so nothing gets cut off.

## Sources

All checked 2026-11-18.
- Fang et al. (2026), When Vision Overrides Language (LIBERO-CF), https://arxiv.org/abs/2602.17659, Table I;
  code https://github.com/yuffish/VLA-CF (commit 8280a50)
- Jang et al. (2026), VLA Policies Do Not Know When Not to Act, https://arxiv.org/abs/2610.41609, Tables IV, X and XI
- Zhou et al. (2025), LIBERO-PRO, https://arxiv.org/abs/2510.03827; paraphrases in `libero_ood/ood_language.yaml` of
  https://github.com/Zxy-MLlab/LIBERO-PRO and the `libero_goal_lan` files of
  https://huggingface.co/datasets/zhouxueyang/LIBERO-Pro; the measurement in issue #27 of that repository
  (2026-08-12)
- Fei et al. (2025), LIBERO-Plus, https://arxiv.org/abs/2510.13626, Appendix A.6 and Table 10
- Kim et al. (2026), LIBERO-Para, https://arxiv.org/abs/2603.28301, Table 2
- Dong et al. (2026), When Does Language Matter?, ACL 2026, https://arxiv.org/abs/2606.11906, Table 1
- Chen et al. (2026), Beyond English, https://arxiv.org/abs/2606.15714, Table 1
- Belinkov and Bisk (2018), Synthetic and Natural Noise Both Break Neural Machine Translation,
  https://arxiv.org/abs/1711.02173, Section 4.2.2
