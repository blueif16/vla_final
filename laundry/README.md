# Stage 2: laundry folding in simulation

In stage 2 we ask the stage-1 question again, this time of a robot folding clothes. What is the model going by?
Nothing here has run yet. With this page, the runbook [`trial.md`](trial.md) and the setup script
[`setup.sh`](setup.sh), one person should be able to rent a GPU, get through the trial in one sitting and go on to the
experiments. We wrote all three on 2026-11-18 from reading the code, and the script has never been tested. Prices were
checked the same day.

## The setup

The simulator comes from the LeHome Challenge, a garment-folding competition held at ICRA 2026. Two small SO-101 robot
arms stand at a table in a simulated bedroom, and a garment drops onto the table at the start of each try. There are
four kinds of garment: long-sleeve tops, T-shirts, long pants and shorts. The organisers released 12 of each, 10 with
training demonstrations ("seen") and 2 without ("unseen"). The simulator is NVIDIA's Isaac Sim 5.1, and the cloth
physics runs on the CPU.

The robot is controlled by the policy that came first of 62 teams in the competition's online round, written by Ilia
Larchenko and published with its code. It folded 79.63% of garments in the organisers' evaluation. It is built on
π0.5, the same model family as stage 1, and it gets three camera pictures at every step: one from above the table and
one from each wrist. It also gets the 12 joint angles of the two arms.

It gets no sentence at all. The author removed the text input, and in its place the model takes a garment label, a
number from 0 to 3 with one value for each kind of garment. During training the label was the true one.
In the competition the true label was hidden, so at the start of each episode the policy looks at the pictures, guesses
the garment type, and feeds its own guess back in for the rest of the episode. The author reports that this guess is
right more than 99% of the time late in training, and he expects the label to matter little: "I didn't ablate this,
but I don't think this step is critical."

So the label is the closest thing this robot has to the instruction in stage 1, and nobody has tested what happens
when it's wrong.

## What we'll test

These are drafts from [`topic.md`](../topic.md), open for the team.

**First, the trial.** We install the simulator and the policy on a rented GPU and run the author's own evaluation on
the 40 seen garments, 2 tries each. It passes if the policy folds 80% or more of them with all three cameras
rendering. The 80% comes from the policy's README, which promises "80%+ average success rate on seen garments".
`trial.md` proposes a rule for results that land close to 80%, to be agreed before we see any number.

**Then four experiments**, if the trial passes. Each one changes a single thing, and each starts with a guess.

| Guess first | What we change | What it stands for in a home | How hard (our estimate) |
|---|---|---|---|
| If we tell it "shorts" while it's holding a shirt, does it fold the shirt like shorts, or does it go by what it sees? | we fix the label to a wrong type for the whole episode, and keep logging what the model guesses from the pictures | someone tells the robot the wrong thing | easy, about 10 lines |
| Can it fold a garment in a pattern it has never seen? | the 8 unseen garments as they are, then seen garments with a new fabric texture from outside the 44 it trained with | your own clothes | the first needs no code; the second about 30 lines |
| Which camera can it do without, and how far can the top camera move before it gets lost? | one camera's picture replaced with black; the top camera shifted in steps | a camera that gets covered or knocked | black-out about 5 lines; the shift needs no code |
| What if the garment lands crumpled? | a bigger random tilt before the garment drops, in three steps | laundry tossed on a bed | no code |

Two facts from the author's report help with the guesses. In its training runs a garment got another texture from the
pool 40% of the time and a random new colour 40% of the time, so recoloured garments aren't new to it. And the author
says it "was not trained for recovery", so once things go wrong it "tends to fail outright".

`trial.md` lists the file and line each change goes in.

## What it costs

The simulator needs an NVIDIA card with ray-tracing cores and at least 16 GB of memory, which our desktop doesn't
have, so we rent one by the hour on RunPod. Isaac Sim doesn't support the A100 and H100, which have no ray-tracing
cores.

| GPU on RunPod | Memory | Community / Secure, per hour (2026-11-18) |
|---|---|---|
| RTX PRO 6000 (Blackwell) | 96 GB | $1.69 / $2.69 |
| L40S | 48 GB | $0.79 / $1.09 |
| RTX 6000 Ada | 48 GB | $0.74 / $1.09 |

Our estimate is 3 to 4 hours for the trial. That's about $4.70 to $6.50 on the RTX PRO 6000, the card the author
used for most of his runs, or about $2.20 to $3 on an L40S. The four experiments come to about 1,080 more episodes,
and with a fresh install we expect another 6 to 8 hours, or about $10 to $13.50 on the RTX PRO 6000. These times take
the author's "about 30 s" per episode and double it to be safe. The trial will measure the real figure.

## Open risks

**The cameras may not render on a server.** Someone on NVIDIA's forum ran the versions LeHome lists (Isaac Sim 5.1.0,
Isaac Lab 2.3.1) on a shared L40S server with no screen, and Isaac Sim crashed whenever cameras were switched on. The
reply in the thread blamed the driver: 595.58.03 is newer than the 580 branch Isaac Sim 5.1.0 was tested on, and the
suggested fix was the tested driver, 580.65.06. A camera hang on an RTX 5090, reported in Isaac Lab's issue tracker,
got the same answer. We can't install a driver on a RunPod machine, but we can ask for machines whose driver reports
CUDA 13.0, which should mean the 580 branch (our reading). `setup.sh` refuses to go on with any other driver.

**The container may not have the graphics part of the driver.** Isaac Sim draws through Vulkan, and a RunPod
container doesn't always get the driver's Vulkan files. A RunPod user who hit this was told it's "very hit and miss,
not all the hosts have it". `trial.md` asks for a setting at pod creation that should fix it, and `setup.sh` has two
fallbacks. We haven't tried either.

**The policy reacts to small rendering differences.** The author found that resizing the camera pictures in two steps
instead of one, "a change that is nearly invisible to the human eye", dropped the simulator's success rate
significantly. A different GPU or driver could change the pictures slightly, which is one reason we'd rent the card he
used. It also means every experiment has to be compared with a baseline run on the same machine.

**Our run isn't the official evaluation.** We use the author's evaluation script and his copy of the simulator. His
copy checks success more often and adds three extra checks for long pants, and his script picks some runtime settings
by the garment's true type, which the official evaluation hides. The official 79.63% also counted 8 private garments
per type that were never released. So the number we can check is his README's "80%+ on seen garments", not 79.63%.

**Nothing has run.** `setup.sh` is untested, and the organisers' ready-made Docker image can't be used on RunPod,
whose pods are containers already. Expect to fix the script during the first session.

**Small samples.** With 80 tries per condition, a success rate near 80% is known to about ±9 points (our arithmetic),
so the experiments can show big effects and will miss small ones.

## Decisions for the team

Nothing gets rented until the team says yes. Before that we need to agree on the GPU (our suggestion is the RTX PRO
6000), the Community or Secure tier, a budget cap, who runs the session, and how many episodes each experiment gets.
The label experiment needs one more choice. When we give the wrong label, the runtime settings can follow it or stay
with the garment's true type, and `trial.md` lays out both.

## Sources

Checked 2026-11-18. The facts, with file and line numbers, are recorded in
[`library/environments.yaml`](../library/environments.yaml) (`lehome`, `lehome-sim-policy`, `compute`) and
[`library/papers.yaml`](../library/papers.yaml) (`laundry_2026_11_18`).
- LeHome Challenge 2026 simulator, https://github.com/lehome-official/lehome-challenge (commit a805ad2), and the
  author's copy, https://github.com/IliaLarchenko/lehome-challenge (commit 5ea947e)
- The winning policy: code https://github.com/IliaLarchenko/lehome_solution (commit ca73828), checkpoint
  https://huggingface.co/IliaLarchenko/lehome_sim, blog https://ilialarchenko.com/projects/lehome2026
- Larchenko (2026), Learning to Fold: prizewinning solution at LeHome Challenge 2026, https://arxiv.org/abs/2606.27163
  (CC BY 4.0), Sections 1.1, 3, 3.3, 4.2, 7.6, 8.2 and 9.1
- Isaac Sim 5.1.0 requirements, https://docs.isaacsim.omniverse.nvidia.com/5.1.0/installation/requirements.html
- NVIDIA forum, "--enable_cameras casues unknown failure on Headless Server" (2026-04-17), https://forums.developer.nvidia.com/t/enable-cameras-casues-unknown-failure-on-headless-server/366918
- Isaac Lab issue #4951, TiledCamera hangs on RTX 5090, https://github.com/isaac-sim/IsaacLab/issues/4951
- RunPod Discord, "Can I use Vulkan in Runpod?" (2025-10-01), https://www.answeroverflow.com/m/1422754410542530621
- RunPod pricing, https://www.runpod.io/pricing, and pod creation docs, https://docs.runpod.io/api-reference-v2/pods/create-a-pod
