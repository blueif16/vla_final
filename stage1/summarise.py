"""Summarise run folders: success per condition with a Wilson 95% interval, time per episode, which suite tasks'
goals were reached, and the scene checks.

    python stage1/summarise.py stage1/runs/exp1 [more dirs or episodes.jsonl files] [--out summary.json]

Every episodes.jsonl under the given paths is read; a condition is (folder, label, suite). Per (task, trial) the
latest JSON line without an error counts. An episode whose only lines carry an error (a crash in the simulator or a
scene change, not the robot failing) is NOT a failure: it is counted apart as "errored" and rerun by --resume. Note
that openpi's own script counts such episodes as failures; we keep them out so a crash can't pass for a result
(lead's decision, 2026-11-18).

Columns:
  success    the scene's own task: env "done" (openpi's measure). With --end-on instructed, done at any step.
  followed   only for conditions whose sentence names another task (prompt key other_task...): that task's goal was
             reached at some step. "did own task" and "followed" are counted independently: an episode can do both.
  goals      for runs with --watch-suite-goals: how many episodes reached each other suite task's goal at some step.
  scene      for --scene runs: per check key, the episodes in which it was true at some step.
Runs with only Python's standard library (any Python 3.8+).
"""

import argparse
import collections
import json
import math
import pathlib

Z95 = 1.959963984540054


def wilson(k, n, z=Z95):
    if n == 0:
        return None, None
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z / den * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, centre - half), min(1.0, centre + half)


def find_logs(paths):
    logs = []
    for p in paths:
        p = pathlib.Path(p)
        if p.is_file():
            logs.append(p)
        else:
            logs += sorted(p.rglob("episodes.jsonl"))
    return logs


def load(logs):
    groups = collections.OrderedDict()
    for log in logs:
        for line in open(log, encoding="utf-8"):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            key = (str(log.parent), r.get("label"), r.get("suite"))
            g = groups.setdefault(key, {"clean": {}, "errored": {}, "error_lines": 0})
            pair = (r["task_id"], r["trial"])
            if r.get("error") is None:
                g["clean"][pair] = r
            else:
                g["error_lines"] += 1
                g["errored"][pair] = r
    return groups


def summarise_group(key, g):
    folder, label, suite = key
    recs = [g["clean"][p] for p in sorted(g["clean"])]
    errored_only = sorted(p for p in g["errored"] if p not in g["clean"])
    n = len(recs)
    k = sum(bool(r.get("success")) for r in recs)
    lo, hi = wilson(k, n)
    walls = [r["wall_s"] for r in recs if r.get("wall_s") is not None]
    eps = [r["episode_s"] for r in recs if r.get("episode_s") is not None]
    fol = [r for r in recs if r.get("followed") is not None]
    kf = sum(bool(r["followed"]) for r in fol)
    flo, fhi = wilson(kf, len(fol))
    both = sum(bool(r["followed"]) and bool(r.get("success")) for r in fol)

    per_task = collections.OrderedDict()
    for r in recs:
        t = per_task.setdefault(r["task_id"], {"task": r.get("task"), "n": 0, "success": 0, "followed": None,
                                                "instructed_task": r.get("instructed_task")})
        t["n"] += 1
        t["success"] += bool(r.get("success"))
        if r.get("followed") is not None:
            t["followed"] = (t["followed"] or 0) + bool(r["followed"])

    goals = collections.Counter()  # other suite tasks' goals reached (also_true keys that are task sentences)
    extra = collections.Counter()
    for r in recs:
        for name in (r.get("also_true") or {}):
            # --extra-predicates name objects ("on akita_black_bowl_2 plate_1"); task sentences have no "_"
            (extra if "_" in name else goals)[name] += 1

    scene_first = collections.Counter()
    scene_last = collections.Counter()
    scene_n = 0
    for r in recs:
        if r.get("scene"):
            scene_n += 1
            for name in (r.get("scene_check_first") or {}):
                scene_first[name] += 1
            for name, v in (r.get("scene_check_last") or {}).items():
                if v is True:
                    scene_last[name] += 1

    first = recs[0] if recs else {}
    return {
        "folder": folder, "label": label, "suite": suite,
        "condition": {k_: first.get(k_) for k_ in ("prompt_mode", "prompt_key", "mask_text", "num_steps",
                                                   "black_camera", "scene", "replan_steps", "end_on", "order")},
        "n": n, "success": k, "rate": (k / n if n else None), "wilson95": [lo, hi],
        "followed": (kf if fol else None), "followed_n": len(fol), "followed_wilson95": ([flo, fhi] if fol else None),
        "followed_and_own": (both if fol else None),
        "errored_episodes": len(errored_only), "errored_pairs": [list(p) for p in errored_only],
        "error_lines": g["error_lines"],
        "mean_wall_s": (sum(walls) / len(walls) if walls else None),
        "mean_episode_s": (sum(eps) / len(eps) if eps else None),
        "per_task": {str(t): v for t, v in per_task.items()},
        "other_goals_reached": dict(goals.most_common()), "extra_predicates": dict(extra.most_common()),
        "scene_episodes": scene_n, "scene_check_true_at_some_step": dict(scene_first),
        "scene_check_true_at_end": dict(scene_last),
    }


def pct(x):
    return "" if x is None else f"{100 * x:.1f}"


def markdown(rows):
    out = ["| condition | suite | n | success | % | 95% CI | followed | errored | s/episode |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        ci = "" if r["wilson95"][0] is None else f"{pct(r['wilson95'][0])}-{pct(r['wilson95'][1])}"
        fol = ""
        if r["followed"] is not None:
            fol = (f"{r['followed']}/{r['followed_n']} ({pct(r['followed'] / max(r['followed_n'], 1))}%, "
                   f"CI {pct(r['followed_wilson95'][0])}-{pct(r['followed_wilson95'][1])})")
        s = r["mean_wall_s"] if r["mean_wall_s"] is not None else r["mean_episode_s"]
        out.append(f"| {pathlib.Path(r['folder']).name}/{r['label']} | {r['suite']} | {r['n']} | {r['success']}/{r['n']}"
                   f" | {pct(r['rate'])} | {ci} | {fol} | {r['errored_episodes']} | {'' if s is None else f'{s:.1f}'} |")
    for r in rows:
        if r["followed"] is not None:
            out += ["", f"**{r['label']}**: per task, did its own task / followed the sentence "
                        f"(both in one episode: {r['followed_and_own']})", "",
                    "| task | sentence sent names | own | followed | n |", "|---|---|---|---|---|"]
            for t, v in r["per_task"].items():
                out.append(f"| {t} {v['task']} | {v['instructed_task']} | {v['success']} | {v['followed']} | {v['n']} |")
        if r["other_goals_reached"]:
            out += ["", f"**{r['label']}** ({r['suite']}): episodes in which another suite task's goal held at some step",
                    "", "| goal of | episodes |", "|---|---|"]
            out += [f"| {g} | {c} |" for g, c in r["other_goals_reached"].items()]
        if r["scene_episodes"]:
            out += ["", f"**{r['label']}** scene checks over {r['scene_episodes']} episodes", "",
                    "| check | true at some step | true at the end |", "|---|---|---|"]
            keys = sorted(set(r["scene_check_true_at_some_step"]) | set(r["scene_check_true_at_end"]))
            out += [f"| {k} | {r['scene_check_true_at_some_step'].get(k, 0)} | {r['scene_check_true_at_end'].get(k, 0)} |"
                    for k in keys]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", default=None, help="summary.json path (default: in the single given folder, else ./)")
    a = ap.parse_args()
    groups = load(find_logs(a.paths))
    rows = [summarise_group(k, g) for k, g in groups.items()]
    print(markdown(rows))
    out = a.out
    if out is None:
        first = pathlib.Path(a.paths[0])
        out = (first if first.is_dir() and len(a.paths) == 1 else pathlib.Path(".")) / "summary.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"conditions": rows}, f, indent=1, ensure_ascii=False)
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
