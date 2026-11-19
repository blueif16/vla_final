"""Run stage1/plan.yaml unattended: every condition through stage1/run_libero.py, two clients at a time.

(Named run_queue.py, not queue.py: a file called queue.py in stage1/ would replace Python's own `queue` module for every
script started from this folder, and run_libero.py's libraries import it.)

What it does:
  - starts our server (settings.server_cmd, stage1/serve_policy.py) on the port only if nothing listens there, waits
    for /healthz, restarts it if it dies (settings.server_restarts), and stops it at the end;
  - sources settings.gpu_env (stage1/gpu_env.sh) before the server and every client when that file exists;
  - runs the conditions in plan order, `clients` at a time, each in stage1/runs/<block>/<condition>/ with --resume, so a
    restart of the queue picks up where it stopped;
  - checks a condition's prerequisites (prompt file and key, scene) right before launching it; a missing one gives
    "ERROR missing ..." and the condition is tried once more at the end;
  - a condition with `run_if: {condition: X, min_rate: r}` waits until X has finished (the free client takes the next
    condition meanwhile), then runs only if X's own-task success rate is at least r; otherwise it gets the status
    "skipped_rule" and the event "INFO skipped <block>/<cond> rule ...", and is never retried (added 2026-11-19 for
    exp4's 75 deg, Shiran's decision);
  - the early check's time flag compares a condition's first episodes with what the measured costs give for the steps
    they actually ran (settings.time_check), so long, failing episodes alone don't make a condition "off";
  - a client that crashes (or stalls for settings.stall_minutes) is relaunched once, then "ERROR" and the queue moves
    on; a client that stops because the server failed (exit 3, nothing logged) is relaunched after the server is
    healthy again, up to settings.server_restarts times;
  - a line starting with SLOW in the events log pauses the queue: running clients are stopped (their unfinished
    episodes are rerun later, no retry is counted), "PAUSED" is written, and nothing runs until a line starting with
    RESUME appears after it. The queue writes SLOW itself when the mean model call over the latest GUARD_WINDOW_CALLS
    calls (20) of a running condition is above GUARD_MAX_CALL_S (1.0 s; both from stage1/gpu_env.sh); an outside
    guard (stage1/gpu_guard.py) may write it too;
  - before starting its server it waits while the card already uses more than GPU_MAX_USED_BEFORE_SERVER_MIB
    (stage1/gpu_env.sh), the same refusal as stage1/start_server.sh;
  - SIGTERM / SIGINT: stops the clients and its own server, writes "STOPPED", exits.

Events (stage1/runs/queue/events.log), one line each, first word = kind:
  EARLY <block>/<cond> n=10 succ=k/10 s/ep=.. verdict=ok|off [why=..] expect=.. planned_s/ep=.. [expected_s/ep=..]
  DONE <block>/<cond> n=.. succ=k/n s/ep=.. client_h=.. planned_h=.. [followed=k/n] [errors=..]
  BLOCK_DONE <block> ...      ERROR ...      PAUSED ... / RESUMED      INFO ...      STOPPED ...      QUEUE_DONE
Status: stage1/runs/queue/status.json (rewritten every few seconds).

Run from the repo root in the LIBERO client venv (any Python 3.8+ with PyYAML):
    nohup ~/openpi/examples/libero/.venv/bin/python stage1/run_queue.py > stage1/runs/queue/queue.out 2>&1 &
Options: --plan FILE, --only BLOCK[/COND] (repeatable), --dry-run (print the commands and prerequisites, run nothing).
"""

import argparse
import datetime
import json
import os
import pathlib
import shlex
import signal
import socket
import subprocess
import sys
import time
import urllib.request

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUNS = ROOT / "stage1" / "runs"  # --runs-dir changes it (tests)
EXIT_SERVER = 3  # run_libero.py: the server failed or didn't run a request as asked
POLL_S = 5
FINAL = ("done", "error", "skipped_rule")  # a condition in one of these states won't run again in this queue
WAIT = "wait"  # run_if_gate: the condition it depends on hasn't finished yet


def expected_s(r, settings):
    """Expected wall seconds of one logged episode from the measured costs (settings.time_check), or None.

    overhead (scene built for this episode, or reused) + the cost of a run to the step limit, scaled by the steps this
    episode actually ran (wait steps included)."""
    tc = settings.get("time_check") or {}
    fail = (tc.get("failure_s") or {}).get(r.get("suite"))
    if fail is None or r.get("steps") is None or r.get("max_steps") is None:
        return None
    wait = r.get("num_steps_wait")
    wait = 10 if wait is None else wait
    over = (tc.get("overhead_s") or {}).get("built" if r.get("env_built_for_episode", True) else "reused", 0.0)
    return float(over) + float(fail) * (r["steps"] + wait) / (r["max_steps"] + wait)


def now():
    return datetime.datetime.now()


def expand(p):
    return os.path.expanduser(str(p))


class Condition:
    def __init__(self, block, c, settings):
        self.block = block["name"]
        self.name = c["name"]
        self.key = f"{self.block}/{self.name}"
        self.suite = c["suite"]
        self.task_ids = c.get("task_ids")
        self.trials = int(c["trials_per_task"])
        self.n_tasks = len(self.task_ids) if self.task_ids is not None else 10
        self.total = self.n_tasks * self.trials
        self.args = dict(settings.get("defaults") or {})
        self.args.update((settings.get("suite_defaults") or {}).get(self.suite) or {})
        self.args.update(c.get("args") or {})
        self.args.setdefault("rng_cache", settings.get("rng_cache", "stage1/runs/rng_cache"))
        exp = c.get("expect", "none")
        self.expect = None if exp in (None, "none") else (float(exp[0]), float(exp[1]))
        self.compare = c.get("compare")
        self.run_if = c.get("run_if")  # {condition: name or block/name, min_rate: x}, checked by Plan
        if self.run_if is not None:
            ref = str(self.run_if["condition"])
            self.run_if_key = ref if "/" in ref else f"{self.block}/{ref}"
            self.run_if_min = float(self.run_if["min_rate"])
        self.planned_h = c.get("planned_h")  # filled in by Plan when missing
        self.out_dir = RUNS / self.block / self.name
        self.status = "pending"  # pending, running, done, error, skipped
        self.attempts = 0  # crashes (and runs that left errored episodes)
        self.server_retries = 0
        self.skip_reason = None
        self.started = None
        self.finished = None

    @property
    def log_path(self):
        return self.out_dir / "episodes.jsonl"

    def records(self):
        """Latest clean record per (task, trial), and the pairs that have only errored records."""
        clean, errored = {}, set()
        if not self.log_path.exists():
            return clean, errored
        for line in open(self.log_path, encoding="utf-8"):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("label") != self.name or r.get("suite") != self.suite:
                continue
            pair = (r["task_id"], r["trial"])
            if r.get("error") is None:
                clean[pair] = r
            else:
                errored.add(pair)
        return clean, errored - set(clean)

    def command(self, settings, port):
        cmd = [expand(settings["client_python"]), "stage1/run_libero.py", "--port", str(port), "--label", self.name,
               "--task-suite-name", self.suite, "--num-trials-per-task", str(self.trials),
               "--out-dir", str(self.out_dir)]
        if self.task_ids is not None:
            cmd += ["--task-ids"] + [str(t) for t in self.task_ids]
        for k, v in self.args.items():
            flag = "--" + k.replace("_", "-")
            if v is None or v is False:
                continue
            if v is True:
                cmd.append(flag)
            elif isinstance(v, (list, tuple)):
                cmd += [flag] + [str(x) for x in v]
            else:
                cmd += [flag, str(v)]
        return cmd


class Plan:
    def __init__(self, path, only=None):
        data = yaml.safe_load(open(path, encoding="utf-8"))
        self.settings = data["settings"]
        self.blocks = []
        self.conditions = []
        self.by_key = {}  # every condition in the file, also those --only leaves out (run_if may name them)
        clients = int(self.settings.get("clients", 2))
        for b in data["blocks"]:
            conds = [Condition(b, c, self.settings) for c in b["conditions"]]
            self.by_key.update((c.key, c) for c in conds)
            if only:
                conds = [c for c in conds if c.block in only or c.key in only]
            if not conds:
                continue
            block_eps = sum(c.total for c in conds)
            given = sum(float(c.planned_h) for c in conds if c.planned_h is not None)
            rest_eps = sum(c.total for c in conds if c.planned_h is None)
            for c in conds:
                if c.planned_h is None:
                    c.planned_h = max(float(b["planned_h"]) - given, 0.0) * c.total / max(rest_eps, 1)
                c.planned_h = float(c.planned_h)
                c.planned_s_ep = c.planned_h * 3600 * clients / c.total
            self.blocks.append({"name": b["name"], "planned_h": float(b["planned_h"]), "episodes": block_eps,
                                "conditions": conds})
            self.conditions += conds
        for c in self.by_key.values():
            if c.run_if is not None:
                if c.run_if_key not in self.by_key:
                    raise SystemExit(f"{c.key}: run_if names {c.run_if_key}, which isn't in {path}")
                if c.run_if_key == c.key:
                    raise SystemExit(f"{c.key}: run_if names itself")


class Queue:
    def __init__(self, plan, dry_run=False):
        self.plan = plan
        self.s = plan.settings
        self.port = int(self.s.get("port", 8011))
        self.clients = int(self.s.get("clients", 2))
        self.dry_run = dry_run
        self.qdir = RUNS / "queue"
        self.qdir.mkdir(parents=True, exist_ok=True)
        self.events_path = self.qdir / "events.log"
        self.status_path = self.qdir / "status.json"
        self.events_path.touch()
        self.events_offset = self.events_path.stat().st_size  # SLOW / RESUME lines are read from here on
        self.server = None  # our own server process, if we started one
        self.server_starts = 0
        self.warned_gpu = False
        self.max_call_s, self.window_calls = self._guard_limits()
        self.running = {}  # key -> (Condition, Popen, log file, launch time, last size, last growth time)
        self.stop = False
        self.paused = False
        self.started = now()
        self.latency_since = self.started.isoformat(timespec="seconds")  # calls before this don't count
        self.past = self._past_events()

    # ---------------------------------------------------------------- events
    def _past_events(self):
        past = set()
        for line in open(self.events_path, encoding="utf-8"):
            parts = line.split()
            if len(parts) >= 2 and parts[0] in ("EARLY", "DONE", "BLOCK_DONE"):
                past.add((parts[0], parts[1]))
        return past

    def event(self, line):
        line = f"{line} at={now().isoformat(timespec='seconds')}"
        if self.dry_run:
            print(line, flush=True)
            return
        with open(self.events_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        print(line, flush=True)

    def new_control_lines(self):
        with open(self.events_path, encoding="utf-8") as f:
            f.seek(self.events_offset)
            text = f.read()
            self.events_offset = f.tell()
        return [l for l in text.splitlines() if l.startswith("SLOW") or l.startswith("RESUME")]

    # ---------------------------------------------------------------- server
    def _shell(self, cmd):
        gpu_env = ROOT / self.s.get("gpu_env", "stage1/gpu_env.sh")
        prefix = f"source {shlex.quote(str(gpu_env))} && " if gpu_env.exists() else ""
        return ["bash", "-c", prefix + cmd]

    def port_busy(self):
        with socket.socket() as sock:
            sock.settimeout(2)
            return sock.connect_ex(("127.0.0.1", self.port)) == 0

    def healthy(self):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/healthz", timeout=5) as r:
                return r.status == 200
        except Exception:
            return False

    def _guard_limits(self):
        """Mean model-call time that counts as slow, and over how many calls (gpu_env.sh, else plan settings)."""
        try:
            out = subprocess.run(self._shell("echo ${GUARD_MAX_CALL_S:-} ${GUARD_WINDOW_CALLS:-}"),
                                 capture_output=True, text=True, timeout=30).stdout.split()
        except Exception:
            out = []
        limit = float(out[0]) if len(out) > 0 else float(self.s.get("max_call_s", 1.0))
        window = int(out[1]) if len(out) > 1 else int(self.s.get("window_calls", 20))
        return limit, window

    def latency_check(self, c, clean):
        """Write SLOW (which pauses the queue) when this run's latest model calls are slow on average."""
        recent = sorted((r for r in clean.values() if (r.get("end_time") or "") >= self.latency_since),
                        key=lambda r: r["end_time"], reverse=True)
        calls, secs = 0, 0.0
        for r in recent:
            calls += r.get("calls") or 0
            secs += (r.get("infer_s_mean") or 0.0) * (r.get("calls") or 0)
            if calls >= self.window_calls:
                break
        if calls >= self.window_calls and secs / calls > self.max_call_s:
            self.event(f"SLOW reason=call_mean {c.key} mean={secs / calls:.3f}s over {calls} calls "
                       f"(limit {self.max_call_s}s, GUARD_MAX_CALL_S)")

    def gpu_used_over_limit(self):
        """(used MiB, limit) when the card already uses more than gpu_env.sh's GPU_MAX_USED_BEFORE_SERVER_MIB."""
        try:
            limit = subprocess.run(self._shell("echo ${GPU_MAX_USED_BEFORE_SERVER_MIB:-}"), capture_output=True,
                                   text=True, timeout=30).stdout.strip()
            if not limit:
                return None
            used = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                  capture_output=True, text=True, timeout=30).stdout.split()[0]
            return (int(used), int(limit)) if int(used) > int(limit) else None
        except Exception:
            return None

    def start_server(self):
        cmd = self.s["server_cmd"].format(port=self.port)
        log = open(self.qdir / "server.log", "a")
        log.write(f"\n==== {now().isoformat(timespec='seconds')} {cmd}\n")
        log.flush()
        self.server = subprocess.Popen(self._shell(cmd), cwd=str(ROOT), stdout=log, stderr=subprocess.STDOUT,
                                       start_new_session=True)
        self.event(f"INFO server starting pid={self.server.pid} cmd={cmd!r}")
        deadline = time.time() + 60 * float(self.s.get("server_start_timeout_min", 20))
        while time.time() < deadline and not self.stop:
            if self.server.poll() is not None:
                self.event(f"ERROR server exited while starting (code {self.server.returncode}); see "
                           f"{self.qdir}/server.log")
                self.server = None
                return False
            if self.healthy():
                self.event("INFO server healthy")
                return True
            time.sleep(POLL_S)
        if not self.stop:
            self.event("ERROR server did not become healthy in time")
        return False

    def stop_server(self):
        if self.server is None or self.server.poll() is not None:
            return
        try:
            os.killpg(self.server.pid, signal.SIGTERM)
            self.server.wait(timeout=60)
        except Exception:
            try:
                os.killpg(self.server.pid, signal.SIGKILL)
            except Exception:
                pass
        self.event("INFO server stopped")

    def ensure_server(self):
        """True when a healthy server listens on the port; starts or restarts ours when needed."""
        if self.healthy():
            return True
        if self.server is not None and self.server.poll() is None:
            return False  # ours is still loading
        if self.port_busy():
            return False  # someone else's, not answering yet
        if self.server_starts > self.restart_limit:
            return False
        over = self.gpu_used_over_limit()
        if over:  # same refusal as gpu-doctor's start_server.sh: the model would spill into shared memory
            if not self.warned_gpu:
                self.event(f"ERROR GPU already uses {over[0]} MiB > {over[1]} MiB before our server; waiting "
                           "(GPU_MAX_USED_BEFORE_SERVER_MIB, stage1/gpu_env.sh)")
                self.warned_gpu = True
            return False
        self.warned_gpu = False
        if self.server_starts > 0:
            self.event(f"ERROR server not running; restart {self.server_starts}/{self.restart_limit}")
        self.server_starts += 1
        return self.start_server()

    @property
    def restart_limit(self):
        return int(self.s.get("server_restarts", 3))

    def server_given_up(self):
        return self.server_starts > self.restart_limit and not self.healthy()

    # ---------------------------------------------------------------- prerequisites
    def missing(self, c):
        a = c.args
        if a.get("prompt_file"):
            path = ROOT / a["prompt_file"]
            if not path.exists():
                return f"missing {a['prompt_file']}"
            try:
                data = yaml.safe_load(open(path, encoding="utf-8"))
                tasks = {int(k): v for k, v in data["tasks"].items()}
                ids = c.task_ids if c.task_ids is not None else range(10)
                lacking = [t for t in ids if not (tasks.get(t) or {}).get(a["prompt_key"])]
                if lacking:
                    return f"missing key {a['prompt_key']} for tasks {lacking} in {a['prompt_file']}"
            except Exception as e:
                return f"missing (unreadable) {a['prompt_file']}: {e!r}"
        if a.get("scene"):
            if not (ROOT / "stage1" / "perturb.py").exists():
                return "missing stage1/perturb.py"
            code = ("import sys, json; sys.path.insert(0, 'stage1'); import perturb; "
                    f"s = perturb.load_spec({a['scene']!r}); "
                    "print('TASK_IDS', json.dumps(perturb.task_ids(s) if hasattr(perturb, 'task_ids') else None))")
            try:
                r = subprocess.run(self._shell(shlex.join([expand(self.s["client_python"]), "-c", code])),
                                   cwd=str(ROOT), env=self.client_env(), capture_output=True, text=True, timeout=300)
            except subprocess.TimeoutExpired:
                return f"missing scene {a['scene']}: load_spec timed out"
            if r.returncode != 0:
                tail = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["?"]
                return f"missing scene {a['scene']}: load_spec failed: {tail[0][:200]}"
            ids = [json.loads(l.split(None, 1)[1]) for l in r.stdout.splitlines() if l.startswith("TASK_IDS")]
            if ids and ids[0] is not None and c.task_ids is not None and not set(c.task_ids) <= set(ids[0]):
                return f"missing scene {a['scene']} for tasks {sorted(set(c.task_ids) - set(ids[0]))} (spec: {ids[0]})"
            if ids and ids[0] is not None and c.task_ids is None:
                # the spec holds only for these tasks; keep the planned time per episode
                c.task_ids = [int(t) for t in ids[0]]
                c.n_tasks = len(c.task_ids)
                c.total = c.n_tasks * c.trials
                c.planned_h = c.planned_s_ep * c.total / 3600 / self.clients
                self.event(f"INFO {c.key} scene {a['scene']} runs on tasks {c.task_ids} ({c.total} episodes)")
        return None

    def run_if_gate(self, c):
        """None = no rule or the rule is met (launch); WAIT = the condition it depends on hasn't finished;
        any other string = why the rule says don't run it (the condition is then skipped for good)."""
        if c.run_if is None:
            return None
        ref = self.plan.by_key[c.run_if_key]
        in_queue = ref in self.plan.conditions
        if in_queue and ref.status in ("pending", "running"):
            return WAIT
        clean, _ = ref.records()
        n = len(clean)
        finished = n >= ref.total or (in_queue and ref.status == "done" and n > 0)
        if not finished:
            state = ref.status if in_queue else "not in this queue (--only)"
            return f"not_evaluated: {ref.key} has {n}/{ref.total} clean episodes ({state})"
        succ = sum(bool(r.get("success")) for r in clean.values())
        rate = succ / n
        if rate >= c.run_if_min:
            self.event(f"INFO run_if met for {c.key}: {ref.key} succ={succ}/{n} rate={rate:.2f} >= {c.run_if_min}")
            return None
        return f"{ref.key} succ={succ}/{n} rate={rate:.2f} < min_rate={c.run_if_min}"

    def skip_by_rule(self, c, why):
        c.status, c.skip_reason = "skipped_rule", f"run_if: {why}"
        c.finished = now().isoformat(timespec="seconds")
        self.event(f"INFO skipped {c.key} rule run_if: {why}")
        self.block_done(final=FINAL)

    def client_env(self):
        env = dict(os.environ)
        ce = self.s.get("client_env") or {}
        extra = expand(ce.get("PYTHONPATH_append", ""))
        if extra:
            env["PYTHONPATH"] = (env.get("PYTHONPATH", "") + os.pathsep + extra).strip(os.pathsep)
        for k, v in ce.items():
            if k != "PYTHONPATH_append":
                env[k] = expand(v)
        return env

    # ---------------------------------------------------------------- clients
    def launch(self, c):
        c.out_dir.mkdir(parents=True, exist_ok=True)
        cmd = c.command(self.s, self.port)
        log = open(c.out_dir / "client.log", "a")
        log.write(f"\n==== {now().isoformat(timespec='seconds')} {shlex.join(cmd)}\n")
        log.flush()
        proc = subprocess.Popen(self._shell(shlex.join(cmd)), cwd=str(ROOT), env=self.client_env(), stdout=log,
                                stderr=subprocess.STDOUT, start_new_session=True)
        size = c.log_path.stat().st_size if c.log_path.exists() else 0
        self.running[c.key] = [c, proc, log, time.time(), size, time.time()]
        c.status = "running"
        c.started = c.started or now().isoformat(timespec="seconds")
        self.event(f"INFO launch {c.key} pid={proc.pid} attempt={c.attempts + 1}")

    def kill(self, key, why):
        c, proc, log, *_ = self.running.pop(key)
        if proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=30)
            except Exception:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait(timeout=30)
                except Exception:
                    pass
        log.close()
        self.event(f"INFO stopped {c.key} ({why})")
        return c

    def check_clients(self):
        for key in list(self.running):
            c, proc, log, t_launch, size, t_grow = self.running[key]
            cur = c.log_path.stat().st_size if c.log_path.exists() else 0
            if cur != size:
                self.running[key][4], self.running[key][5] = cur, time.time()
                self.latency_check(c, c.records()[0])
            self.early_check(c)
            code = proc.poll()
            if code is None:
                if time.time() - self.running[key][5] > 60 * float(self.s.get("stall_minutes", 20)):
                    self.kill(key, "stalled")
                    self.after_failure(c, "stalled (no episode logged for "
                                          f"{self.s.get('stall_minutes', 20)} min)")
                continue
            self.running.pop(key)
            log.close()
            clean, errored = c.records()
            if code == 0 and len(clean) >= c.total:
                self.finish(c)
            elif code == 0:
                c.attempts += 1
                if c.attempts < 2:
                    self.event(f"INFO {c.key} left {len(errored)} errored episodes; rerunning them once")
                    c.status = "pending"
                else:
                    self.event(f"ERROR {c.key} {len(errored)} episodes errored twice; counted apart, not as failures")
                    self.finish(c)
            elif code == EXIT_SERVER:
                c.server_retries += 1
                if c.server_retries > int(self.s.get("server_restarts", 3)):
                    self.event(f"ERROR {c.key} the server could not run it (exit 3 x{c.server_retries}); see "
                               f"{c.out_dir}/client.log")
                    c.status = "error"
                    c.finished = now().isoformat(timespec="seconds")
                    self.block_done(final=FINAL)
                else:
                    self.event(f"INFO {c.key} stopped on a server problem; relaunching when the server is healthy")
                    c.status = "pending"
            else:
                self.after_failure(c, f"client exited with code {code}")

    def after_failure(self, c, why):
        c.attempts += 1
        if c.attempts < 2:
            self.event(f"INFO {c.key} {why}; retrying once")
            c.status = "pending"
        else:
            self.event(f"ERROR {c.key} {why} twice; moving on (see {c.out_dir}/client.log)")
            c.status = "error"
            c.finished = now().isoformat(timespec="seconds")
            self.block_done(final=FINAL)

    # ---------------------------------------------------------------- checks
    @staticmethod
    def stats(recs):
        n = len(recs)
        succ = sum(bool(r.get("success")) for r in recs)
        followed = [r.get("followed") for r in recs if r.get("followed") is not None]
        walls = [r["wall_s"] for r in recs if r.get("wall_s") is not None]
        s_ep = sum(walls) / len(walls) if walls else None
        return n, succ, followed, s_ep, sum(walls)

    def early_check(self, c):
        n_early = int(self.s.get("early_n", 10))
        if c.total < n_early or ("EARLY", c.key) in self.past:
            return
        clean, _ = c.records()
        if len(clean) < n_early:
            return
        first = sorted(clean.values(), key=lambda r: r.get("end_time") or "")[:n_early]
        n, succ, followed, s_ep, _ = self.stats(first)
        why = []
        if c.expect is not None and not (c.expect[0] <= succ / n <= c.expect[1]):
            why.append(f"success {succ}/{n} outside {c.expect[0]:.2f}-{c.expect[1]:.2f}")
        # time: against the measured costs for the steps these episodes ran (settings.time_check), else the plan
        timed = [r for r in first if r.get("wall_s") is not None]
        exps = [expected_s(r, self.s) for r in timed]
        expected = sum(exps) / len(exps) if exps and None not in exps else None
        factor = float(self.s.get("slow_factor", 1.3))
        if s_ep is not None and expected is not None:
            if s_ep > expected * factor:
                why.append(f"s/ep {s_ep:.1f} > {factor}x expected {expected:.1f} for the steps run")
        elif s_ep is not None and s_ep > c.planned_s_ep * factor:
            why.append(f"s/ep {s_ep:.1f} > {factor}x plan {c.planned_s_ep:.1f}")
        line = (f"EARLY {c.key} n={n} succ={succ}/{n} s/ep={s_ep:.1f} verdict={'off' if why else 'ok'}"
                if s_ep is not None else f"EARLY {c.key} n={n} succ={succ}/{n} s/ep=? verdict=ok")
        if why:
            line += " why=" + ";".join(w.replace(" ", "_") for w in why)
        if followed:
            line += f" followed={sum(followed)}/{len(followed)}"
        exp = "none" if c.expect is None else f"{c.expect[0]:.2f}-{c.expect[1]:.2f}"
        line += f" expect={exp} planned_s/ep={c.planned_s_ep:.1f}"
        if expected is not None:
            line += f" expected_s/ep={expected:.1f}"
        self.event(line)
        self.past.add(("EARLY", c.key))

    def finish(self, c):
        c.status = "done"
        c.finished = now().isoformat(timespec="seconds")
        clean, errored = c.records()
        if ("DONE", c.key) not in self.past:
            n, succ, followed, s_ep, wall = self.stats(list(clean.values()))
            line = (f"DONE {c.key} n={n} succ={succ}/{n} s/ep={(s_ep or 0):.1f} client_h={wall / 3600:.2f} "
                    f"planned_h={c.planned_h:.2f}")
            if followed:
                line += f" followed={sum(followed)}/{len(followed)}"
            if errored:
                line += f" errors={len(errored)}"
            self.event(line)
            self.past.add(("DONE", c.key))
        self.block_done(final=FINAL)

    def block_done(self, final):
        for b in self.plan.blocks:
            if ("BLOCK_DONE", b["name"]) in self.past:
                continue
            if all(x.status in final for x in b["conditions"]):
                states = " ".join(f"{x.name}={x.status}" for x in b["conditions"])
                self.event(f"BLOCK_DONE {b['name']} {states}")
                self.past.add(("BLOCK_DONE", b["name"]))

    # ---------------------------------------------------------------- status
    def write_status(self, state):
        conds, remaining_h = [], 0.0
        for c in self.plan.conditions:
            clean, errored = c.records()
            n, succ, followed, s_ep, wall = self.stats(list(clean.values()))
            s_use = s_ep if s_ep is not None else c.planned_s_ep
            projected_h = 0.0 if c.status == "skipped_rule" else c.total * s_use / 3600 / self.clients
            if c.status in ("pending", "running"):
                remaining_h += max(c.total - n, 0) * s_use / 3600 / self.clients
            conds.append({
                "block": c.block, "condition": c.name, "suite": c.suite, "status": c.status,
                "done": n, "total": c.total, "errored": len(errored), "successes": succ,
                "followed": (sum(followed) if followed else None), "s_per_ep": (round(s_ep, 1) if s_ep else None),
                "planned_s_per_ep": round(c.planned_s_ep, 1), "projected_h": round(projected_h, 2),
                "planned_h": round(c.planned_h, 2), "attempts": c.attempts, "skip_reason": c.skip_reason,
                "started": c.started, "finished": c.finished,
            })
        blocks = []
        for b in self.plan.blocks:
            mine = [x for x in conds if x["block"] == b["name"]]
            blocks.append({"block": b["name"], "planned_h": b["planned_h"],
                           "projected_h": round(sum(x["projected_h"] for x in mine), 2),
                           "done": sum(x["done"] for x in mine), "total": sum(x["total"] for x in mine)})
        status = {
            "updated": now().isoformat(timespec="seconds"), "state": state, "started": self.started.isoformat(
                timespec="seconds"), "port": self.port, "own_server_pid": self.server.pid if self.server else None,
            "running": list(self.running), "planned_h_total": round(sum(b["planned_h"] for b in blocks), 2),
            "projected_h_total": round(sum(b["projected_h"] for b in blocks), 2),
            "remaining_h": round(remaining_h, 2),
            "eta": (now() + datetime.timedelta(hours=remaining_h)).isoformat(timespec="minutes"),
            "blocks": blocks, "conditions": conds,
        }
        tmp = self.status_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(status, indent=1, ensure_ascii=False))
        os.replace(tmp, self.status_path)

    # ---------------------------------------------------------------- main loop
    def handle_signal(self, signum, _frame):
        self.stop = True

    def pause(self, line):
        self.paused = True
        for key in list(self.running):
            c, proc = self.running[key][0], self.running[key][1]
            if proc.poll() == 0:  # finished cleanly just before the pause: count it
                self.running.pop(key)[2].close()
                clean, _ = c.records()
                if len(clean) >= c.total:
                    self.finish(c)
                    continue
            elif key in self.running:
                # still running, or stopped by whoever wrote SLOW: not the client's fault, no attempt counted;
                # its unfinished episode is simply rerun on resume
                self.kill(key, "paused")
            c.status = "pending"
        for c in self.plan.conditions:
            if c.status == "running":
                c.status = "pending"
        self.event(f"PAUSED after: {line.strip()[:200]} (write a line starting with RESUME to continue)")

    def run(self):
        signal.signal(signal.SIGTERM, self.handle_signal)
        signal.signal(signal.SIGINT, self.handle_signal)
        for c in self.plan.conditions:  # conditions finished in an earlier run of the queue
            clean, errored = c.records()
            if len(clean) >= c.total:
                c.status = "done"
                if ("DONE", c.key) not in self.past:
                    self.finish(c)
        if self.dry_run:
            for c in self.plan.conditions:
                why = self.missing(c)
                print(c.key, c.status, f"{c.total} eps, planned {c.planned_h:.2f} h ({c.planned_s_ep:.1f} s/ep)",
                      "|", why or "ready")
                if c.run_if is not None:
                    gate = self.run_if_gate(c)
                    print(f"    run_if {c.run_if_key} min_rate={c.run_if_min}:",
                          "waits for it" if gate == WAIT else ("would run" if gate is None else f"would skip ({gate})"))
                print("   ", shlex.join(c.command(self.s, self.port)))
            print(f"planned_h total {sum(b['planned_h'] for b in self.plan.blocks):.2f} "
                  f"({', '.join(b['name'] + ' ' + format(b['planned_h'], '.2f') for b in self.plan.blocks)})")
            return
        self.event(f"INFO queue start pid={os.getpid()} conditions={len(self.plan.conditions)}")
        if self.port_busy():
            self.event(f"INFO port {self.port} already in use; using that server (not ours, won't stop it)")
        else:
            self.ensure_server()
        second_chance = False
        while not self.stop:
            for line in self.new_control_lines():
                if line.startswith("SLOW") and not self.paused:
                    self.pause(line)
                elif line.startswith("RESUME") and self.paused:
                    self.paused = False
                    self.latency_since = now().isoformat(timespec="seconds")
                    self.event("RESUMED")
            if self.paused:
                self.write_status("paused")
                time.sleep(POLL_S)
                continue
            self.check_clients()
            pending = [c for c in self.plan.conditions if c.status == "pending"]
            if pending and len(self.running) < self.clients:
                if self.ensure_server():
                    for c in pending:
                        if len(self.running) >= self.clients:
                            break
                        gate = self.run_if_gate(c)
                        if gate == WAIT:
                            continue  # the condition it depends on is still pending or running; take the next
                        if gate is not None:
                            self.skip_by_rule(c, gate)
                            continue
                        why = self.missing(c)
                        if why:
                            c.status, c.skip_reason = "skipped", why
                            self.event(f"ERROR {why} for {c.key}; skipped (checked again at the end)")
                            continue
                        self.launch(c)
                elif self.server_given_up() and not self.running:
                    self.event("ERROR server can't be started; stopping the queue")
                    self.write_status("server-failed")
                    break
            if not self.running and not any(c.status == "pending" for c in self.plan.conditions):
                skipped = [c for c in self.plan.conditions if c.status == "skipped"]
                if skipped and not second_chance:
                    second_chance = True
                    for c in skipped:
                        if not self.missing(c):
                            c.status = "pending"
                            self.event(f"INFO {c.key} prerequisites now present; running it")
                    continue
                self.block_done(final=FINAL + ("skipped",))
                self.write_status("done")
                self.event("QUEUE_DONE")
                break
            self.write_status("running")
            time.sleep(POLL_S)
        if self.stop:
            for key in list(self.running):
                c = self.kill(key, "queue stopped")
                c.status = "pending"
            self.write_status("stopped")
            self.event("STOPPED by signal")
        self.stop_server()


def main():
    global RUNS
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", default=str(ROOT / "stage1" / "plan.yaml"))
    ap.add_argument("--only", action="append", help="block or block/condition (repeatable)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--runs-dir", default=str(RUNS), help="where condition folders and queue/ go (tests)")
    a = ap.parse_args()
    RUNS = pathlib.Path(a.runs_dir).resolve()
    os.chdir(ROOT)
    Queue(Plan(a.plan, a.only), dry_run=a.dry_run).run()


if __name__ == "__main__":
    main()
