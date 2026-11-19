# Laundry trial: the runbook

This is the step-by-step plan for the first rented-GPU session of stage 2. Nobody has run it yet. We wrote it on
2026-11-18 from reading the code of the simulator and of the winning policy, and every step that hasn't been tried
says so. Facts come from [`library/environments.yaml`](../library/environments.yaml) (entries `lehome`,
`lehome-sim-policy` and `compute`) and [`library/papers.yaml`](../library/papers.yaml) (`laundry_2026_11_18`), where
each one has its source and date. Times and costs marked "our estimate" are ours.

## What the trial has to show

From [`topic.md`](../topic.md): the trial passes if we see the winner's result, **80% or more on garments the policy
trained on, with all three cameras rendering**. The number comes from the policy's README, which says that "if
everything works you should see 80%+ average success rate on seen garments". "Seen" garments are the 40 that the
organisers released training demonstrations for (10 per type).

We measure it with the author's own evaluation script, `scripts/run_eval.py`. The organisers' leaderboard number
(79.63%) also counted 8 private unseen garments per type that were never released, so we can't repeat that one.

Before the session, two things about the 80% are worth knowing.
- With 80 episodes (40 garments, 2 each) and a true rate near 80%, our measured rate will land within about ±8.8
  points 95% of the time, and episodes of the same garment are correlated, so the real spread is wider (our
  arithmetic). A reading of 74% wouldn't prove the setup broken, and 81% wouldn't prove it right.
- Our proposal, open for the team: decide the rule now, before seeing a number. If the first 80 episodes land between
  70% and 80%, run 2 more episodes per garment and judge on all 160 (±6.2 points). Below 70% on 160 episodes, or
  any camera failing, means the trial failed and we look for the cause (section "If something fails").

## Before renting: decisions for the team

Nothing below happens until the team says yes, because it costs money.

| Decision | Options | Our suggestion (open) |
|---|---|---|
| GPU | RTX PRO 6000 Blackwell 96 GB, L40S 48 GB, RTX 6000 Ada 48 GB | RTX PRO 6000, the card the author ran most rollouts on. The report shows the policy reacting to small rendering changes, so the same card removes one unknown |
| RunPod tier | Community or Secure | Community for the trial; it's cheaper and per-second billed |
| Host driver | RunPod can't change the host driver, but it can filter hosts by CUDA version | Only hosts that report CUDA 13.0, which should mean a 580-branch driver (our reading) |
| Budget cap | | $15 for the trial, including a retry on a second pod |
| Who runs it | | One person, about 3-4 hours at the keyboard |

Prices on 2026-11-18 (runpod.io/pricing, per hour, Community / Secure): RTX PRO 6000 $1.69 / $2.69, L40S
$0.79 / $1.09, RTX 6000 Ada $0.74 / $1.09. The RTX 6000 Ada pod has 10 vCPUs against 16 for the other two, and the
cloth simulation runs on the CPU, so it would fit fewer parallel simulators (our reading).

## Step 1. Create the pod (5 min)

In the RunPod console, deploy a GPU pod with:
- **GPU**: the one chosen above, 1 card.
- **CUDA version filter**: 13.0 only. In the API this is `gpu.allowedCudaVersions: ["13.0"]`. A 580-branch driver
  reports CUDA 13.0 (our reading; `nvidia-smi` in step 2 confirms it).
- **Image**: `runpod/base:1.6.0-ubuntu2204` (Ubuntu 22.04, no CUDA toolkit; the Python packages bring their own).
- **Container disk**: 50 GB. **Volume disk**: 120 GB mounted at `/workspace` (our estimate of what we need; the
  Isaac Sim wheels alone are about 4.7 GB and the checkpoint 10.5 GB).
- **Environment variable**: `NVIDIA_DRIVER_CAPABILITIES=all`. Without the `graphics` capability the container
  doesn't get the driver's Vulkan files, and Isaac Sim can't render. We haven't confirmed that RunPod passes this
  through; `setup.sh` checks and has a fallback.
- **Ports**: SSH (22), so we can copy results back with `scp`.

## Step 2. Preflight (5 min)

```sh
nvidia-smi                      # driver must be 580.x; CUDA Version 13.0
nproc; free -g; df -h /workspace
echo $NVIDIA_DRIVER_CAPABILITIES
```

If the driver isn't 580.x, terminate the pod and deploy another. The replies to two reports, a camera crash on a
shared L40S server (driver 595.58.03, NVIDIA forum) and a camera hang on an RTX 5090 (driver 590.48.01, Isaac Lab
issue #4951), both blamed drivers newer than the 580 branch that Isaac Sim 5.1.0 was tested on (580.65.06). A pod that
fails here costs a few cents.

## Step 3. Install (45-90 min, our estimate)

```sh
cd /workspace
git clone https://github.com/blueif16/vla_final.git    # laundry/ must be pushed first; or scp setup.sh over
bash /workspace/vla_final/laundry/setup.sh 2>&1 | tee /workspace/setup.log
```

`setup.sh` is untested. It stops with a "STOP:" line when something is wrong rather than carrying on. It writes
`/workspace/laundry_manifest.txt` with the GPU, driver, Vulkan device and every commit and version; we keep that file
as the record of the run. It also writes `/workspace/laundry_env.sh`, which every later shell sources first:

```sh
source /workspace/laundry_env.sh      # also cds into /workspace/lehome_solution
```

## Step 4. Camera smoke test: one garment, one episode (15-20 min, our estimate)

The first Isaac Sim launch builds its shader cache, which can take several minutes; the author's worker waits up to
600 s for it (`scripts/eval_worker.py`, `SIM_INIT_TIMEOUT`).

```sh
# terminal 2, to watch memory and CPU while it runs
watch -n 5 'nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv; uptime'

# terminal 1
uv run python scripts/run_eval.py \
  --checkpoint_dir outputs/checkpoints/lehome_sim --config_name pi_modified_bc_rl \
  --garment_list Top_Long_Seen_0 --num_episodes 1 --num_workers 1 \
  --rl_seed 0 --no_wandb --eval_run_id smoke
```

Then check that the three cameras rendered, with the check below. It reads the run's log, where the worker writes
each camera's mean brightness at the first frame of every episode (`eval_worker.py:992-1006`) and a warning when a
camera's second frame equals its first (`eval_worker.py:1015-1044`). It then opens every saved video and measures how
bright the frames are and how much they change.

```sh
cat > /workspace/check_cameras.py <<'EOF'
import re, sys, glob, pathlib
import numpy as np, av
run = pathlib.Path(sys.argv[1])
log = (run / "logs/orchestrator/orchestrator.log").read_text(errors="ignore")
means = {}
for cam, m in re.findall(r"obs observation\.images\.(\w+): .*mean=([\d.]+)", log):
    means.setdefault(cam, []).append(float(m))
print("frame-0 mean brightness per camera (episodes, min, max):")
for cam, v in sorted(means.items()):
    print(f"  {cam}: {len(v)}, {min(v):.1f}, {max(v):.1f}")
print("STALE CAMERA warnings:", log.count("STALE CAMERA"), "| 'updating ok' lines:", log.count("updating ok"))
print("videos (path, frames read, mean brightness, mean change between sampled frames):")
for f in sorted(glob.glob(str(run / "**/*.mp4"), recursive=True)):
    frames = [fr.to_ndarray(format="rgb24").astype(np.float32)
              for i, fr in enumerate(av.open(f).decode(video=0)) if i % 15 == 0]
    if not frames:
        print(f"  {f}: no frames"); continue
    diffs = [np.abs(a - b).mean() for a, b in zip(frames, frames[1:])]
    print(f"  {pathlib.Path(f).relative_to(run)}: {len(frames)}, {np.mean(frames):.1f}, {np.mean(diffs) if diffs else 0:.2f}")
EOF
uv run python /workspace/check_cameras.py outputs/eval_videos/smoke
```

The smoke test passes when:
- all three cameras (`top_rgb`, `left_rgb`, `right_rgb`) appear with a frame-0 mean well above 0 (a black image is
  0);
- every video has a mean change above 0, so no camera is frozen;
- you open one debug video (`outputs/eval_videos/smoke/**/*.mp4`) and see the table from above and both wrist views
  move as the arms move;
- one episode takes minutes, not an hour. The author reports about 30 s per episode, and a GitHub issue describes a
  camera fallback that made evaluation about 120 times slower (~3720 s instead of ~31 s per garment).

A "STALE CAMERA" warning on the wrist cameras alone may be harmless: the wrist cameras refresh at 30 Hz while the
physics steps at 90 Hz (`garment_bi_cfg_v2.py:17-30, 93, 112`), so frames 0 and 1 can be the same picture (our
reading, not checked). The video check above is the one we trust.

Write down the peak GPU memory from terminal 2. Nobody has published how much the policy server needs.

## Step 5. The trial: 40 seen garments, 2 episodes each (30-60 min, our estimate)

```sh
uv run python scripts/run_eval.py \
  --checkpoint_dir outputs/checkpoints/lehome_sim --config_name pi_modified_bc_rl \
  --seen_only --num_episodes 2 --num_workers 4 \
  --no_wandb --eval_run_id trial_seen_2ep
```

- `--num_workers 4` is the script's default and the middle of the author's "3-5 sim processes per machine". If the
  smoke test showed the CPU pegged or GPU memory near the limit, use 3 and write down why.
- Seeds are fixed: 42 for the first garment, then 2 more for each garment after it (`run_eval.py:1052-1057`), so a
  later run with the same arguments gets the same starting poses, as far as the physics is deterministic.
- When it ends, `outputs/eval_videos/trial_seen_2ep/eval_summary.txt` has the success rate overall, per type and per
  garment, the time per episode, and the number of discarded episodes. A discarded episode was cut short by a crash
  or a physics blow-up and rerun (`eval_worker.py:237, 1047-1060`); report how many there were.
- Run the camera check on this run too: `uv run python /workspace/check_cameras.py outputs/eval_videos/trial_seen_2ep`.

## Step 6. Record the result, then stop paying

Copy back to our repo (from our own machine):

```sh
mkdir -p ~/vla_final/laundry/runs/trial
scp -P <port> root@<pod-ip>:/workspace/laundry_manifest.txt ~/vla_final/laundry/runs/trial/
scp -P <port> root@<pod-ip>:/workspace/setup.log ~/vla_final/laundry/runs/trial/
scp -r -P <port> "root@<pod-ip>:/workspace/lehome_solution/outputs/eval_videos/trial_seen_2ep/{eval_summary.txt,eval_summary.json,eval_results.json,logs}" ~/vla_final/laundry/runs/trial/
# plus 2-3 debug videos for the write-up; *.mp4 is gitignored
```

Then write `laundry/runs/trial/result.md` in the shape of `stage1/results/exp1-shared-table.md`: the number, the
camera check, time per episode, GPU memory, every fix made to `setup.sh`, and whether the pass rule above was met.

**Terminate or stop?** Stopping keeps the volume at $0.20 per GB per month while idle, so 120 GB costs $24 a month.
Terminating deletes everything, and setting up again takes about an hour of pod time (our estimate). If the
experiments won't start within a week or so, terminate.

## Time and cost

All our estimates; prices from runpod.io/pricing on 2026-11-18.

| Part | Pod hours | RTX PRO 6000, Community $1.69/h | L40S, Community $0.79/h |
|---|---|---|---|
| Preflight and install | 1-1.5 | $1.70-2.50 | $0.80-1.20 |
| Smoke test | 0.3 | $0.50 | $0.25 |
| Trial, 80 episodes | 0.5-1 | $0.85-1.70 | $0.40-0.80 |
| Slack for fixing setup | 1 | $1.70 | $0.80 |
| **Trial total** | **3-4** | **about $4.70-6.50** | **about $2.20-3** |
| Experiments below, about 1,080 episodes, plus a fresh install | 6-8 | $10-13.50 | $4.70-6.30 |

Disk while running is small: 170 GB at $0.10 per GB per month comes to about 2 cents an hour. The Secure tier costs about
1.6 times as much for the RTX PRO 6000 ($2.69/h) and 1.4 times for the L40S ($1.09/h).

The episode time behind these numbers is the author's "about 30 s" per episode with 4 simulators sharing one machine,
doubled for safety. The trial measures the real figure, and we redo this table from it.

## If something fails

| What you see | Likely cause | What to do | Source |
|---|---|---|---|
| `setup.sh` stops at the driver check | host driver isn't 580.x | terminate, redeploy with the CUDA 13.0 filter | forum t/366918; IsaacLab#4951 |
| `vulkaninfo` lists no NVIDIA device | the container lacks the driver's graphics libraries | check `NVIDIA_DRIVER_CAPABILITIES=all` was set at creation; `setup.sh` then tries the matching `libnvidia-gl` package and NVIDIA's installer | RunPod Discord, 2025-10-01; Microsoft physical-ai-toolchain GPU page |
| segfault in `librtx.scenedb.plugin.so`, "GLFW initialization failed" | driver outside the 580 branch | new pod with a 580 driver; the forum reply also suggested unsetting `CUDA_VISIBLE_DEVICES` (the worker sets it to 0 itself, `eval_worker.py:2287`) | forum t/366918 |
| Isaac Sim hangs at 100% CPU once cameras start | TiledCamera hang seen on Blackwell with driver 590 | check the driver first; the reported workaround swaps `TiledCamera` for `Camera` in `garment_bi_cfg_v2.py` and `garment_bi_v2.py`, which changes the environment, so write it down as a change | IsaacLab#4951; lehome-challenge#59 |
| episodes take far longer than 30 s (one report: ~3720 s instead of ~31 s per garment) | camera rendering fell back | same as above | lehome-challenge#59 |
| the garment floats in the air, or the arms pass through it | IsaacLab version or a mixed environment | confirm the IsaacLab fork commit in the manifest; no conda | lehome-challenge#36 |
| `IndexError` on Top_Short_Seen_3 or Seen_4 | old garment configs | confirm the asset revision in the manifest | lehome-challenge#57 |
| "Out of GPU memory" from Vulkan | too many simulators | fewer workers | lehome-challenge#53 |
| cameras fine, success far below 80% | unknown | look for the cause before changing anything: compare our first camera frames with frames from the training dataset (`lehome/dataset_challenge_merged`) for the same garment; check the per-type numbers, the discarded count, and that the success check is the fork's (see below). The report found the policy sensitive to rendering details as small as a two-step resize | report Sec. 9.1 |

Never change a setting just to raise the number. If a fix changes the environment (like the camera swap), it goes
in `result.md` as a change, with the reason.

**One known difference from the official evaluation.** The author's runner uses his fork of the simulator, whose
success check runs every 30 steps instead of every 50 and adds three extra conditions for long pants on top of the
official four, which makes long pants stricter (our reading of the fork's diff). It also picks the per-type runtime
settings (how many actions run per chunk, guidance scale, number of candidate chunks) from the garment's true type,
which the official evaluation hides (`eval_worker.py:883-890`). Both are part of the 80% claim we're checking, so we
leave them as they are and report them.

## After a pass: the experiments

These are the four from topic.md, with where each change goes and how hard it is. The plan is a draft and open for the
team. Every condition runs on the same pod as its own baseline, because the report shows the policy reacting to
rendering details. Each condition uses the 40 seen garments, 2 episodes each (80 episodes), unless it says otherwise.

### 1. Tell it the wrong garment

**How the label works now.** The label is a whole number from 0 to 3 (top_long, top_short, pant_long, pant_short;
`src/lehome_solution/constants.py:9-11`), not words. It enters the model twice: as one learned vector placed next to
the joint-angle tokens (`models/pi_modified.py:676-686`), and as a vector added to the conditioning of the part that
produces the actions (`pi_modified.py:799-804`). Nobody hands it in. At the start of each episode the runner makes one
throwaway call, reads the model's own guess from a head that sees only the camera pictures, and votes over the next 5
calls before fixing it (`scripts/eval_worker.py:817-821, 1151-1164, 1272-1296`).

**The change.** Right after the per-episode reset of that memory (`eval_worker.py:819-821`), set it to a chosen wrong
type and mark it fixed, the same way the author's own replay mode locks it to the true type (`eval_worker.py:861-870`).
About 10 lines behind an environment variable, for example `LAUNDRY_LABEL_SHIFT=1|2|3` meaning "the true type plus
1, 2 or 3, modulo 4". Easy.

**Keep measuring the guess.** With the label fixed, the worker logs a warning whenever the model's image-based guess
disagrees with it (`eval_worker.py:1291-1296`), and the run's dataset stores `garment_type_pred` per frame
(`run_eval.py:343-419`). So we see both what it was told and what it thinks it's holding.

**A decision for the team.** The per-type runtime settings follow the garment's true type in this runner. We can keep
them (only the label changes, which isolates what the model is told) or switch them to the wrong type as well (closer
to what a misread label would do in the official evaluation). Our suggestion is the first, with the second as an
extra condition if time allows.

Conditions: shift 1, 2, 3, so every garment is told each wrong type once: 240 episodes.

### 2. A garment it has never seen, in a new colour or pattern

**How the look works now.** Each garment's JSON names one texture from a pool of 44 in
`Assets/objects/Challenge_Garment/Release/Color_Texture` (`assets/object/Garment.py:517-594`). The author's training
rollouts swapped in another texture from that same pool 40% of the time and recoloured the garment in LAB colour space
40% of the time (report Sec. 3.3; `configs/rl_pipeline_sim.yaml:71-86`). The recolouring keeps each pixel's lightness and moves its colour
to a random one (`scripts/utils/visual_augmentation.py:146-178` in the fork). So a new hue on a known pattern is
probably not new to the policy, and a new pattern or a much darker or lighter garment would be (our reading).

**The changes.**
- Zero code: the 8 public unseen garments (2 per type, with no training demonstrations) run with `--garment_list` or
  the script's default unseen subset. They aren't all new shapes: Top_Short_Unseen_1 uses the same mesh as
  Top_Short_Seen_3 and Seen_4 (lehome-challenge#57). 8 garments × 5 episodes = 40 episodes.
- Medium: a new texture outside the pool on the 40 seen garments. The fork already rebinds a garment's colour texture
  at runtime for its recolouring (`_update_base_color_shader`, `visual_augmentation.py:201-222`); a new knob in the
  same file that binds one fixed image, a CC0 fabric texture we pick, needs about 30 lines. Two textures × 80 = 160
  episodes. Check the first frame by eye before running.

### 3. Black out a camera, or bump one

**Black out.** In `_encode_obs_for_policy` (`eval_worker.py:188-213`), replace one camera's image with zeros before
it goes to the model, chosen by an environment variable. The model still treats the camera as present (its masks are
always on, `policies/lehome_policy.py:52-55`), which is also how stage 1's runner does it (`stage1/run_libero.py
--black-camera` zeros the image after preprocessing). The sim policy never
trained with a dropped camera (`cam_dropout_prob` 0.0 by default, `models/train_aug_config.py:89-93`). The same black
image also reaches the type guess, as it would in a real home. About 5 lines. Easy. Conditions: top, left wrist,
right wrist: 240 episodes.

**Bump the top camera.** No code. The fork moves the top camera by a constant offset through `--aug_config`:

```sh
uv run python scripts/run_eval.py ... --aug_config \
  '{"top_camera_pos_offset": [0.02, 0, 0], "top_camera_rot_offset_deg": [0, 0, 0], "step_color_tint": false}'
```

`step_color_tint` must be `false` because it defaults to on whenever augmentation is on (`visual_augmentation.py:89`).
Run one control first with all offsets zero to confirm the augmentation path alone changes nothing. The policy trained
with its top image cropped to 95% and rotated up to 5 degrees (`train_aug_config.py:65-66`), so small rotations about
the lens axis aren't new to it; sideways moves and tilts change the perspective, which that 2-D augmentation doesn't
cover (our reading). The step sizes are open; for example 1, 2, 4 and 8 cm, 1 episode per garment: 160 episodes.

### 4. A messier starting pose

**How the start works now.** On reset the cloth goes back to its flat shape, gets a random pose from its JSON
(Top_Short_Seen_0: tilted up to ±20° and ±22°, never turned about the vertical), drops onto the table and settles for
20 steps (`Garment.py:376-467`, `scripts/utils/common.py:87-139`). The policy saw only ±2° of extra rotation
(report Sec. 3.3), and the report says it "was not trained for recovery" (Sec. 8.2).

**The change.** No code: the fork's `rot_offset_range` adds a random rotation of up to ±N degrees on each axis and
lifts the garment 2 cm per degree of tilt before it drops (`visual_augmentation.py:409-430`), so larger N gives a more
crumpled landing. Turning and crumpling come together in that knob; to separate them, edit `soft_reset_rot_range` in
the garment JSONs instead (easy, but keep the originals). Check the first frames by eye. The success check measures the
same keypoint distances whatever the start, so a garment that lands already folded over could begin closer to a pass,
or further from one, than a flat garment does. At 30 degrees the knob lifts the garment 60 cm before the drop. Three
levels, for example 10, 20 and 30 degrees: 240 episodes.

### Totals

About 1,080 episodes on top of the trial's 80 baseline. Episode counts are open: at 80 episodes a condition's rate is
known to about ±9 points near 80% and ±11 near 50% (our arithmetic), so differences of 15 points or more show up and
small ones don't.
