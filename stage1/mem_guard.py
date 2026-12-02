"""Pause the stage 1 queue while the machine is short of memory, and let it continue when memory comes back.

Why: on 2026-11-19 at 04:22 the machine had ~2 GB available and swap at 7.8 of 8 GB (other jobs on the same
machine). Both LIBERO clients stalled for 20 minutes, twice; the queue counted those as failed attempts, gave up on
exp2/goal-natural and exp2/goal-chinese, and at 05:01 everything stopped (cause of that last stop not proven).

How: stage1/run_queue.py already pauses on any line starting with SLOW in its events log (it stops the clients, keeps
the server, counts no attempt, and reruns the unfinished episodes later) and continues on a line starting with RESUME.
This watcher only writes those two lines; it never touches the queue's processes.

  - SLOW when MemAvailable stays below PAUSE_BELOW_GIB for PAUSE_AFTER_S;
  - RESUME when MemAvailable stays above RESUME_ABOVE_GIB for RESUME_AFTER_S, and only if the latest SLOW line in
    the log is this watcher's own (so it never lifts a pause the queue wrote for slow model calls);
  - exits when the queue process is gone.

The thresholds are the lead's choice (2026-11-26), open: 2.5 GiB is just above the ~2 GB at which the clients stalled.

Run: setsid nohup python3 stage1/mem_guard.py > stage1/runs/queue/mem_guard.log 2>&1 < /dev/null &
"""
import datetime
import subprocess
import time
from pathlib import Path

EVENTS = Path(__file__).resolve().parent / "runs" / "queue" / "events.log"
PAUSE_BELOW_GIB = 2.5
PAUSE_AFTER_S = 30
RESUME_ABOVE_GIB = 6.0
RESUME_AFTER_S = 300
POLL_S = 10
TAG = "reason=mem_available"


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def mem_available_gib():
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / 1024 / 1024
    raise RuntimeError("no MemAvailable in /proc/meminfo")


def swap_used_gib():
    vals = {}
    for line in open("/proc/meminfo"):
        k, v = line.split(":", 1)
        vals[k] = int(v.split()[0])
    return (vals["SwapTotal"] - vals["SwapFree"]) / 1024 / 1024


def queue_alive():
    out = subprocess.run(["pgrep", "-f", "python stage1/run_queue[.]py"], capture_output=True, text=True)
    return bool(out.stdout.strip())


def our_pause_is_latest():
    """True if the latest SLOW line is ours and no RESUME came after it."""
    latest = None
    for line in open(EVENTS, encoding="utf-8"):
        if line.startswith("SLOW") or line.startswith("RESUME"):
            latest = line
    return latest is not None and latest.startswith("SLOW") and TAG in latest


def write(line):
    line = f"{line} at={now()}"
    with open(EVENTS, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def main():
    print(f"{now()} mem_guard start: pause < {PAUSE_BELOW_GIB} GiB for {PAUSE_AFTER_S} s, "
          f"resume > {RESUME_ABOVE_GIB} GiB for {RESUME_AFTER_S} s", flush=True)
    low_since = high_since = None
    paused = our_pause_is_latest()
    last_print = 0.0
    while queue_alive():
        avail, t = mem_available_gib(), time.time()
        if t - last_print >= 600:
            print(f"{now()} available {avail:.1f} GiB, swap used {swap_used_gib():.1f} GiB, paused={paused}", flush=True)
            last_print = t
        if not paused:
            low_since = (low_since or t) if avail < PAUSE_BELOW_GIB else None
            if low_since and t - low_since >= PAUSE_AFTER_S:
                write(f"SLOW {TAG} available={avail:.2f}GiB swap_used={swap_used_gib():.2f}GiB "
                      f"(below {PAUSE_BELOW_GIB} GiB for {PAUSE_AFTER_S} s; mem_guard)")
                paused, low_since = True, None
        else:
            high_since = (high_since or t) if avail > RESUME_ABOVE_GIB else None
            if high_since and t - high_since >= RESUME_AFTER_S:
                if our_pause_is_latest():
                    write(f"RESUME {TAG} available={avail:.2f}GiB (above {RESUME_ABOVE_GIB} GiB for "
                          f"{RESUME_AFTER_S} s; mem_guard)")
                else:
                    print(f"{now()} memory back, but the latest pause isn't ours; leaving it", flush=True)
                paused, high_since = False, None
        time.sleep(POLL_S)
    print(f"{now()} queue gone; mem_guard exits", flush=True)


if __name__ == "__main__":
    main()
