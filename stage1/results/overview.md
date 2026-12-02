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

π0.5 goes mostly by its hand camera. With that camera covered it finished nothing, while the table camera could be
blacked out and it still finished half its tasks, or swung 40° round the table with no clear loss. It reads the words
when the picture leaves the task open. It follows a request reworded in English, but a misspelled object word or a
Chinese sentence sends it to some other job. With no words it falls back on the move it practised most. It also leans on
where things usually are. When we moved the plate far away, it often carried the bowl over the plate's usual spot, kept
holding it and never found the plate.

## All results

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
| 2 | one typo ("put the bwol on the stove") | Goal | 74 of 100 | 96 of 100 |
| 3 | hand camera black | Spatial | 0 of 50 | 49 of 50 |
| 3 | table camera black | Spatial | 25 of 50 | 49 of 50 |
| 4 | table camera moved 5° round the table | Spatial | 49 of 50 | 49 of 50 |
| 4 | table camera moved 10° | Spatial | 47 of 50 | 49 of 50 |
| 4 | table camera moved 20° | Spatial | 49 of 50 | 49 of 50 |
| 4 | table camera moved 40° | Spatial | 48 of 50 | 49 of 50 |
| 4 | table camera moved 75° | Spatial | 28 of 50 | 49 of 50 |
| 5 | plate moved 7 cm | Spatial, tasks 1–9 | 42 of 45 | 44 of 45 |
| 5 | plate moved 14 cm | Spatial, tasks 1–9 | 39 of 45 | 44 of 45 |
| 5 | plate moved 35 cm | Spatial, tasks 1–9 | 9 of 45 | 44 of 45 |
| 6 | 1 refinement step instead of 10 | Spatial | 50 of 50 | 49 of 50 |
| 6 | all 10 actions of a chunk run before it looks again, instead of 5 | Spatial | 48 of 50 | 49 of 50 |

Chance alone moves these counts by a few episodes. Against the normal run on the same scenes, a drop is clear (Fisher's
exact test, p < 0.05) at 87 of 100 or below on Goal, 42 of 50 or below on Spatial, and 37 of 45 or below for the plate.

## The words (experiments 1 and 2)

On Spatial, erasing the sentence cost about a third of the successes, because most tables still gave the task away. The
two tasks that share a table are the exception. Without words they succeeded 4 times in 20, and with words 19 times in
20. On Goal, where every task starts from the same table, the robot finished its task only 9 times in 100. Hiding the
two leftover text tokens of an empty sentence changed nothing that chance can't explain. Both numbers match the 68.2%
and 10.2% that LIBERO-CF published for this model.

With no words on Goal, the robot didn't stand still. In 70 of 100 episodes it put the bowl on the plate, which is the
move it practised most: 481 of its 1,693 training demonstrations put a black bowl on a plate. When we gave it another
task's sentence, it did that other task 96 times in 100. So it does read the words when they name a job it knows.

Rewording a request in English did no harm. Polite requests with everyday verbs worked 98 times in 100, and LIBERO-PRO's
paraphrases worked about as often as the original sentences (70 of 77 against 73 of 77).

A typo did harm, but only where it hit the word that sets the task apart. In seven tasks the misspelled sentences still
worked 64 times in 70. In the other three they worked 10 times in 30, and in each the robot did a different job that the
rest of the sentence still fits. Asked to "put the bwol on top of the cabinet", it put the wine bottle there in all 8 of
its misses. Asked to "put the bwol on the stove", it switched the stove on in 9 of 10 episodes. Asked to "open the top
darwer and put the bowl inside", it put the bowl on top of the cabinet in 4 of its 5 misses.

Chinese worked 6 times in 50, about as rarely as a blank sentence, but the robot didn't treat it as a blank. On the same
starting scenes, a blank sent it to the plate 36 times in 50 and Chinese only 14 times. With Chinese it ended up doing
one of the stove jobs far more often, in 21 of 50 episodes against 8 of 50 with a blank. The
foreign sentence pushed the robot off its habit without telling it which job we wanted.

## The cameras (experiments 3 and 4)

With the hand camera black, the robot finished none of its 50 Spatial episodes. The arm kept moving for the whole
episode, and in the videos it never lifted a bowl. With the table camera black, it still finished 25 of 50. On the one table that two
tasks share, it still went for the bowl the sentence named, with only the hand camera and the words to go on.

Moving the table camera round the table taught the same thing. At 5, 10, 20 and 40° the robot finished 193 of 200
episodes, about as many as with the camera in place, and its successes took no more steps. Only at 75°, where the camera looks
across the table from the robot's side, did it drop to 28 of 50. In most of those failures it lifted the right bowl and
then held it at the plate's edge or carried it past. A published benchmark, LIBERO-Plus, saw much larger drops from
camera changes in other models (π0 fell from 94.2% to 15.8%). Their tests mix many kinds of camera change and don't
include π0.5, so the two can't be compared directly. Our reading is that a robot which watches the task through its own
hand doesn't care much where the other camera stands.

A black picture is something this model never saw in its LIBERO training, as far as we can tell, and the model was not
told the picture was empty. So these results show what happens when a lens gets covered. A robot told that a camera is
missing might do better.

## The layout it remembers (experiment 5)

Before each episode began, we slid the plate 7, 14 or 35 cm in one direction, the distances LIBERO-PRO uses. At 7 cm the
robot finished 42 of 45, and at 14 cm 39 of 45, neither a clear change. At 35 cm it finished only 9.

The robot never put the bowl down where the plate used to be, in any of the 135 episodes. In all 36 failures at 35 cm it
picked up the right bowl and was still holding it when the episode ran out. In 17 of them it carried the bowl over the
plate's old spot, at about the moment it would normally let go, and then kept holding it. At 14 cm, 16 of the 39
successes also passed over the old spot first and then went on to the plate, taking a median of 49 steps longer. Our
reading is that the robot heads for the place where the plate usually is, then checks with its cameras before letting
go. When the plate is far from that place, it doesn't find it.

## Thinking less (experiment 6)

π0.5 normally refines each set of actions in 10 steps and looks again after running 5 of the 10 actions it plans. With a
single refinement step it finished 50 of 50, and running all 10 actions before looking again gave 48 of 50. Neither is a
change, and the successes took the same number of steps. One refinement step saved only about 0.025 s per model call
(0.1768 s against 0.2017 s), because most of each call goes into reading the two pictures.

## What this means for a robot in a home

On LIBERO, π0.5 does its work through the camera on its hand, and the words decide the job only where the picture leaves
a choice. That makes some changes harmless that sound dangerous. Rewording a request, moving the table camera by 40° or
giving the model less time to think cost it nothing we could measure. Other changes that sound small sent it to the wrong job. One
misspelled word or a request in Chinese did that, and with no clear instruction it fell back on its most practised move.
Covering the hand camera stopped it entirely, and a plate moved 35 cm left it holding the bowl with nowhere to put it.
In 7 of 200 blank Goal episodes it put a bowl on the stove and switched the stove on, and in 20 of the 327
episodes with a changed sentence it switched the stove on without being asked.

## Records

Raw records for every episode are in `stage1/runs/<experiment>/<condition>/episodes.jsonl`, and the counts come from
`python3 stage1/summarise.py` on those files. Each experiment has its own write-up with the checks, the task-by-task
numbers and the videos: [repro.md](repro.md), [exp1.md](exp1.md), [exp2.md](exp2.md), [exp3.md](exp3.md),
[exp4.md](exp4.md), [exp5.md](exp5.md) and [exp6.md](exp6.md). Published numbers come from openpi's README (98.8 and
98.0), LIBERO-CF Table I (68.2 and 10.2), LIBERO-PRO's position levels and LIBERO-Plus Table 1, all recorded in
`library/papers.yaml`.
