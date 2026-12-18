# Stage 1: running π0.5 in LIBERO's kitchen

How we run `pi05_libero` on our own machine, the runner our experiments use, and the queue that runs them. The plan
and the experiments are in [`topic.md`](../topic.md).

## What runs where

Two programs talk over a local websocket. The policy server holds π0.5 on the GPU. The LIBERO client runs the
simulator on the CPU, sends the server two camera images and the instruction, gets back 10 actions, runs 5, and asks
again. They need different Python versions, so each has its own environment inside openpi's folder.

| Part | Folder | Python | Main pins |
|---|---|---|---|
| Policy server | `~/openpi/.venv` | 3.11 (uv) | JAX with CUDA 12, openpi |
| LIBERO client | `~/openpi/examples/libero/.venv` | 3.8 | mujoco 3.2.3, robosuite 1.4.1, torch 1.11 (cu113), LIBERO at openpi's pinned commit |

We use openpi's own pins rather than a newer LIBERO packaging, because openpi's published scores (98.8 Spatial, 98.0
Goal) came from these versions.

## Setup

Our scripts expect openpi in `~/openpi`. We cloned it on 2026-11-11 at commit `215abfb` and never changed it; its
LIBERO submodule is at `f78abd6`. We ran everything on one desktop NVIDIA card with 12 GB, under WSL2 on Windows, and
[uv](https://docs.astral.sh/uv/) installs both Python environments. This repository goes in `~/vla_final`
(`git clone https://github.com/blueif16/vla_final.git ~/vla_final`), because `stage1/plan.yaml` starts the model server
from there.

```sh
git clone --recurse-submodules https://github.com/Physical-Intelligence/openpi.git ~/openpi
cd ~/openpi
git checkout 215abfb && git submodule update --init --recursive
GIT_LFS_SKIP_SMUDGE=1 uv sync && GIT_LFS_SKIP_SMUDGE=1 uv pip install -e .

uv venv --python 3.8 examples/libero/.venv
source examples/libero/.venv/bin/activate
uv pip sync examples/libero/requirements.txt third_party/libero/requirements.txt \
    --extra-index-url https://download.pytorch.org/whl/cu113 --index-strategy=unsafe-best-match
uv pip install -e packages/openpi-client
uv pip install -e third_party/libero

# LIBERO asks where its files are on first import unless this file exists (stage1/gpu_env.sh points LIBERO_CONFIG_PATH here)
L=~/openpi/third_party/libero/libero/libero
mkdir -p examples/libero/.libero_config
printf 'benchmark_root: %s\nbddl_files: %s/bddl_files\ninit_states: %s/init_files\ndatasets: %s/../datasets\nassets: %s/assets\n' \
    $L $L $L $L $L > examples/libero/.libero_config/config.yaml
```

The model is openpi's `pi05_libero` checkpoint (12.44 GB). The server downloads it into
`~/.cache/openpi/openpi-assets/checkpoints/pi05_libero` the first time it starts; if that fails, see "The checkpoint
download" below.

## Running

Servers and clients run with `stage1/gpu_env.sh` sourced. `start_server.sh` and the queue source it themselves; for a
client started by hand, source it in that shell. It caps how much GPU memory the server takes (see "Things that
tripped us up"), sets the client's `MUJOCO_GL=glx`, `LIBERO_CONFIG_PATH` and `PYTHONPATH`, and holds the port (8011)
and the limits that the scripts below check.

### The policy server

```sh
# in this repo: openpi's own server, as in the reproduction
stage1/start_server.sh stage1/runs/repro/server.log scripts/serve_policy.py --env LIBERO

# or our server, which is openpi's plus two switches a request can carry (fewer refinement steps, text hidden)
stage1/start_server.sh stage1/runs/queue/server.log ~/vla_final/stage1/serve_policy.py

# stop a server that start_server.sh started
kill -INT -- -$(cat stage1/runs/repro/server.log.pid)
```

`start_server.sh` sources `gpu_env.sh` itself and runs the script with `uv run` inside `~/openpi`, on port 8011 and
detached. Before it loads the model, it waits until the card uses at most 2,400 MiB, and it gives up after 10 minutes.
Once the server answers, it sends one warm-up call (JAX compiles on the first call, which took 16.86 s in the
reproduction) and then 10 timed calls, and it only reports the server ready if their mean is under 1 s. A request
that carries neither switch runs on our server exactly as on openpi's.

### One run by hand

```sh
# in this repo
source ~/openpi/examples/libero/.venv/bin/activate
source stage1/gpu_env.sh
python stage1/run_libero.py --port 8011 --label original --task-suite-name libero_spatial --task-ids 7 9 --num-trials-per-task 5
```

`run_libero.py` keeps openpi's preprocessing, replanning (5 of 10 actions), wait steps, step limits and seed, and adds
what the experiments need: choosing tasks, replacing the instruction (`--prompt blank` or any text), watching extra
predicates and other tasks' goals, one JSON line per episode in `episodes.jsonl`, and side-by-side table and wrist
videos.

The later experiments' changes are flags too. `--prompt-file` and `--prompt-key` take each task's sentence from a file
in `stage1/conditions/`. `--mask-text` and `--num-steps` need our server. `--black-camera table` or `wrist` blanks one
image, `--scene` moves the camera or objects through `stage1/perturb.py`, and `--resume` skips episodes that are
already logged. With all of these left off, the runner does exactly what it did before. With any of them on, each
episode gets the random state that openpi's loop would have at that point. LIBERO's reset places the scene's fixtures
with numpy's random generator, so each trial depends on the resets before it, and this way running trial-major
(`--order trial-major`) or resuming halfway doesn't change the starting scenes.

For a long run, start the guard next to the clients, with their process IDs:

```sh
python3 stage1/gpu_guard.py --events stage1/runs/queue/events.log \
    --watch stage1/runs/repro/spatial/episodes.jsonl stage1/runs/repro/goal/episodes.jsonl --pids <client PIDs>
```

It stops the clients and writes a SLOW line when the mean model call over the last 20 calls is above 1.0 s, when no
episode has finished for 300 s, or when an episode logs an error. It writes a WARN line when the card's memory stays
above 11,000 MiB.

### The experiment queue

`stage1/plan.yaml` lists every block and condition in the order they run, each with its suite, episodes per task,
runner flags, the published number it's compared with and the range of results we'd call plausible.
`stage1/run_queue.py` runs that plan unattended, two clients at a time:

```sh
# in this repo; add --dry-run to print every command and check the prompt files and scenes without running anything
nohup ~/openpi/examples/libero/.venv/bin/python stage1/run_queue.py > stage1/runs/queue/queue.out 2>&1 &

# only one block or one condition
~/openpi/examples/libero/.venv/bin/python stage1/run_queue.py --only exp1/goal-blank
```

The queue starts our server if nothing is listening on 8011 and restarts it if it dies. If another server already
holds the port, the queue uses that one, so stop it first. Each condition writes to `stage1/runs/<block>/<condition>/`
with `--resume`, so a restarted queue picks up where it stopped. The queue writes one line per event to
`stage1/runs/queue/events.log`: an EARLY check after the first 10 episodes of each condition, then DONE, ERROR and
finally QUEUE_DONE. When the mean model call over a condition's latest 20 calls goes above 1.0 s, the queue writes
SLOW itself, stops its clients and waits until someone adds a line starting with RESUME. Its default order is
trial-major (trial 0 of every task, then trial 1), so a condition's first 10 episodes already cover all ten tasks.

### Counting the results

Our headline tables come from one command, which reads every `episodes.jsonl` and needs only Python 3.8+:

```sh
python3 stage1/results_table.py
```

It prints two tables and writes them to [`results/table.md`](results/table.md). The first is every condition next to
the normal run on the same starting scenes, as in [`results/overview.md`](results/overview.md). The second is the
poster's comparisons against the whole normal run, with the test planned in [`design.md`](design.md). Each row links
to the records it was counted from.

For one experiment, with intervals, time per episode and which other tasks' goals the robot reached:

```sh
python3 stage1/summarise.py stage1/runs/repro/spatial stage1/runs/repro/goal --out stage1/runs/repro/summary.json
```

`summarise.py` reads every `episodes.jsonl` under the folders it's given. For each condition it prints the successes
with a Wilson 95% interval, the seconds per episode and how many episodes ended in an error, and `--out` writes the
same with per-task numbers as JSON. Without `--out` and with more than one folder, it writes `summary.json` into the
current folder. An episode that only ever ended in an error, such as a crash or a dropped connection, is counted
apart and not as a failure. openpi's own script would count it as a failure.

## Things that tripped us up on WSL2

- **Rendering.** Use `MUJOCO_GL=glx`. EGL fails on this machine, and glx falls through to a GLFW context that works
  through WSLg. We learned this in an earlier LIBERO project on the same machine, where building a scene
  took 15–85 s and each control step 0.04–0.16 s.
- **The checkpoint download.** openpi fetches `gs://openpi-assets/checkpoints/pi05_libero` (12.44 GB, 16 files)
  with `gsutil` when it's installed, and a `gsutil` with stale Google credentials fails. The bucket is public, so we
  downloaded the files over HTTPS (`https://storage.googleapis.com/openpi-assets/checkpoints/pi05_libero/...`) into
  `~/.cache/openpi/openpi-assets/checkpoints/pi05_libero`, which is where openpi looks first. That ran at about
  34 MB/s, while the Python packages came at about 1.4 MB/s.
- **LIBERO's first import asks a question** ("Do you want to specify a custom path…") unless a config file exists. We
  write one to `~/openpi/examples/libero/.libero_config/config.yaml`, pointing at `third_party/libero/libero/libero`
  and its `bddl_files`, `init_files` and `assets`, and set `LIBERO_CONFIG_PATH` to that folder.
- **Task numbers.** LIBERO's benchmark numbers tasks differently from the Hugging Face dataset. In LIBERO-Spatial,
  the two tasks that share a starting table are 7 ("the bowl on the stove") and 9 ("the bowl on the wooden cabinet").
- **Port 8000** was already taken by another project's Docker container, so our server runs on 8011.
- **Image orientation.** openpi turns both camera images 180° before sending them, to match how the training data
  was stored, so left and right are swapped compared with the LIBERO paper's figures.
- **GPU memory spilling into system RAM without an error.** Windows shares the 12 GB card with WSL, and JAX reserves
  75% of it when the server starts. With two LIBERO clients, which also use the GPU because glx renders there, the
  card sat at its ceiling. When something else on Windows wanted GPU memory, Windows moved part of the model out to
  system RAM. Model calls went from 0.2 s to 7 s, and about nine minutes later the server dropped a client with
  "keepalive ping timeout". That stopped our first reproduction attempt on 2026-11-18. `gpu_env.sh` now caps JAX at
  60% of the card (the server then holds 7,586 MiB and a call takes 0.150 s), `start_server.sh` won't start while the
  card is busy, and `gpu_guard.py` and the queue stop the clients when calls slow down. The whole story is in
  [`results/repro.md`](results/repro.md), and the measurements are in `library/environments.yaml`.
- **A dropped connection looks like failed episodes.** After the server dropped a client, experiment 1's runner logged
  every later episode as a failure with 0 steps and an error. `summarise.py` counts those apart now, and
  `--abort-on-server-error` makes the runner stop instead of logging them.
- **The queue runner is called `run_queue.py`.** A file named `queue.py` in `stage1/` would replace Python's own
  `queue` module for every script started from that folder, and the runner's libraries import that module.
