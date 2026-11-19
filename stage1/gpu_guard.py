"""Watch a live LIBERO run and stop its clients when the model calls get slow, before slow calls turn into dropped
connections and errored episodes (repro attempt 1, 2026-11-18: 0.2 s -> 7 s per call from ~20:35 when the card's
memory spilled into system RAM, and the websocket dropped at 20:43:54).

    python3 stage1/gpu_guard.py --events stage1/runs/queue/events.log \
        --watch stage1/runs/repro/spatial/episodes.jsonl stage1/runs/repro/goal/episodes.jsonl \
        --pids 1234 5678

Every --interval seconds it reads the episodes appended since it started and stops the clients (SIGTERM to each
client's process group, SIGKILL 10 s later), after appending one line to --events, when:
  - call_mean: the mean model call over the most recent episodes holding at least GUARD_WINDOW_CALLS calls (20) is
    above GUARD_MAX_CALL_S (1.0 s). Healthy here: 0.150 s with one client, 0.20-0.26 s with two;
  - stall: no episode has been logged for GUARD_STALL_S (300 s). The longest healthy episode we measured is 55 s
    (a 300-step Goal timeout with two clients);
  - episode_error: an episode was logged with an error (the old runner logs every episode after a dropped
    connection as a failure with steps=0, so these rows are not results).
The line is: SLOW <time> reason=<...> <numbers> killed=<pids>. It also appends WARN <time> gpu_mem ... (no kill) when
nvidia-smi's used memory stays above GUARD_WARN_GPU_MIB for 3 samples in a row, at most every 10 minutes.
It exits 0 when every client has exited by itself, 1 after stopping them.
Thresholds come from stage1/gpu_env.sh; the flags override them. Python 3.8+, standard library only.
"""

import argparse
import collections
import datetime
import json
import os
import signal
import subprocess
import sys
import time


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def gpu_used_mib():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=20).stdout
        return int(out.split()[0])
    except Exception:
        return None


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    # a zombie child of ours still answers kill(0); check its state
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().split(")")[-1].split()[0] != "Z"
    except OSError:
        return False


def stop(pids):
    own = os.getpgid(0)
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for pid in pids:
            if not alive(pid):
                continue
            try:
                pg = os.getpgid(pid)
                if pg == pid and pg != own:
                    os.killpg(pg, sig)
                else:
                    os.kill(pid, sig)
            except ProcessLookupError:
                pass
        if sig == signal.SIGTERM:
            for _ in range(10):
                if not any(alive(p) for p in pids):
                    return
                time.sleep(1)


class Tail:
    """New complete lines of a file that may not exist yet, starting at its end when the guard starts."""

    def __init__(self, path):
        self.path = path
        self.pos = os.path.getsize(path) if os.path.exists(path) else 0
        self.buf = ""

    def lines(self):
        if not os.path.exists(self.path):
            return []
        size = os.path.getsize(self.path)
        if size < self.pos:  # truncated or replaced
            self.pos = 0
        if size == self.pos:
            return []
        with open(self.path, encoding="utf-8", errors="replace") as f:
            f.seek(self.pos)
            data = f.read()
            self.pos = f.tell()
        data = self.buf + data
        *full, self.buf = data.split("\n")
        return [l for l in full if l.strip()]


def main():
    env = os.environ
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--events", required=True, help="file to append SLOW/WARN lines to")
    ap.add_argument("--watch", nargs="+", required=True, help="episodes.jsonl files of the live run")
    ap.add_argument("--pids", nargs="+", type=int, required=True, help="client PIDs to stop")
    ap.add_argument("--interval", type=float, default=10.0)
    ap.add_argument("--max-call-s", type=float, default=float(env.get("GUARD_MAX_CALL_S", 1.0)))
    ap.add_argument("--window-calls", type=int, default=int(env.get("GUARD_WINDOW_CALLS", 20)))
    ap.add_argument("--stall-s", type=float, default=float(env.get("GUARD_STALL_S", 300)))
    ap.add_argument("--warn-gpu-mib", type=int, default=int(env.get("GUARD_WARN_GPU_MIB", 11000)))
    a = ap.parse_args()

    tails = [Tail(p) for p in a.watch]
    recent = collections.deque(maxlen=200)  # (calls, seconds in calls) per episode, newest last
    last_episode = time.time()
    high, last_warn = 0, 0.0
    print(f"{now()} guard: watching {a.watch}, clients {a.pids}, max call {a.max_call_s}s over {a.window_calls} "
          f"calls, stall {a.stall_s}s, warn above {a.warn_gpu_mib} MiB", flush=True)

    def event(line):
        with open(a.events, "a") as f:
            f.write(line + "\n")
        print(line, flush=True)

    def trip(reason, detail):
        gpu = gpu_used_mib()
        stop(a.pids)
        event(f"SLOW {now()} reason={reason} {detail} gpu_mib={gpu} killed={','.join(map(str, a.pids))}")
        sys.exit(1)

    while True:
        for t in tails:
            for line in t.lines():
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                last_episode = time.time()
                where = f"{os.path.dirname(t.path)} task={rec.get('task_id')} trial={rec.get('trial')}"
                if rec.get("error"):
                    trip("episode_error", f"{where} error={json.dumps(str(rec['error'])[:160])}")
                calls = int(rec.get("calls") or 0)
                if calls > 0:
                    recent.append((calls, calls * float(rec.get("infer_s_mean") or 0.0)))
        n, s = 0, 0.0
        for calls, secs in reversed(recent):
            n, s = n + calls, s + secs
            if n >= a.window_calls:
                break
        if n >= a.window_calls and s / n > a.max_call_s:
            trip("call_mean", f"mean_s={s / n:.3f} calls={n} limit_s={a.max_call_s}")

        if not any(alive(p) for p in a.pids):
            print(f"{now()} guard: all clients exited", flush=True)
            sys.exit(0)
        if time.time() - last_episode > a.stall_s:
            trip("stall", f"no_episode_for_s={time.time() - last_episode:.0f} limit_s={a.stall_s:.0f}")

        gpu = gpu_used_mib()
        high = high + 1 if (gpu is not None and gpu > a.warn_gpu_mib) else 0
        if high >= 3 and time.time() - last_warn > 600:
            event(f"WARN {now()} gpu_mem used_mib={gpu} above={a.warn_gpu_mib} for {high} samples "
                  f"(another GPU user? calls may slow down)")
            last_warn = time.time()
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
