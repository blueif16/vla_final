"""Run pi05_libero on chosen LIBERO tasks under one named condition and log every episode.

Based on openpi's examples/libero/main.py (same image preprocessing, replanning, wait steps, step limits and seed),
with what our experiments need on top:
  - pick tasks by id, and the trials to run per task
  - replace the instruction: the original, a blank one, or any fixed text
  - watch extra goal predicates (e.g. "on akita_black_bowl_2 plate_1") and the goals of every other task in the suite,
    so we know what the robot did when it didn't do the task asked
  - one JSON line per episode, and side-by-side table + wrist videos

Added for the experiment queue (stage1/run_queue.py). Leave every one of these at its default and the runner does
exactly what it did before (same episode order, same random numbers, same JSON line):
  --prompt-file F --prompt-key K   the instruction per task (and per trial, for keys with "texts") from F, written by
                                   conditions-research: tasks.<id>.<K>.text, or tasks.<id>.<K>.texts[trial % len];
                                   an "instructed_task_id(s)" next to it says whose goal the sentence names
  --mask-text                      the server hides every text token (needs stage1/serve_policy.py)
  --num-steps N                    refinement steps for the action expert (needs stage1/serve_policy.py)
  --black-camera table|wrist       that image becomes zeros after preprocessing, i.e. what the model receives
  --scene NAME                     stage1/perturb.py: load_spec(NAME) once, apply(env, spec) after set_init_state,
                                   check(env, spec) after every step
  --end-on own|instructed          end the episode on the scene's own goal (openpi) or on the sentence's task's goal;
                                   with "instructed" both goals are watched and neither is cut short by the other
  --order trial-major              trial 0 of every task, then trial 1, ... (the scene is rebuilt per episode)
  --resume                         skip (task, trial) pairs that already have a JSON line without an error
  --abort-on-server-error          a failed request ends the run without logging the episode, so it is rerun
  --save-inputs                    the first request of the run's first episode is saved as two PNGs + JSON
Any of these switches on the "new" path, which also:
  - gives every (task, trial) the random-number state openpi's task-major loop has at that reset, whatever the order
    or resume point. LIBERO's reset draws fixture positions from numpy's global generator (env.seed(7) only seeds it
    once per task), so trial k of a task needs k earlier resets. The states are cached in --rng-cache; a missing one
    is rebuilt by resetting the scene. (Measured 2026-11-18: the draws move fixtures by up to 1.3 cm between trials;
    env.step and set_init_state draw nothing.)
  - logs every condition field, wall time and an end time in each JSON line, and writes the video before the line.

Runs in openpi's LIBERO client venv (Python 3.8), with the policy server running:
    uv run scripts/serve_policy.py --env LIBERO          # in ~/openpi
"""

import collections
import dataclasses
import datetime
import json
import logging
import math
import os
import pathlib
import sys
import time
from typing import List, Optional

try:
    from typing import Literal
except ImportError:  # pragma: no cover
    from typing_extensions import Literal

import imageio
from libero.libero import benchmark
from libero.libero import get_libero_path
from libero.libero.envs import OffScreenRenderEnv
from libero.libero.envs.bddl_utils import robosuite_parse_problem
import numpy as np
from openpi_client import image_tools
from openpi_client import websocket_client_policy as _websocket_client_policy
import tyro

LIBERO_DUMMY_ACTION = [0.0] * 6 + [-1.0]
LIBERO_ENV_RESOLUTION = 256  # resolution used to render training data
MAX_STEPS = {"libero_spatial": 220, "libero_object": 280, "libero_goal": 300, "libero_10": 520, "libero_90": 400}
EXIT_SERVER = 3  # the server failed or didn't run a request as asked; nothing was logged for that episode


@dataclasses.dataclass
class Args:
    label: str  # name of the condition, e.g. "original" or "blank"; used in the output and video names
    out_dir: str = "stage1/runs/scratch"

    host: str = "0.0.0.0"
    port: int = 8000
    resize_size: int = 224
    replan_steps: int = 5

    task_suite_name: str = "libero_spatial"
    task_ids: Optional[List[int]] = None  # None = every task in the suite
    num_trials_per_task: int = 50
    first_trial: int = 0  # which of the 50 stored starting states to begin from
    num_steps_wait: int = 10

    prompt: str = "original"  # "original" = the task's own sentence, "blank" = "", anything else = sent as written

    extra_predicates: Optional[List[str]] = None  # e.g. "on akita_black_bowl_2 plate_1"
    watch_suite_goals: bool = False  # also check every other task's goal in this suite at each step
    stop_on_extra: bool = False  # end the episode as soon as an extra predicate or another task's goal holds

    save_video: str = "all"  # "all", "first" (first episode of each task) or "none"
    seed: int = 7

    # ---- added for the experiment queue; see the module docstring. Defaults = the old behaviour. ----
    prompt_file: Optional[str] = None
    prompt_key: Optional[str] = None
    mask_text: bool = False
    num_steps: Optional[int] = None
    black_camera: Optional[Literal["table", "wrist"]] = None
    scene: Optional[str] = None
    end_on: Literal["own", "instructed"] = "own"
    order: Literal["task-major", "trial-major"] = "task-major"
    resume: bool = False
    abort_on_server_error: bool = False
    save_inputs: bool = False
    rng_cache: str = "stage1/runs/rng_cache"


NEW_FIELDS = ("prompt_file", "prompt_key", "mask_text", "num_steps", "black_camera", "scene", "end_on", "order",
              "resume", "abort_on_server_error", "save_inputs", "rng_cache")


def uses_new_path(args: Args) -> bool:
    defaults = {f.name: f.default for f in dataclasses.fields(Args)}
    return any(getattr(args, name) != defaults[name] for name in NEW_FIELDS)


class ServerMismatch(RuntimeError):
    """The server can't or didn't run the request the way the condition asks."""


def run(args: Args) -> None:
    new = uses_new_path(args)
    np.random.seed(args.seed)
    out = pathlib.Path(args.out_dir)
    (out / "videos").mkdir(parents=True, exist_ok=True)
    log_path = out / "episodes.jsonl"

    suite = benchmark.get_benchmark_dict()[args.task_suite_name]()
    task_ids = args.task_ids if args.task_ids is not None else list(range(suite.n_tasks))
    max_steps = MAX_STEPS[args.task_suite_name]
    extra = [p.split() for p in (args.extra_predicates or [])]
    cond = Condition(args, suite, task_ids) if new else None  # checks the condition before connecting
    if new and cond.scene_task_ids is not None:  # a scene spec may hold only for some tasks (perturb.task_ids)
        if args.task_ids is None:
            task_ids = cond.scene_task_ids
        elif not set(task_ids) <= set(cond.scene_task_ids):
            raise SystemExit(f"scene {args.scene} is defined for tasks {cond.scene_task_ids}, not {task_ids}")

    client = _websocket_client_policy.WebsocketClientPolicy(args.host, args.port)
    logging.info("Server metadata: %s", client.get_server_metadata())
    if new:
        cond.check_server(client.get_server_metadata())

    trials = range(args.first_trial, args.first_trial + args.num_trials_per_task)
    if args.order == "trial-major":
        pairs = [(task_id, trial) for trial in trials for task_id in task_ids]
    else:
        pairs = [(task_id, trial) for task_id in task_ids for trial in trials]
    if args.resume:
        clean = clean_pairs(log_path, args.label, args.task_suite_name)
        todo = [p for p in pairs if p not in clean]
        logging.info("[%s] resume: %d of %d episodes already logged without error", args.label,
                     len(pairs) - len(todo), len(pairs))
        pairs = todo
    streams = ResetStreams(args.rng_cache, args.task_suite_name, args.seed) if new else None
    inputs_saved = (not args.save_inputs) or any((out / "inputs").glob(f"{args.label}_*"))

    total, wins = 0, 0
    env, env_task = None, None
    for task_id, trial in pairs:
        t_wall = time.time()
        built_now = task_id != env_task
        if built_now:
            if env is not None:
                env.close()
            task = suite.get_task(task_id)
            init_states = suite.get_task_init_states(task_id)
            t_build = time.time()
            env, task_sentence = _get_env(task, LIBERO_ENV_RESOLUTION, args.seed)
            build_s = time.time() - t_build
            prompt = {"original": task_sentence, "blank": ""}.get(args.prompt, args.prompt)

            other_goals = {}
            if args.watch_suite_goals:
                for j in range(suite.n_tasks):
                    if j == task_id:
                        continue
                    other = suite.get_task(j)
                    bddl = pathlib.Path(get_libero_path("bddl_files")) / other.problem_folder / other.bddl_file
                    goal = robosuite_parse_problem(str(bddl))["goal_state"]
                    if all(name in env.env.object_states_dict for st in goal for name in st[1:]):
                        other_goals[other.language] = goal
            if new:  # a goal written exactly like this task's own (all of LIBERO-Spatial's are) says nothing new
                own_goal = cond.goal(task_id)
                other_goals = {k: g for k, g in other_goals.items() if g != own_goal}
            env_task = task_id

        ep_prompt, info = prompt, {}
        if new:
            ep_prompt, info = cond.episode(task_id, trial, prompt, env)
            reset_rng = streams.before_reset(env, task_id, trial)
        env.reset()
        if new:
            streams.after_reset(task_id, trial)
        obs = env.set_init_state(init_states[trial])
        plan = collections.deque()
        frames, t, done, calls, infer_s = [], 0, False, 0, 0.0
        first_true = {}  # name -> step it first held
        t0 = time.time()
        error = None
        own_step, instructed_step, infer_max = None, None, 0.0
        scene_applied, scene_first, scene_last = None, {}, None
        if new and cond.spec is not None:
            try:
                scene_applied = cond.perturb.apply(env, cond.spec)
            except Exception as e:  # recorded like any episode error, and rerun on resume
                error = "scene apply: " + repr(e)
                logging.error("Episode error: %s", error)
        while error is None and t < max_steps + args.num_steps_wait:
            in_infer = False
            try:
                if t < args.num_steps_wait:
                    obs, _, done, _ = env.step(LIBERO_DUMMY_ACTION)
                    t += 1
                    continue
                # rotate 180 degrees to match openpi's training preprocessing
                img = np.ascontiguousarray(obs["agentview_image"][::-1, ::-1])
                wrist = np.ascontiguousarray(obs["robot0_eye_in_hand_image"][::-1, ::-1])
                img = image_tools.convert_to_uint8(image_tools.resize_with_pad(img, args.resize_size, args.resize_size))
                wrist = image_tools.convert_to_uint8(
                    image_tools.resize_with_pad(wrist, args.resize_size, args.resize_size)
                )
                if args.black_camera == "table":
                    img = np.zeros_like(img)
                elif args.black_camera == "wrist":
                    wrist = np.zeros_like(wrist)
                frames.append(np.concatenate([img, wrist], axis=1))
                if not plan:
                    element = {
                        "observation/image": img,
                        "observation/wrist_image": wrist,
                        "observation/state": np.concatenate(
                            (obs["robot0_eef_pos"], _quat2axisangle(obs["robot0_eef_quat"]), obs["robot0_gripper_qpos"])
                        ),
                        "prompt": ep_prompt,
                    }
                    if new:
                        cond.add_switches(element)
                        if not inputs_saved:
                            save_inputs(out, args.label, task_id, trial, element)
                            inputs_saved = True
                    ti = time.time()
                    in_infer = True
                    response = client.infer(element)
                    in_infer = False
                    if new:
                        cond.check_response(response)
                    chunk = response["actions"]
                    infer_max = max(infer_max, time.time() - ti)
                    infer_s += time.time() - ti
                    calls += 1
                    plan.extend(chunk[: args.replan_steps])
                obs, _, done, _ = env.step(plan.popleft().tolist())
                t += 1
                step = t - args.num_steps_wait  # same count as "steps" in the record
                for p in extra:
                    name = " ".join(p)
                    if name not in first_true and env.env._eval_predicate(p):
                        first_true[name] = step
                for lang, goal in other_goals.items():
                    if lang not in first_true and all(env.env._eval_predicate(st) for st in goal):
                        first_true[lang] = step
                if not new:
                    if done or (args.stop_on_extra and first_true):
                        break
                    continue
                if done and own_step is None:
                    own_step = step
                if info.get("instructed_goal") and instructed_step is None:
                    if all(env.env._eval_predicate(st) for st in info["instructed_goal"]):
                        instructed_step = step
                if cond.spec is not None:
                    scene_last = cond.perturb.check(env, cond.spec)
                    for key, value in (scene_last or {}).items():
                        if isinstance(value, (bool, np.bool_)) and value and key not in scene_first:
                            scene_first[key] = step
                end = done if args.end_on == "own" else instructed_step is not None
                if end or (args.stop_on_extra and first_true):
                    break
            except Exception as e:  # keep going like openpi's script, but record it
                if new and (isinstance(e, ServerMismatch) or (in_infer and args.abort_on_server_error)):
                    logging.error("[%s] server problem at task %d trial %d, stopping without logging it: %r",
                                  args.label, task_id, trial, e)
                    sys.exit(EXIT_SERVER)
                error = repr(e)
                logging.error("Episode error: %s", error)
                break

        if new and args.end_on == "instructed":
            success = own_step is not None  # the scene's own task was done at some step
        else:
            success = bool(done)
        total += 1
        wins += int(success)
        rec = {
            "label": args.label,
            "suite": args.task_suite_name,
            "task_id": task_id,
            "task": task_sentence,
            "prompt": ep_prompt,
            "trial": trial,
            "success": success,
            "steps": t - args.num_steps_wait,
            "also_true": first_true,
            "calls": calls,
            "infer_s_mean": round(infer_s / max(calls, 1), 4),
            "episode_s": round(time.time() - t0, 1),
            "env_build_s": round(build_s, 1),
            "replan_steps": args.replan_steps,
            "seed": args.seed,
            "error": error,
        }
        video_name = f"{args.label}_t{task_id}_trial{trial:02d}_{'success' if success else 'failure'}.mp4"
        want_video = args.save_video == "all" or (args.save_video == "first" and trial == args.first_trial)
        if not new:
            with open(log_path, "a") as f:
                f.write(json.dumps(rec) + "\n")
            if want_video:
                imageio.mimwrite(out / "videos" / video_name, frames, fps=10)
        else:
            if want_video and frames:
                imageio.mimwrite(out / "videos" / video_name, frames, fps=10)
            rec.update(info.get("record", {}))
            rec.update({
                "own_goal_step": own_step,
                "instructed_goal_step": instructed_step,
                "followed": (instructed_step is not None) if info.get("instructed_goal") else None,
                "scene_applied": scene_applied,
                "scene_check_first": scene_first if cond.spec is not None else None,
                "scene_check_last": scene_last,
                "infer_s_max": round(infer_max, 4),
                "reset_rng": reset_rng,
                "env_built_for_episode": built_now,
                "wall_s": round(time.time() - t_wall, 1),
                "end_time": datetime.datetime.now().isoformat(timespec="seconds"),
            })
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, default=_json_default, ensure_ascii=False) + "\n")
        logging.info(
            "[%s] task %d trial %d: success=%s steps=%d also_true=%s (%.0fs, %d calls, %.3fs/call) | %d/%d",
            args.label, task_id, trial, success, rec["steps"], first_true, rec["episode_s"], calls,
            rec["infer_s_mean"], wins, total,
        )
    if env is not None:
        env.close()
    logging.info("[%s] success %d/%d", args.label, wins, total)


class Condition:
    """Everything the new flags change, loaded and checked once before the first episode."""

    def __init__(self, args: Args, suite, task_ids):
        self.args = args
        self.suite = suite
        self.prompts = None
        if (args.prompt_file is None) != (args.prompt_key is None):
            raise SystemExit("--prompt-file and --prompt-key go together")
        if args.prompt_file is not None:
            if args.prompt != "original":
                raise SystemExit("--prompt-file replaces --prompt; don't give both")
            import yaml

            data = yaml.safe_load(open(args.prompt_file, encoding="utf-8"))
            if data.get("suite") not in (None, args.task_suite_name):
                raise SystemExit(f"{args.prompt_file} is for {data.get('suite')}, not {args.task_suite_name}")
            tasks = {int(k): v for k, v in data["tasks"].items()}
            self.prompts = {}
            for task_id in task_ids:
                entry = (tasks.get(task_id) or {}).get(args.prompt_key)
                if entry is None:
                    raise SystemExit(f"{args.prompt_file}: no '{args.prompt_key}' for task {task_id}")
                if isinstance(entry, str):
                    entry = {"text": entry}
                if "text" not in entry and not entry.get("texts"):
                    raise SystemExit(f"{args.prompt_file}: task {task_id} '{args.prompt_key}' has no text/texts")
                self.prompts[task_id] = entry
        if args.end_on == "instructed" and not (
            self.prompts and all("instructed_task_id" in e or "instructed_task_ids" in e for e in self.prompts.values())
        ):
            raise SystemExit("--end-on instructed needs a prompt key that names an instructed task for every task")
        self.spec, self.perturb, self.scene_task_ids = None, None, None
        if args.scene is not None:
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            import perturb  # stage1/perturb.py, owned by scene-perturb

            self.perturb = perturb
            self.spec = perturb.load_spec(args.scene)
            if hasattr(perturb, "task_ids"):
                self.scene_task_ids = perturb.task_ids(self.spec)
        self._goals = {}

    def goal(self, task_id):
        if task_id not in self._goals:
            task = self.suite.get_task(task_id)
            bddl = pathlib.Path(get_libero_path("bddl_files")) / task.problem_folder / task.bddl_file
            self._goals[task_id] = robosuite_parse_problem(str(bddl))["goal_state"]
        return self._goals[task_id]

    def episode(self, task_id, trial, default_prompt, env):
        """The instruction for this episode, and the condition fields for its JSON line."""
        a = self.args
        rec = {
            "order": a.order, "first_trial": a.first_trial, "max_steps": MAX_STEPS[a.task_suite_name],
            "num_steps_wait": a.num_steps_wait, "resize_size": a.resize_size, "end_on": a.end_on,
            "prompt_mode": a.prompt, "prompt_file": a.prompt_file, "prompt_key": a.prompt_key, "prompt_rule": None,
            "instructed_task_id": None, "instructed_task": None,
            "mask_text": a.mask_text, "num_steps": a.num_steps, "black_camera": a.black_camera, "scene": a.scene,
            "watch_suite_goals": a.watch_suite_goals,
        }
        prompt, instructed_goal = default_prompt, None
        if self.prompts is not None:
            entry = self.prompts[task_id]
            if entry.get("texts"):
                prompt = entry["texts"][trial % len(entry["texts"])]
                ids = entry.get("instructed_task_ids")
                instructed = ids[trial % len(ids)] if ids else None
            else:
                prompt = entry["text"]
                instructed = entry.get("instructed_task_id")
            rec["prompt_rule"] = entry.get("rule")
            if instructed is not None:
                instructed = int(instructed)
                rec["instructed_task_id"] = instructed
                rec["instructed_task"] = self.suite.get_task(instructed).language
                instructed_goal = self.goal(instructed)
                missing = [n for st in instructed_goal for n in st[1:] if n not in env.env.object_states_dict]
                if missing:
                    raise SystemExit(f"task {instructed}'s goal names {missing}, which task {task_id}'s scene lacks")
        return prompt, {"record": rec, "instructed_goal": instructed_goal}

    def check_server(self, metadata):
        switches = (metadata or {}).get("experiment_switches") or {}
        test = (metadata or {}).get("self_test") or {}
        for flag, wanted, ok_key in (("num_steps", self.args.num_steps is not None, "num_steps_ok"),
                                     ("mask_text", self.args.mask_text, "mask_text_ok")):
            if not wanted:
                continue
            if not switches.get(flag):
                logging.error("The server doesn't take '%s' (stock openpi server?); start stage1/serve_policy.py", flag)
                sys.exit(EXIT_SERVER)
            if test and not test.get(ok_key):
                logging.error("The server's self-test failed for '%s': %s", flag, test)
                sys.exit(EXIT_SERVER)

    def add_switches(self, element):
        if self.args.num_steps is not None:
            element["num_steps"] = int(self.args.num_steps)
        if self.args.mask_text:
            element["mask_text"] = True

    def check_response(self, response):
        if self.args.num_steps is not None and response.get("num_steps") != self.args.num_steps:
            raise ServerMismatch(f"asked num_steps={self.args.num_steps}, server says {response.get('num_steps')}")
        if self.args.mask_text and not (response.get("mask_text") is True and response.get("prompt_mask_sum") == 0):
            raise ServerMismatch(f"asked mask_text, server says {response.get('mask_text')}, "
                                 f"prompt_mask_sum={response.get('prompt_mask_sum')}")


class ResetStreams:
    """Gives each (task, trial) the scene openpi's task-major loop builds at that trial's reset, in any order.

    Two things carry over from reset to reset inside one openpi env, and both are reproduced here:
      1. numpy's global random state. openpi seeds it once per task (env.seed(7) right after building the scene) and
         LIBERO's reset draws the fixture positions (stove, cabinet, ...) from it, so the state before trial k's reset
         is "seed 7, then k resets". The state after each reset is cached as the one for trial k+1, per suite and
         task; a state that isn't cached yet is rebuilt by resetting from the nearest earlier one.
      2. LIBERO's property samplers. BDDLBaseDomain creates object_property_initializers once in __init__, but every
         model load (the constructor and each hard reset) appends one more OpenCloseSampler / TurnOnOffSampler per
         (Open/Close/Turnon/Turnoff ...) line of the task's (:init), and _reset_internal samples all of them before
         the fixtures. So reset k of an env samples k+2 of them, and the random state after it, and the fixture
         positions, depend on how many resets that env has had. Of our suites only LIBERO-Spatial task 4 ("in the top
         drawer", (Open wooden_cabinet_1_top_region)) has such a line. Before each reset we set the list to the length
         openpi's env has at that trial (the samplers are identical and hold no state, so copies behave the same).
    Checked 2026-11-18 (runner-core): Spatial tasks 4 and 7 (trials 0-4) and Goal tasks 0 and 8 (trials 0-2), in
    trial-major, resumed (states rebuilt) and cached orders, give the same body positions and quaternions and the same
    agentview frame after the wait steps as openpi's order, bit for bit. Without step 2, Spatial task 4 was off by up
    to 1.5 cm from trial 1 on.
    """

    VERSION = 2  # cache layout; v1 states for tasks with property samplers were wrong

    def __init__(self, cache_dir, suite_name, seed):
        self.dir = pathlib.Path(cache_dir) / f"{suite_name}_seed{seed}_v{self.VERSION}"
        self.seed = seed

    def _path(self, task_id, trial):
        return self.dir / f"t{task_id}" / f"trial{trial:03d}.npz"

    def _save(self, task_id, trial):
        path = self._path(task_id, trial)
        if path.exists():
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        name, keys, pos, has_gauss, cached = np.random.get_state()
        tmp = path.with_name(f".{path.stem}.{os.getpid()}.npz")
        np.savez(tmp, keys=keys, pos=pos, has_gauss=has_gauss, cached=cached)
        os.replace(tmp, path)

    def _load(self, task_id, trial) -> bool:
        if trial == 0:
            np.random.seed(self.seed)
            return True
        path = self._path(task_id, trial)
        if not path.exists():
            return False
        d = np.load(path)
        np.random.set_state(("MT19937", d["keys"], int(d["pos"]), int(d["has_gauss"]), float(d["cached"])))
        return True

    @staticmethod
    def _match_samplers(env, trial):
        """Make the property-sampler list as long as in openpi's env right before reset number `trial`."""
        samplers = env.env.object_property_initializers
        if not hasattr(env, "_runner_samplers_per_load"):
            env._runner_samplers_per_load = len(samplers)  # read on a fresh env: the constructor loaded the model once
        m = env._runner_samplers_per_load
        if m == 0:
            return
        want = m * (1 + trial)
        if len(samplers) > want:
            del samplers[want:]
        while len(samplers) < want:
            samplers.extend(samplers[:m])

    def before_reset(self, env, task_id, trial) -> str:
        if self._load(task_id, trial):
            note = "seed" if trial == 0 else "cache"
        else:
            start = trial - 1
            while start > 0 and not self._path(task_id, start).exists():
                start -= 1
            self._load(task_id, start)
            for k in range(start, trial):
                self._match_samplers(env, k)
                env.reset()
                self._save(task_id, k + 1)
            note = f"rebuilt from trial {start} ({trial - start} resets)"
        self._match_samplers(env, trial)
        return note

    def after_reset(self, task_id, trial):
        self._save(task_id, trial + 1)


def clean_pairs(log_path, label, suite):
    """(task_id, trial) pairs of this label and suite that already have a JSON line without an error."""
    done = set()
    if not log_path.exists():
        return done
    for line in open(log_path, encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue  # a line cut short when a client was killed
        if r.get("label") == label and r.get("suite") == suite and r.get("error") is None:
            done.add((r["task_id"], r["trial"]))
    return done


def save_inputs(out, label, task_id, trial, element):
    """The exact images and fields of one request, for checking a blackout or a camera change by eye."""
    d = out / "inputs"
    d.mkdir(parents=True, exist_ok=True)
    stem = f"{label}_t{task_id}_trial{trial:02d}_call0"
    imageio.imwrite(d / f"{stem}_table.png", element["observation/image"])
    imageio.imwrite(d / f"{stem}_wrist.png", element["observation/wrist_image"])
    meta = {k: v for k, v in element.items() if not k.startswith("observation/")}
    meta["observation/state"] = element["observation/state"]
    meta["image_shapes"] = [list(element["observation/image"].shape), list(element["observation/wrist_image"].shape)]
    meta["image_dtype"] = str(element["observation/image"].dtype)
    with open(d / f"{stem}.json", "w") as f:
        json.dump(meta, f, default=_json_default, ensure_ascii=False, indent=1)


def _json_default(o):
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, np.generic):
        return o.item()
    return str(o)


def _get_env(task, resolution, seed):
    bddl = pathlib.Path(get_libero_path("bddl_files")) / task.problem_folder / task.bddl_file
    env = OffScreenRenderEnv(bddl_file_name=bddl, camera_heights=resolution, camera_widths=resolution)
    env.seed(seed)  # openpi: the seed affects object positions even with a fixed initial state
    return env, task.language


def _quat2axisangle(quat):
    """Copied from openpi's examples/libero/main.py (itself from robosuite)."""
    if quat[3] > 1.0:
        quat[3] = 1.0
    elif quat[3] < -1.0:
        quat[3] = -1.0
    den = np.sqrt(1.0 - quat[3] * quat[3])
    if math.isclose(den, 0.0):
        return np.zeros(3)
    return (quat[:3] * 2.0 * math.acos(quat[3])) / den


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    run(tyro.cli(Args))
