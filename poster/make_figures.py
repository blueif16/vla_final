"""Build every picture on the poster, and the table of numbers behind it, from our own records, stills and videos.

Run from the repo root with a Python that has matplotlib and Pillow, e.g.
    ~/openpi/.venv/bin/python poster/make_figures.py
Writes into poster/assets/. The chart and the table read the episode records directly. Frames are cut from the saved
videos at the steps named below. Small tiles are enlarged with plain resampling (Lanczos) so PowerPoint prints them
smoothly; no detail is added.

The test is the one stage1/design.md planned before the runs: Fisher's exact test, two-sided, p < 0.05, against the
whole normal run (Goal 484/500, Spatial 493/500; the plate rows use Spatial tasks 1-9, 444/450). Differences carry
Newcombe's hybrid score interval (method 10), built from Wilson intervals.
"""

import json
import math
import shutil
import subprocess
from math import comb
from pathlib import Path

import matplotlib
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from PIL import Image, ImageDraw, ImageFont

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "stage1" / "runs"
OUT = ROOT / "poster" / "assets"
FONT_DIR = Path("/mnt/c/Users/ran/AppData/Local/Microsoft/Windows/Fonts")  # Inter, as on the poster
BOX_GREY = "#dcdada"  # the template's box fill, sampled from PowerPoint's preview
INK = "#191919"
MUTED = "#666666"
# Outcome colours: dataviz reference palette slots 1 and 2, checked with its validator (CVD dE 26.6, normal 35.2).
DID_ASKED = "#257de0"
DID_OTHER = "#f47230"
DID_NONE = "#cfcfcf"
ACCENT = "#6a4ce2"  # the model in the diagram
SCALE = 3  # enlargement for 224-px tiles


def font(weight="Regular", size=18):
    return ImageFont.truetype(str(FONT_DIR / f"Inter-{weight}.otf"), size)


def setup_matplotlib():
    for f in FONT_DIR.glob("Inter-*.otf"):
        font_manager.fontManager.addfont(str(f))
    plt.rcParams.update({"font.family": "Inter", "font.size": 16, "text.color": INK, "axes.labelcolor": INK,
                         "xtick.color": MUTED, "ytick.color": INK})


def records(cond):
    return [json.loads(line) for line in (RUNS / cond / "episodes.jsonl").open() if line.strip()]


# --- numbers -------------------------------------------------------------------------------------------------------

def outcomes(conds, keep=None, followed=False):
    """(did the job asked, did a different job, did no job, n). With followed=True the job asked is the one the
    sentence named (another task's sentence)."""
    asked = other = none = 0
    for cond in conds if isinstance(conds, list) else [conds]:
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
            rows.append(dict(group=group, label=label, suite=suite, asked=a, other=o, none=z, n=n, base=(ba, bn),
                             diff=100 * (a / n - ba / bn), lo=100 * lo, hi=100 * hi, p=p, clear=p < 0.05))
    return rows, base


def write_table(rows, base, path):
    lines = ["# Numbers behind the poster", "",
             "Made by `poster/make_figures.py` from `stage1/runs/*/*/episodes.jsonl`. \"Did the job asked\" is LIBERO's",
             "success check (for another task's sentence: the named task's goal held). \"A different job\" means some",
             "other task's goal held (Goal) or the other bowl reached the plate (Spatial). Change is in percentage points",
             "against the whole normal run, with Newcombe's 95% interval; p is Fisher's exact test, two-sided, the test",
             "planned in stage1/design.md. \"Clear\" means p < 0.05, uncorrected, as planned.", "",
             f"Normal runs: Goal {base['goal'][0]}/{base['goal'][3]}, Spatial {base['spatial'][0]}/{base['spatial'][3]}, "
             f"Spatial tasks 1–9 {base['plate'][0]}/{base['plate'][3]}.", "",
             "| Change | Task set | Did the job asked | A different job | No job | Change (points) | 95% interval | p | Clear |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['label']} | {r['suite']} | {r['asked']} / {r['n']} | {r['other']} | {r['none']} | "
                     f"{r['diff']:+.1f} | {r['lo']:+.1f} to {r['hi']:+.1f} | {r['p']:.2g} | "
                     f"{'yes' if r['clear'] else 'no'} |")
    path.write_text("\n".join(lines) + "\n")


# --- the results chart ---------------------------------------------------------------------------------------------

def results_chart(rows, path, width_in=8.75, height_in=7.1):
    fig = plt.figure(figsize=(width_in, height_in), facecolor="white")
    ax = fig.add_axes([0.405, 0.05, 0.40, 0.85], facecolor="white")
    y, ticks, labels = 0.0, [], []
    current = None
    for r in rows:
        if r["group"] != current:
            current = r["group"]
            y -= 1.15 if ticks else 0.6
            ax.text(-1.0, y, current, transform=ax.get_yaxis_transform(), fontsize=17, fontweight="semibold",
                    va="center", ha="left", clip_on=False)
        y -= 1.0
        n = r["n"]
        left = 0.0
        for value, colour in ((r["asked"], DID_ASKED), (r["other"], DID_OTHER), (r["none"], DID_NONE)):
            width = 100 * value / n
            if width > 0:
                ax.add_patch(Rectangle((left, y - 0.34), width, 0.68, facecolor=colour, edgecolor="white", lw=1.5))
            left += width
        ba, bn = r["base"]
        ax.plot([100 * ba / bn] * 2, [y - 0.46, y + 0.46], color=INK, lw=2.2, solid_capstyle="butt", zorder=5)
        ax.text(1.04, y, f"{r['asked']}/{n}", transform=ax.get_yaxis_transform(), fontsize=15, va="center",
                ha="left", color=INK, clip_on=False)
        ax.text(1.44, y, f"{r['diff']:+.0f}".replace("-", "−"), transform=ax.get_yaxis_transform(), fontsize=15,
                va="center", ha="right", clip_on=False, color=INK if r["clear"] else "#9a9a9a",
                fontweight="bold" if r["clear"] else "regular")
        ticks.append(y)
        labels.append(r["label"])
        ax.text(-0.015, y - 0.02, r["suite"], transform=ax.get_yaxis_transform(), fontsize=12.5, color=MUTED,
                va="center", ha="right", clip_on=False)
    ax.set_yticks(ticks, labels)
    ax.tick_params(axis="y", length=0, pad=58, labelsize=14.5)
    ax.set_ylim(y - 0.6, 0.3)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 50, 100], ["0%", "50%", "100%"])
    ax.tick_params(axis="x", length=0, labelsize=13, colors=MUTED, pad=4)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.text(1.04, 1.0, "finished", transform=ax.transAxes, fontsize=13, color=MUTED, ha="left", va="bottom")
    ax.text(1.44, 1.0, "change", transform=ax.transAxes, fontsize=13, color=MUTED, ha="right", va="bottom")
    legend_y = 0.955
    x = 0.02
    for colour, text in ((DID_ASKED, "did the job asked"), (DID_OTHER, "did a different job"),
                         (DID_NONE, "did no job")):
        fig.patches.append(Rectangle((x, legend_y), 0.022, 0.026, transform=fig.transFigure, facecolor=colour,
                                     edgecolor="none"))
        fig.text(x + 0.03, legend_y + 0.013, text, fontsize=14.5, va="center")
        x += 0.03 + 0.012 * len(text) + 0.03
    fig.lines.append(plt.Line2D([x + 0.005, x + 0.005], [legend_y - 0.004, legend_y + 0.03],
                                transform=fig.transFigure, color=INK, lw=2.2))
    fig.text(x + 0.016, legend_y + 0.013, "normal run", fontsize=14.5, va="center")
    fig.savefig(path, dpi=300, facecolor="white")
    plt.close(fig)


# --- how the model works -------------------------------------------------------------------------------------------

def how_it_works(path, width_in=9.4, height_in=4.6):
    pic = Image.open(ROOT / "docs/assets/img/progress/stage1-what-it-sees.jpg").convert("RGB")
    table_view, hand_view = pic.crop((0, 0, 448, 448)), pic.crop((456, 0, 904, 448))
    fig = plt.figure(figsize=(width_in, height_in), facecolor=BOX_GREY)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 49)
    ax.axis("off")
    for img, (x0, y0), text in ((table_view, (1.5, 26.5), "table camera"), (hand_view, (1.5, 8.0), "hand camera")):
        ax.imshow(img, extent=(x0, x0 + 16.5, y0, y0 + 16.5), zorder=2)
        ax.text(x0 + 18, y0 + 8.25, text, fontsize=14.5, va="center")
    ax.add_patch(FancyBboxPatch((41.5, 34), 24, 10, boxstyle="round,pad=0.6,rounding_size=2.2", facecolor="white",
                                edgecolor=INK, lw=1.2))
    ax.text(53.5, 39, "\u201cput the black bowl\non the plate\u201d", fontsize=15, ha="center", va="center",
            style="italic")
    ax.text(53.5, 47.2, "the instruction", fontsize=13, ha="center", va="center", color=MUTED)
    ax.add_patch(FancyBboxPatch((43, 11), 21, 15.5, boxstyle="round,pad=0.6,rounding_size=2.5", facecolor=ACCENT,
                                edgecolor="none"))
    ax.text(53.5, 21.5, "π0.5", fontsize=26, ha="center", va="center", color="white", fontweight="bold")
    ax.text(53.5, 14.8, "looks, reads, then\nplans the next moves", fontsize=12.5, ha="center", va="center",
            color="white")
    arrow = dict(arrowstyle="-|>,head_width=0.45,head_length=0.9", color=INK, lw=1.8)
    for start, end in (((34.5, 34.75), (42.4, 23)), ((34.5, 16.25), (42.4, 17.5)), ((53.5, 33.4), (53.5, 27.3))):
        ax.add_patch(FancyArrowPatch(start, end, **arrow))
    ax.add_patch(FancyArrowPatch((64.8, 18.5), (69.8, 18.5), **arrow))
    for i in range(10):
        ax.add_patch(FancyBboxPatch((71 + i * 2.8, 15.5), 2.05, 6, boxstyle="round,pad=0.1,rounding_size=0.5",
                                    facecolor=INK if i < 5 else "white", edgecolor=INK, lw=1.2))
    ax.text(71, 25, "10 planned moves", fontsize=14, va="center")
    ax.text(71, 11.6, "the arm makes the first 5", fontsize=14, va="center")
    ax.add_patch(FancyArrowPatch((84, 8.2), (10, 6.6), connectionstyle="arc3,rad=0.06",
                                 arrowstyle="-|>,head_width=0.45,head_length=0.9", color=MUTED, lw=1.6,
                                 linestyle=(0, (4, 3))))
    ax.text(50, 1.2, "then both cameras take new pictures and the model looks again", fontsize=13, color=MUTED,
            ha="center", va="bottom")
    fig.savefig(path, dpi=300, facecolor=BOX_GREY)
    plt.close(fig)


# --- pictures from our runs ----------------------------------------------------------------------------------------

def video_frame(folder, name, frame):
    video = RUNS / folder / "videos" / name
    tmp = OUT / f"_frame_{frame}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", f"select=eq(n\\,{frame})", "-vframes",
                    "1", str(tmp)], check=True)
    img = Image.open(tmp).convert("RGB")
    img.load()
    tmp.unlink()
    return img


def tile(img):
    return img.convert("RGB").resize((img.width * SCALE, img.height * SCALE), Image.LANCZOS)


def two_kitchens(path):
    """LIBERO-Goal's one starting table next to four of LIBERO-Spatial's own tables (table camera, first frame of
    the normal run)."""
    goal = tile(video_frame("repro/goal", "original_t0_trial00_success.mp4", 0).crop((0, 0, 224, 224)))
    spatial = [tile(video_frame("repro/spatial", f"original_t{t}_trial00_success.mp4", 0).crop((0, 0, 224, 224))
                    .resize((112, 112), Image.LANCZOS)) for t in (0, 3, 5, 6)]
    gap, head = 36, 120
    size, small = goal.width, spatial[0].width
    canvas = Image.new("RGB", (size + gap + 2 * small + gap // 2, head + size + 20), BOX_GREY)
    draw = ImageDraw.Draw(canvas)
    canvas.paste(goal, (0, head))
    x0 = size + gap
    for i, t in enumerate(spatial):
        canvas.paste(t, (x0 + (i % 2) * (small + gap // 2), head + (i // 2) * (small + gap // 2)))
    draw.text((0, 8), "LIBERO-Goal", font=font("Bold", 46), fill=INK)
    draw.text((0, 62), "ten jobs, one starting table", font=font("Regular", 38), fill=INK)
    draw.text((x0, 8), "LIBERO-Spatial", font=font("Bold", 46), fill=INK)
    draw.text((x0, 62), "most jobs have their own table", font=font("Regular", 38), fill=INK)
    canvas.save(path)


def changes_strip(path):
    stills = RUNS / "scene-check" / "stills"
    sheet = Image.open(RUNS / "scene-check" / "sheet_exp5_plate_annotated.png")
    picks = [
        (Image.open(stills / "t7_unchanged_table.png"), "As trained"),
        (Image.open(stills / "t7_cam_s4_table.png"), "Camera moved 40°"),
        (Image.open(stills / "t7_cam_s5_table.png"), "Camera moved 75°"),
        (sheet.crop((696, 74, 920, 298)), "Plate moved 35 cm"),  # red = old place, green = new place
    ]
    gap, label_h = 24, 78
    tiles = [tile(img) for img, _ in picks]
    strip = Image.new("RGB", (sum(t.width for t in tiles) + gap * (len(tiles) - 1), tiles[0].height + label_h),
                      BOX_GREY)
    draw = ImageDraw.Draw(strip)
    x = 0
    for t, (_, text) in zip(tiles, picks):
        strip.paste(t, (x, 0))
        draw.text((x + 4, t.height + 14), text, font=font("Medium", 46), fill=INK)
        x += t.width + gap
    strip.save(path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    setup_matplotlib()
    rows, base = table()
    write_table(rows, base, OUT / "numbers.md")
    results_chart(rows, OUT / "results-chart.png")
    how_it_works(OUT / "how-it-works.png")
    two_kitchens(OUT / "two-kitchens.png")
    changes_strip(OUT / "what-we-changed.png")
    shutil.copy(ROOT / "docs/assets/img/progress/stage1-what-it-sees.jpg", OUT / "what-it-sees.jpg")
    tile(Image.open(ROOT / "docs/assets/img/progress/stage1-blank-cookie.jpg")).save(OUT / "moment-no-sentence.png")
    # "put the bwol on the stove": stove on at step 88, the bowl never moves (stage1/results/exp2.md, Clips)
    tile(video_frame("exp2/goal-typo", "goal-typo_t1_trial00_failure.mp4", 150)).save(OUT / "moment-typo-stove.png")
    # hand camera black: the hand is over the right bowl by step 25 and turns above it until 220 (exp3.md, Clips)
    tile(video_frame("exp3/spatial-wrist-black", "spatial-wrist-black_t5_trial02_failure.mp4", 140)).save(
        OUT / "moment-hand-black.png")
    print("wrote", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
