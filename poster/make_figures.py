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
import textwrap
from math import comb
from pathlib import Path

import matplotlib
import matplotlib.path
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
# One palette for every picture on the poster: Physical Intelligence's diagram colours, sampled from their pi0.5
# figures (pi.website, 2026-12-09) and the teaching-web skill's measured tokens. Warm paper cards, ink borders with a
# small hard shadow, gold only for the thing to look at.
PI = dict(paper="#f5f4ef", grid="#e9e7df", box="#eeece4", gold="#fbd45b", gold_edge="#e6b61f", gold_soft="#ffebae",
          sage="#87aa88", sage_edge="#6b886c", sage_soft="#d3e0d0", green="#9cbe70", green_dark="#577b37",
          blue="#80aeca", blue_edge="#73a2bf", strip="#c8dedf", salmon="#df9f8f", salmon_edge="#aa5c48",
          ink="#191919", ink2="#625c4b", white="#fbfaf6")
INK = PI["ink"]
MUTED = PI["ink2"]
# Outcome colours: Pi's token blue and salmon, deepened until the dataviz validator passes every check on the paper
# colour (CVD dE 15.3 protan, normal-vision dE 23.6, both >= 3:1 against #f5f4ef; run 2026-12-09).
DID_ASKED = "#3f7fb0"
DID_OTHER = "#cc6449"
DID_NONE = "#d6d0c0"
SUITE_CHIP = {"Goal": PI["sage_soft"], "Spatial": PI["gold_soft"]}  # the same chips in the chart and the kitchens
SCALE = 3  # enlargement for 224-px tiles


def font(weight="Regular", size=18):
    return ImageFont.truetype(str(FONT_DIR / f"Inter-{weight}.otf"), size)


def mono_font(weight="Regular", size=18):
    return ImageFont.truetype(str(FONT_DIR / f"TX-02-{weight}.ttf"), size)


def mono(weight="Regular", size=12):
    return font_manager.FontProperties(fname=str(FONT_DIR / f"TX-02-{weight}.ttf"), size=size)


def paper_card(size, radius=40, grid=0):
    """A transparent canvas holding a rounded paper card, like the diagrams' (corners stay see-through on the poster)."""
    card = Image.new("RGBA", size, (0, 0, 0, 0))
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=255)
    paper = Image.new("RGBA", size, PI["paper"])
    if grid:
        d = ImageDraw.Draw(paper)
        for x in range(grid, size[0], grid):
            d.line((x, 0, x, size[1]), fill=PI["grid"], width=2)
        for y in range(grid, size[1], grid):
            d.line((0, y, size[0], y), fill=PI["grid"], width=2)
    card.paste(paper, (0, 0), mask)
    return card


def framed(canvas, tile, xy, border=4, shadow=9):
    """Paste a photo with an ink border and Pi's small hard shadow."""
    x, y = xy
    d = ImageDraw.Draw(canvas)
    d.rectangle((x + shadow, y + shadow, x + tile.width + shadow, y + tile.height + shadow), fill=INK)
    canvas.paste(tile, (x, y))
    d.rectangle((x - border // 2, y - border // 2, x + tile.width + border // 2 - 1, y + tile.height + border // 2 - 1),
                outline=INK, width=border)


def chip(canvas, xy, text, fill, size=34, weight="Bold", anchor="la", pad=(14, 7)):
    """A rounded label chip with an ink edge; returns its box."""
    d = ImageDraw.Draw(canvas)
    f = mono_font(weight, size)
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    w, h = r - l + 2 * pad[0], size + 2 * pad[1]
    x, y = xy
    if anchor[0] == "m":
        x -= w // 2
    elif anchor[0] == "r":
        x -= w
    if anchor[1] == "b":
        y -= h
    elif anchor[1] == "m":
        y -= h // 2
    d.rounded_rectangle((x, y, x + w, y + h), radius=h // 3, fill=fill, outline=INK, width=3)
    d.text((x + pad[0] - l, y + pad[1] + (size - (b - t)) // 2 - t), text, font=f, fill=INK)
    return (x, y, x + w, y + h)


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

def mpl_card(fig, width_in, height_in, grid=False):
    """A rounded paper card behind a matplotlib figure, in a 0.1-inch grid of coordinates; the figure stays transparent
    around it."""
    fig.patch.set_alpha(0)
    bg = fig.add_axes([0, 0, 1, 1], zorder=-10)
    W, H = width_in * 10, height_in * 10
    bg.set_xlim(0, W)
    bg.set_ylim(0, H)
    bg.axis("off")
    paper = FancyBboxPatch((0, 0), W, H, boxstyle="round,pad=0,rounding_size=1.6", fc=PI["paper"], ec="none",
                           zorder=0)
    bg.add_patch(paper)
    if grid:
        for g in range(2, int(W), 2):
            bg.plot([g, g], [0, H], color=PI["grid"], lw=0.6, clip_path=paper, zorder=0.1)
        for g in range(2, int(H), 2):
            bg.plot([0, W], [g, g], color=PI["grid"], lw=0.6, clip_path=paper, zorder=0.1)
    return bg


def results_chart(rows, path, width_in=8.75, height_in=7.1):
    fig = plt.figure(figsize=(width_in, height_in))
    mpl_card(fig, width_in, height_in)
    ax = fig.add_axes([0.43, 0.05, 0.385, 0.85])
    ax.patch.set_alpha(0)
    y, ticks, labels = 0.0, [], []
    current = None
    for r in rows:
        if r["group"] != current:
            current = r["group"]
            y -= 1.15 if ticks else 0.6
            ax.text(-1.08, y, current.upper(), transform=ax.get_yaxis_transform(), fontproperties=mono("Bold", 15),
                    va="center", ha="left", clip_on=False)
        y -= 1.0
        n = r["n"]
        left = 0.0
        for value, colour in ((r["asked"], DID_ASKED), (r["other"], DID_OTHER), (r["none"], DID_NONE)):
            width = 100 * value / n
            if width > 0:
                ax.add_patch(Rectangle((left, y - 0.34), width, 0.68, facecolor=colour, edgecolor=PI["paper"], lw=1.5))
            left += width
        ba, bn = r["base"]
        ax.plot([100 * ba / bn] * 2, [y - 0.46, y + 0.46], color=INK, lw=2.2, solid_capstyle="butt", zorder=5)
        ax.text(1.04, y, f"{r['asked']}/{n}", transform=ax.get_yaxis_transform(), fontsize=15, va="center",
                ha="left", color=INK, clip_on=False)
        ax.text(1.43, y, f"{r['diff']:+.0f}".replace("-", "−"), transform=ax.get_yaxis_transform(), fontsize=15,
                va="center", ha="right", clip_on=False, color=INK if r["clear"] else "#a39d8c",
                fontweight="bold" if r["clear"] else "regular")
        ticks.append(y)
        labels.append(r["label"])
        ax.text(-0.02, y - 0.02, r["suite"], transform=ax.get_yaxis_transform(), fontproperties=mono("Regular", 10.5),
                va="center", ha="right", clip_on=False,
                bbox=dict(boxstyle="round,pad=0.22,rounding_size=0.45", fc=SUITE_CHIP[r["suite"]], ec=INK, lw=0.8))
    ax.set_yticks(ticks, labels)
    ax.tick_params(axis="y", length=0, pad=62, labelsize=14.5)
    ax.set_ylim(y - 0.6, 0.3)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 50, 100], ["0%", "50%", "100%"])
    ax.tick_params(axis="x", length=0, labelsize=13, colors=MUTED, pad=4)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    for x, text, ha in ((1.04, "FINISHED", "left"), (1.43, "CHANGE", "right")):
        ax.text(x, 1.0, text, transform=ax.transAxes, fontproperties=mono("Regular", 9.5), color=MUTED, ha=ha,
                va="bottom")
    legend_y = 0.955
    x = 0.03
    for colour, text in ((DID_ASKED, "did the job asked"), (DID_OTHER, "did a different job"),
                         (DID_NONE, "did no job")):
        fig.patches.append(FancyBboxPatch((x, legend_y), 0.022, 0.026, boxstyle="round,pad=0,rounding_size=0.004",
                                          transform=fig.transFigure, facecolor=colour, edgecolor="none"))
        fig.text(x + 0.03, legend_y + 0.013, text, fontsize=14.5, va="center")
        x += 0.03 + 0.012 * len(text) + 0.028
    fig.lines.append(plt.Line2D([x + 0.005, x + 0.005], [legend_y - 0.004, legend_y + 0.03],
                                transform=fig.transFigure, color=INK, lw=2.2))
    fig.text(x + 0.016, legend_y + 0.013, "normal run", fontsize=14.5, va="center")
    fig.savefig(path, dpi=300, transparent=True)
    plt.close(fig)


# --- how the model works -------------------------------------------------------------------------------------------

def how_it_works(path, width_in=9.4, height_in=4.6):
    """One real model call from our run (LIBERO-Spatial task 0, call 7): the two pictures exactly as the model got them,
    the run's instruction, and what comes back. Parts and counts from openpi's pi05_libero config (PaliGemma Gemma-2B
    with a Gemma-300M action expert, action_horizon=10, 10 sampling steps) and its LIBERO client (replan_steps=5)."""
    call = RUNS / "recorded-call-spatial0"
    prompt = json.load((call / "calls.json").open())["prompt"]
    table_view, hand_view = (Image.open(call / f"call_07_{v}.png").convert("RGB") for v in ("table", "wrist"))
    fig = plt.figure(figsize=(width_in, height_in))
    ax = mpl_card(fig, width_in, height_in, grid=True)

    def box(x0, y0, x1, y1, fc, ec="none", lw=1.0, r=0.8, shadow=False, ls="-", z=1):
        if shadow:
            ax.add_patch(FancyBboxPatch((x0 + 0.55, y0 - 0.55), x1 - x0, y1 - y0, boxstyle=f"round,pad=0,rounding_size={r}",
                                        fc=PI["ink"], ec="none", zorder=z))
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec,
                                    lw=lw, ls=ls, zorder=z + 0.1))

    def say(x, y, text, size=12, weight="Regular", ha="center", color=PI["ink"], z=5, **kw):
        ax.text(x, y, text, fontproperties=mono(weight, size), ha=ha, va="center", color=color, zorder=z, **kw)

    # the model: one box, two parts (the action expert in gold, as in Pi's own figure)
    box(2.5, 3.2, 61, 43.6, PI["box"], PI["ink"], lw=1.3, r=0.6, shadow=True)
    ax.text(5, 39.6, "π0.5", fontproperties=font_manager.FontProperties(fname=str(FONT_DIR / "InterDisplay-Bold.otf"),
            size=27), ha="left", va="center", color=PI["ink"], zorder=5)
    say(5, 36.4, "one model,\ntwo parts", 11.5, ha="left", linespacing=1.15)
    box(22, 35.0, 58.2, 41.8, PI["gold"], PI["gold_edge"], r=0.5)
    say(40.1, 39.6, "ACTION EXPERT", 13.5, "Bold")
    say(40.1, 36.9, "writes the moves, refining 10 times", 11)
    box(5, 27.4, 58.2, 33.4, PI["sage"], PI["sage_edge"], r=0.5)
    say(31.6, 31.6, "VISION-LANGUAGE MODEL", 13.5, "Bold")
    say(31.6, 29.0, "reads the two pictures and the words together", 11)
    ax.add_patch(FancyArrowPatch((40.1, 33.3), (40.1, 35.1), arrowstyle="-|>", mutation_scale=16, color=PI["ink"],
                                 lw=2.0, shrinkA=0, shrinkB=0, zorder=6))

    # what goes in: pictures and words, cut into pieces the model reads in one row
    box(5, 22.6, 58.2, 27.4, PI["strip"], "#b9cfd1", lw=0.8, r=0.4)
    step = 2.62
    for i in range(20):
        x = 5.55 + i * step
        if x + 2.0 > 57.8:
            break
        words = x > 29.4
        ax.add_patch(FancyBboxPatch((x, 23.35), 2.0, 3.3, boxstyle="round,pad=0,rounding_size=0.35",
                                    fc=PI["salmon"] if words else PI["blue"],
                                    ec=PI["salmon_edge"] if words else PI["blue_edge"], lw=0.6, zorder=2))
    for img, x0, label in ((table_view, 5, "TABLE CAMERA"), (hand_view, 17.2, "HAND CAMERA")):
        ax.imshow(img.resize((672, 672), Image.LANCZOS), extent=(x0, x0 + 10.8, 8.6, 19.4), zorder=3)
        ax.add_patch(Rectangle((x0, 8.6), 10.8, 10.8, fc="none", ec=PI["ink"], lw=1.0, zorder=4))
        ax.add_patch(plt.Polygon([(x0 + 3.9, 19.5), (x0 + 6.9, 19.5), (x0 + 5.4, 22.5)], fc=PI["blue"], ec="none",
                                 zorder=3))
        say(x0 + 5.4, 6.4, label, 11, "Bold")
    box(30.2, 8.6, 58.2, 19.4, PI["salmon"], PI["salmon_edge"], lw=1.0, r=0.6, ls=(0, (3, 2)))
    ax.add_patch(plt.Polygon([(42.7, 19.5), (45.7, 19.5), (44.2, 22.5)], fc=PI["salmon"], ec="none", zorder=3))
    say(44.2, 14.0, "\u201c" + textwrap.fill(prompt, 25) + "\u201d", 12, linespacing=1.3)
    say(44.2, 6.4, "INSTRUCTION", 11, "Bold")

    # what comes back: ten moves, the arm makes five, then the model looks again
    box(65, 13.2, 91.5, 43.6, PI["white"], PI["ink"], lw=1.3, r=0.6, shadow=True)
    say(78.25, 40.6, "10 PLANNED MOVES", 13.5, "Bold")
    for row, (y, fc, ec, ls, note) in enumerate(((33.6, PI["gold"], PI["ink"], "-", "the arm makes these 5"),
                                                 (25.0, PI["paper"], PI["ink2"], (0, (2.5, 1.8)), "the other 5 are dropped"))):
        for i in range(5):
            x = 67.0 + i * 4.75
            ax.add_patch(FancyBboxPatch((x, y), 3.9, 4.4, boxstyle="round,pad=0,rounding_size=0.45", fc=fc, ec=ec,
                                        lw=1.1, ls=ls, zorder=3))
            say(x + 1.95, y + 2.2, str(row * 5 + i + 1), 12, "Bold", color=PI["ink"] if row == 0 else PI["ink2"])
        say(78.25, y - 1.7, note, 11.5)
    say(78.25, 17.4, "each move is 7 numbers:\nshift the hand, turn it,\nopen or close the gripper", 10.5,
        linespacing=1.25)
    ax.add_patch(FancyArrowPatch((58.2, 38.4), (64.9, 38.4), arrowstyle="-|>", mutation_scale=22, color=PI["ink"],
                                 lw=2.4, shrinkA=0, shrinkB=0, zorder=6))
    loop = [(70.5, 12.6), (70.5, 1.5), (10.4, 1.5), (10.4, 3.1)]
    ax.add_patch(FancyArrowPatch(path=matplotlib.path.Path(loop), arrowstyle="-|>", mutation_scale=20,
                                 color=PI["green_dark"], lw=2.6, shrinkA=0, shrinkB=0, joinstyle="round", zorder=6))
    say(72.4, 7.4, "then both cameras\ntake new pictures\nand it plans again", 11.5, ha="left", linespacing=1.25)
    fig.savefig(path, dpi=300, transparent=True)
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


MARKS = OUT / "scene-marks"  # measured in the simulator by poster/scene_marks.py


def ring(canvas, box, pad=2, stretch=1.06):
    """A gold ring with an ink edge around a measured box (224-px coordinates, drawn at SCALE)."""
    l, t, r, b = box
    cx, cy = (l + r) / 2, (t + b) / 2
    rx, ry = (r - l) / 2 * stretch + pad, (b - t) / 2 * stretch + pad
    e = [SCALE * v for v in (cx - rx, cy - ry, cx + rx, cy + ry)]
    d = ImageDraw.Draw(canvas)
    d.ellipse(e, outline=INK, width=11)
    d.ellipse([e[0] + 2.5, e[1] + 2.5, e[2] - 2.5, e[3] - 2.5], outline=PI["gold"], width=6)
    return e


def dashed(canvas, pts, colour, width, dash=7, gap=5):
    """A dashed closed line through points already at SCALE."""
    d = ImageDraw.Draw(canvas)
    seg = list(zip(pts, pts[1:] + pts[:1]))
    on, left = True, dash
    for (x0, y0), (x1, y1) in seg:
        length = math.hypot(x1 - x0, y1 - y0)
        pos = 0.0
        while pos < length:
            step = min(left, length - pos)
            if on:
                f0, f1 = pos / length, (pos + step) / length
                d.line([(x0 + (x1 - x0) * f0, y0 + (y1 - y0) * f0), (x0 + (x1 - x0) * f1, y0 + (y1 - y0) * f1)],
                       fill=colour, width=width)
            pos += step
            left -= step
            if left <= 0:
                on = not on
                left = dash if on else gap


def two_kitchens(path):
    """LIBERO-Goal's one starting table, with gold rings on the seven things its ten jobs use (positions measured in
    the simulator, poster/scene_marks.py), next to four of LIBERO-Spatial's own tables (table camera, first frame of
    the normal run)."""
    marks = json.load((MARKS / "marks.json").open())["goal"]
    goal = tile(Image.open(MARKS / marks["image"]))
    small_gap = 26
    small = (224 * SCALE - small_gap) // 2  # the four small tables together are as tall as the big one
    spatial = [video_frame("repro/spatial", f"original_t{t}_trial00_success.mp4", 0).crop((0, 0, 224, 224))
               .resize((small, small), Image.LANCZOS) for t in (0, 3, 5, 6)]
    obj = marks["objects"]
    rings = {"stove": "flat_stove_1", "wine": "wine_bottle_1", "bowl": "akita_black_bowl_1", "cheese": "cream_cheese_1",
             "plate": "plate_1"}
    for name, key in rings.items():
        ring(goal, obj[key]["box"])
    # label chips: placed beside each ring by hand for legibility; the rings themselves are measured
    for text, (x, y), anchor in (("stove", (60.6, 60), "mb"), ("wine", (124.5, 74), "mb"), ("bowl", (131, 131), "lm"),
                                 ("cheese", (74.5, 155), "mt"), ("plate", (116.4, 178), "mt"),
                                 ("cabinet", (190, 170), "mm"), ("rack", (182, 46), "mm")):
        chip(goal, (int(x * SCALE), int(y * SCALE)), text, PI["gold_soft"], size=34, anchor=anchor)
    pad, gap, head = 44, 64, 150
    size = goal.width
    W = pad + size + gap + 2 * small + small_gap + pad
    H = pad + head + size + 92 + pad
    card = paper_card((W, H))
    x0, y0 = pad, pad + head
    framed(card, goal, (x0, y0))
    xs = x0 + size + gap
    for i, t in enumerate(spatial):
        framed(card, t, (xs + (i % 2) * (small + small_gap), y0 + (i // 2) * (small + small_gap)))
    d = ImageDraw.Draw(card)
    chip(card, (x0, pad), "LIBERO-GOAL", SUITE_CHIP["Goal"], size=44)
    d.text((x0, pad + 88), "ten jobs, one starting table", font=mono_font("Regular", 36), fill=INK)
    chip(card, (xs, pad), "LIBERO-SPATIAL", SUITE_CHIP["Spatial"], size=44)
    d.text((xs, pad + 88), "most jobs have their own table", font=mono_font("Regular", 36), fill=INK)
    d.text((x0, y0 + size + 30), "rings: what the ten jobs use", font=mono_font("Regular", 34), fill=MUTED)
    d.text((xs, y0 + size + 30), "four of its jobs, four tables", font=mono_font("Regular", 34), fill=MUTED)
    card.save(path)


def changes_strip(path):
    """The table picture the model receives, as trained and under three of our changes (LIBERO-Spatial task 7,
    starting state 0, after the wait steps). The plate's old and new spots are measured in the simulator."""
    stills = RUNS / "scene-check" / "stills"
    marks = json.load((MARKS / "marks.json").open())["plate"]
    plate = tile(Image.open(MARKS / marks["image"]))
    old = [(SCALE * c, SCALE * r) for c, r in marks["rings"]["old"]]
    new = [(SCALE * c, SCALE * r) for c, r in marks["rings"]["new"]]
    d = ImageDraw.Draw(plate)
    d.line(old + old[:1], fill=PI["paper"], width=12)  # light halo so the dashes read on wood and on shadow
    dashed(plate, old, INK, 6)
    d.line(new + new[:1], fill=INK, width=11)
    d.line(new + new[:1], fill=PI["gold"], width=6)
    picks = [
        (tile(Image.open(stills / "t7_unchanged_table.png")), "AS TRAINED", PI["box"]),
        (tile(Image.open(stills / "t7_cam_s4_table.png")), "TABLE CAMERA 40°", PI["gold_soft"]),
        (tile(Image.open(stills / "t7_cam_s5_table.png")), "TABLE CAMERA 75°", PI["gold_soft"]),
        (plate, "PLATE MOVED 35 CM", PI["gold_soft"]),
    ]
    pad, gap = 40, 40
    w = picks[0][0].width
    card = paper_card((2 * pad + 4 * w + 3 * gap, 2 * pad + w + 10))
    for i, (t, text, fill) in enumerate(picks):
        x = pad + i * (w + gap)
        framed(card, t, (x, pad))
        chip(card, (x + 18, pad + 18), text, fill, size=50)
    card.save(path)


def three_robots(path, width_in=9.4, height_in=1.95):
    """The problem statement as a picture: three robots that score the same on the test and fail in different
    places. Not data; the three are the possibilities the experiments tell apart."""
    fig = plt.figure(figsize=(width_in, height_in))
    ax = mpl_card(fig, width_in, height_in, grid=True)
    ax.text(3, 16.6, "THREE ROBOTS, ONE SCORE", fontproperties=mono("Bold", 12.5), va="center", color=INK)
    cards = (("GOES BY THE WORDS", PI["salmon"], "fails when it\ncan't read\nthe request"),
             ("GOES BY ITS EYES", PI["blue"], "fails when one\ntable fits\nmany jobs"),
             ("GOES BY HABIT", PI["sage"], "fails when\nanything is\nmoved"))
    for i, (head, colour, fails) in enumerate(cards):
        x0, x1, y0, y1 = 3 + i * 30, 31 + i * 30, 1.8, 14.0
        ax.add_patch(FancyBboxPatch((x0 + 0.5, y0 - 0.5), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=0.6",
                                    fc=INK, ec="none", zorder=1))
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=0.6",
                                    fc=PI["white"], ec=INK, lw=1.2, zorder=2))
        ax.add_patch(FancyBboxPatch((x0 + 0.5, y1 - 3.6), x1 - x0 - 1.0, 3.1, boxstyle="round,pad=0,rounding_size=0.4",
                                    fc=colour, ec="none", zorder=3))
        ax.text((x0 + x1) / 2, y1 - 2.05, head, fontproperties=mono("Bold", 11.5), ha="center", va="center",
                color=INK, zorder=4)
        ax.text(x0 + 1.6, 7.9, "98%", fontproperties=font_manager.FontProperties(
            fname=str(FONT_DIR / "InterDisplay-Bold.otf"), size=25), ha="left", va="center", color=INK, zorder=4)
        ax.text(x0 + 1.7, 3.9, "on the test", fontproperties=mono("Regular", 10), ha="left", va="center", color=MUTED,
                zorder=4)
        ax.text(x0 + 13.2, 6.3, fails, fontproperties=mono("Regular", 10.5), ha="left", va="center", color=INK,
                linespacing=1.25, zorder=4)
    fig.savefig(path, dpi=300, transparent=True)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    setup_matplotlib()
    rows, base = table()
    write_table(rows, base, OUT / "numbers.md")
    results_chart(rows, OUT / "results-chart.png")
    how_it_works(OUT / "how-it-works.png")
    two_kitchens(OUT / "two-kitchens.png")
    changes_strip(OUT / "what-we-changed.png")
    three_robots(OUT / "three-robots.png")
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
