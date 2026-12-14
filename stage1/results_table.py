"""Build our headline results from the episode records: python3 stage1/results_table.py

Reads stage1/runs/<block>/<condition>/episodes.jsonl, one JSON line per episode as stage1/run_libero.py wrote it, and
nothing else. It needs only Python's standard library (3.8+), no GPU and no simulator. It prints two tables and writes
them, with the folder each number comes from, to stage1/results/table.md.

Table 1 is every condition of experiments 1 to 6 next to the normal run on the same starting scenes (the same task and
the same stored starting state). These are the numbers in stage1/results/overview.md.

Table 2 is the comparisons on the poster, each against the whole normal run, with the test that stage1/design.md
planned before the runs: Fisher's exact test, two-sided, p < 0.05, uncorrected. The difference carries Newcombe's 95%
interval (his method 10, built from Wilson intervals). poster/make_figures.py draws the poster's chart from table().

Table 3 is two counts the poster and the README quote that the other tables don't show.

Options: --out FILE (default stage1/results/table.md), --no-write (print only).
"""

import argparse
import json
import math
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "stage1" / "runs"
OUT = ROOT / "stage1" / "results" / "table.md"
SCRIPT = "stage1/results_table.py"


def records(cond):
    return [json.loads(line) for line in (RUNS / cond / "episodes.jsonl").open(encoding="utf-8") if line.strip()]


def folders(cond):
    return cond if isinstance(cond, list) else [cond]


# --- table 1: every condition against the normal run on the same starting scenes ----------------------------------

# (experiment, what we changed, suite shown to the reader, condition folder)
CONDITIONS = [
    (1, "blank instruction", "Spatial", "exp1/spatial-blank"),
    (1, "blank, and the text hidden from the model", "Spatial", "exp1/spatial-blank-masked"),
    (1, "blank instruction", "Goal", "exp1/goal-blank"),
    (1, "blank, and the text hidden from the model", "Goal", "exp1/goal-blank-masked"),
    (1, "another task's sentence", "Goal", "exp1/goal-other-task"),
    (2, "LIBERO-PRO's paraphrase (\"place the bowl on the stove\")", "Goal", "exp2/goal-paraphrase"),
    (2, "a natural request (\"could you set the bowl on the stove for me?\")", "Goal", "exp2/goal-natural"),
    (2, "the same request in Chinese (\"把碗放到炉子上\")", "Goal", "exp2/goal-chinese"),
    (2, "one typo (\"put the bwol on the stove\")", "Goal", "exp2/goal-typo"),
    (3, "hand camera black", "Spatial", "exp3/spatial-wrist-black"),
    (3, "table camera black", "Spatial", "exp3/spatial-table-black"),
    (4, "table camera moved 5° round the table", "Spatial", "exp4/spatial-cam-s1"),
    (4, "table camera moved 10°", "Spatial", "exp4/spatial-cam-s2"),
    (4, "table camera moved 20°", "Spatial", "exp4/spatial-cam-s3"),
    (4, "table camera moved 40°", "Spatial", "exp4/spatial-cam-s4"),
    (4, "table camera moved 75°", "Spatial", "exp4/spatial-cam-s5"),
    (5, "plate moved 7 cm", "Spatial, tasks 1–9", "exp5/spatial-plate-d1"),
    (5, "plate moved 14 cm", "Spatial, tasks 1–9", "exp5/spatial-plate-d2"),
    (5, "plate moved 35 cm", "Spatial, tasks 1–9", "exp5/spatial-plate-d3"),
    (6, "1 refinement step instead of 10", "Spatial", "exp6/spatial-steps1"),
    (6, "all 10 actions of a chunk run before it looks again, instead of 5", "Spatial", "exp6/spatial-replan10"),
]
NORMAL_RUN = {"libero_spatial": "repro/spatial", "libero_goal": "repro/goal"}


def same_scenes():
    """One row per condition: its successes, and the normal run's successes on the same (task, starting state)."""
    normal = {suite: {(e["task_id"], e["trial"]): e["success"] for e in records(cond)}
              for suite, cond in NORMAL_RUN.items()}
    rows = []
    for exp, label, suite, cond in CONDITIONS:
        eps = records(cond)
        rows.append(dict(exp=exp, label=label, suite=suite, cond=cond, n=len(eps),
                         success=sum(bool(e["success"]) for e in eps),
                         followed=sum(bool(e.get("followed")) for e in eps),
                         normal=sum(bool(normal[e["suite"]][(e["task_id"], e["trial"])]) for e in eps)))
    return rows


# --- table 2: the poster's comparisons, against the whole normal run ----------------------------------------------

def outcomes(conds, keep=None, followed=False):
    """(did the job asked, did a different job, did no job, n). With followed=True the job asked is the one the
    sentence named (another task's sentence)."""
    asked = other = none = 0
    for cond in folders(conds):
        for e in records(cond):
            if keep and not keep(e):
                continue
            if e.get("followed") if followed else e["success"]:
                asked += 1
            elif e.get("also_true"):
                other += 1
            else:
                none += 1
    return asked, other, none, asked + other + none


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def newcombe(k1, n1, k2, n2):
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def fisher_two_sided(a, n1, b, n2):
    k, n = a + b, n1 + n2
    probs = {x: comb(n1, x) * comb(n2, k - x) / comb(n, k) for x in range(max(0, k - n2), min(n1, k) + 1)}
    return sum(v for v in probs.values() if v <= probs[a] * (1 + 1e-9))


NORMAL = {"goal": ("repro/goal", None), "spatial": ("repro/spatial", None),
          "plate": ("repro/spatial", lambda e: e["task_id"] != 0)}

# (label, task set shown to the reader, condition folder(s), baseline key, followed?)
GROUPS = [
    ("The words", [
        ("Asked in everyday words", "Goal", "exp2/goal-natural", "goal", False),
        ("LIBERO-PRO's rewording", "Goal", "exp2/goal-paraphrase", "goal", False),
        ("One misspelt word", "Goal", "exp2/goal-typo", "goal", False),
        ("Asked in Chinese", "Goal", "exp2/goal-chinese", "goal", False),
        ("No sentence", "Goal", "exp1/goal-blank", "goal", False),
        ("Another task's sentence", "Goal", "exp1/goal-other-task", "goal", True),
        ("No sentence", "Spatial", "exp1/spatial-blank", "spatial", False),
    ]),
    ("The cameras", [
        ("Table camera moved 5–40°", "Spatial", ["exp4/spatial-cam-s1", "exp4/spatial-cam-s2", "exp4/spatial-cam-s3",
                                                 "exp4/spatial-cam-s4"], "spatial", False),
        ("Table camera moved 75°", "Spatial", "exp4/spatial-cam-s5", "spatial", False),
        ("Table camera blacked out", "Spatial", "exp3/spatial-table-black", "spatial", False),
        ("Hand camera blacked out", "Spatial", "exp3/spatial-wrist-black", "spatial", False),
    ]),
    ("Where things sit", [
        ("Plate moved 7 cm", "Spatial", "exp5/spatial-plate-d1", "plate", False),
        ("Plate moved 14 cm", "Spatial", "exp5/spatial-plate-d2", "plate", False),
        ("Plate moved 35 cm", "Spatial", "exp5/spatial-plate-d3", "plate", False),
    ]),
    ("Thinking time", [
        ("1 refinement step, not 10", "Spatial", "exp6/spatial-steps1", "spatial", False),
        ("10 moves per look, not 5", "Spatial", "exp6/spatial-replan10", "spatial", False),
    ]),
]


def table():
    rows = []
    base = {key: outcomes(cond, keep) for key, (cond, keep) in NORMAL.items()}
    for group, members in GROUPS:
        for label, suite, cond, key, followed in members:
            a, o, z, n = outcomes(cond, followed=followed)
            ba, _, _, bn = base[key]
            lo, hi = newcombe(a, n, ba, bn)
            p = fisher_two_sided(a, n, ba, bn)
            rows.append(dict(group=group, label=label, suite=suite, cond=cond, asked=a, other=o, none=z, n=n,
                             base=(ba, bn), diff=100 * (a / n - ba / bn), lo=100 * lo, hi=100 * hi, p=p, clear=p < 0.05))
    return rows, base


# --- table 3: counts the poster and README quote that the tables above don't show --------------------------------

def other_counts():
    """(what, count, out of, condition folder, how it is counted)."""
    typo = [e for e in records("exp2/goal-typo") if e["task"] == "put the bowl on the stove"]
    stove = sum("turn on the stove" in (e.get("also_true") or {}) for e in typo)
    plate = [e for e in records("exp5/spatial-plate-d3") if not e["success"]]
    over = sum("bowl_over_old_plate_spot" in (e.get("scene_check_first") or {}) for e in plate)
    return [
        ("asked to \"put the bwol on the stove\", it switched the stove on", stove, len(typo), "exp2/goal-typo",
         "episodes of task 1 whose `also_true` holds \"turn on the stove\""),
        ("with the plate moved 35 cm, failures in which the bowl passed over the plate's old place", over, len(plate),
         "exp5/spatial-plate-d3", "failed episodes whose `scene_check_first` holds `bowl_over_old_plate_spot`"),
    ]


# --- writing it out ------------------------------------------------------------------------------------------------

def link(cond):
    return ", ".join(f"[`{c}`](../runs/{c}/episodes.jsonl)" for c in folders(cond))


def markdown(same, rows, base):
    normal_n = sum(len(records(c)) for c in NORMAL_RUN.values())
    changed_n = sum(r["n"] for r in same)
    lines = [
        "# Our results, counted from the episode records", "",
        f"Made by `python3 {SCRIPT}` from `stage1/runs/*/*/episodes.jsonl`; don't edit by hand. Every number below is "
        "a count of lines in the files linked next to it.", "",
        f"Episodes counted: {normal_n + changed_n:,} ({normal_n:,} in the normal runs and {changed_n:,} with one "
        "thing changed).", "",
        "## 1. Every condition, next to the normal run on the same starting scenes", "",
        "\"Same starting scenes\" means the normal run's episodes with the same task and the same stored starting "
        "state. The write-up is [`overview.md`](overview.md).", "",
        "| Exp. | What we changed | Suite | Finished the task | Normal run, same scenes | Records |",
        "|---|---|---|---|---|---|",
    ]
    for r in same:
        done = f"{r['success']} of {r['n']}"
        if r["followed"]:
            done += f" (did the task the sentence named {r['followed']} times)"
        lines.append(f"| {r['exp']} | {r['label']} | {r['suite']} | {done} | {r['normal']} of {r['n']} | "
                     f"{link(r['cond'])} |")
    lines += [
        "", "## 2. The poster's comparisons, against the whole normal run", "",
        "\"Did the job asked\" is LIBERO's success check (for another task's sentence: the named task's goal held). "
        "\"A different job\" means some other task's goal held (Goal) or the other bowl reached the plate (Spatial). "
        "Change is in percentage points against the whole normal run, with Newcombe's 95% interval; p is Fisher's "
        "exact test, two-sided, the test planned in `stage1/design.md`. \"Clear\" means p < 0.05, uncorrected, as "
        "planned.", "",
        f"Normal runs: Goal {base['goal'][0]}/{base['goal'][3]}, Spatial {base['spatial'][0]}/{base['spatial'][3]}, "
        f"Spatial tasks 1–9 {base['plate'][0]}/{base['plate'][3]} "
        f"({link('repro/goal')}, {link('repro/spatial')}).", "",
        "| Change | Task set | Did the job asked | A different job | No job | Change (points) | 95% interval | p | "
        "Clear | Records |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['label']} | {r['suite']} | {r['asked']} / {r['n']} | {r['other']} | {r['none']} | "
                     f"{r['diff']:+.1f} | {r['lo']:+.1f} to {r['hi']:+.1f} | {r['p']:.2g} | "
                     f"{'yes' if r['clear'] else 'no'} | {link(r['cond'])} |")
    lines += [
        "", "## 3. Two more counts quoted on the poster and in the README", "",
        "| What | Count | How it is counted | Records |",
        "|---|---|---|---|",
    ]
    for what, k, n, cond, how in other_counts():
        lines.append(f"| {what} | {k} of {n} | {how} | {link(cond)} |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Build our headline results tables from the episode records.")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()
    same = same_scenes()
    rows, base = table()
    text = markdown(same, rows, base)
    print(text)
    if not args.no_write:
        Path(args.out).write_text(text, encoding="utf-8")
        print("wrote", args.out)


if __name__ == "__main__":
    main()
