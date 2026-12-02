# Stage 1 results: what π0.5 goes by in the LIBERO kitchen

## The question

When π0.5 does a kitchen task, what is it going by? It might read the words we give it, look at what its two cameras
show, or repeat the layout it learned in training. We changed one of these at a time, the way a real home might change
it, and counted how often the robot still finished the job.

The robot is `pi05_libero`, which is π0.5 fine-tuned on LIBERO by Physical Intelligence. At every step it gets two
pictures, one from a camera facing the table and one from a camera on its hand, together with the sentence. We used two
LIBERO suites. In LIBERO-Spatial almost every task starts from its own table, so the picture alone can give the task
away. In LIBERO-Goal all ten tasks start from the same table, and only the sentence says which job is wanted.

Before changing anything we ran the model as published. It finished 493 of 500 Spatial episodes and 484 of 500 Goal
episodes, and openpi reports 98.8% and 98.0% for the same model, so our setup behaves like theirs. Every result below is
set next to these normal runs on the same starting scenes.

## The short answer

π0.5 goes by the picture first. On most Spatial tables it does its task with no words at all, and with its hand camera
covered it can't finish anything. It reads the words when the picture leaves the task open, as on Goal's shared table.
There it follows a request phrased many different ways in English, but almost nothing in Chinese. With no usable words
it falls back on the move it practised most.

## Results

| # | What we changed | Suite | Finished the task | Normal run, same scenes |
|---|---|---|---|---|
| 1 | blank instruction | Spatial | 66 of 100 | 98 of 100 |
| 1 | blank, and the text hidden from the model | Spatial | 73 of 100 | 98 of 100 |
| 1 | blank instruction | Goal | 9 of 100 | 96 of 100 |
| 1 | blank, and the text hidden from the model | Goal | 9 of 100 | 96 of 100 |
| 1 | another task's sentence | Goal | 0 of 100 (did the task the sentence named 96 times) | 96 of 100 |
| 2 | LIBERO-PRO's paraphrase ("place the bowl on the stove") | Goal | 70 of 77 | 73 of 77 |
| 2 | a natural request ("could you set the bowl on the stove for me?") | Goal | 98 of 100 | 96 of 100 |
| 2 | the same request in Chinese ("把碗放到炉子上") | Goal | 6 of 50 | 48 of 50 |
| 3 | hand camera black | Spatial | 0 of 50 | 49 of 50 |

Chance alone can move these counts by a few episodes. With 100 Goal episodes a drop is clear (Fisher's exact test, p <
0.05) from about 92 of 100 down, and with 50 Spatial episodes from about 46 of 50 down.

## The words

On Spatial, erasing the sentence cost about a third of the successes, because most tables still gave the task away. The
two tasks that share a table are the exception. Without words they succeeded 4 times in 20, and with words 19 times in
20. On Goal, where every task starts from the same table, the robot finished its task only 9 times in 100. Hiding the
two leftover text tokens of an empty sentence changed nothing that chance can't explain. Both numbers match the 68.2%
and 10.2% that LIBERO-CF published for this model.

With no words on Goal, the robot didn't stand still. In 70 of 100 episodes it put the bowl on the plate, which is the
move it practised most: 481 of its 1,693 training demonstrations put a black bowl on a plate. When we gave it another
task's sentence, it did that other task 96 times in 100. So it does read the words when they name a job it knows.

In English, the wording hardly matters. Polite requests with everyday verbs worked 98 times in 100, and LIBERO-PRO's
paraphrases worked about as often as the original sentences (70 of 77 against 73 of 77, p = 0.53).

Chinese worked 6 times in 50, about as rarely as a blank sentence, but the robot didn't treat it as a blank. On the same
starting scenes, a blank sent it to the plate 36 times in 50 and Chinese only 14 times (p < 0.001). With Chinese it
spread its moves over putting the bowl on the stove, switching the stove on and putting the cream cheese in the bowl.
The foreign sentence pushed it off its habit without telling it which job we wanted.

## The hand camera

With the hand camera black, the robot finished none of its 50 Spatial episodes, and every one ran out its 220 steps. The
table picture and the sentence were untouched, and in the normal run the same scenes succeeded 49 times. The table view
alone isn't enough for this model. A black picture is something it never saw in training, so this tells us what happens
when a lens gets covered. A robot that is told a camera is missing might cope better.

## What this means for a robot in a home

On LIBERO, π0.5 acts on the picture and on habit, and the words decide only where the picture leaves a choice. Rewording
a request in English was safe. A request in another language sent it to the wrong job almost every time. With no clear
instruction it fell back on its most practised move, and in 7 of 200 blank Goal episodes that meant putting a bowl on
the stove and switching the stove on. A covered hand camera stopped it entirely.

## Records

Raw records for every episode are in `stage1/runs/<experiment>/<condition>/episodes.jsonl`, and the counts come from
`python3 stage1/summarise.py` on those files. The detailed write-ups are [repro.md](repro.md) and [exp1.md](exp1.md).
Published numbers: openpi's README (98.8 and 98.0) and LIBERO-CF Table I (68.2 and 10.2), both recorded in
`library/papers.yaml`.
