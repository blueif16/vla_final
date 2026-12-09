# Our poster

Our CS 6180 poster is a PowerPoint file, built on Khoury College's poster template. This page says where the file is,
what's on it so far, and exactly how an agent edits it. If you change the poster, update "What's on it now" below in
the same turn, so the next agent starts from the truth.

What goes on the poster is decided in [`content.md`](content.md), the master copy: its text, its pictures, the open
choices and the source of every number. Change the content there first, then copy it into PowerPoint. The pictures
come from [`make_figures.py`](make_figures.py) and live in `assets/`.

## Where the file is

The poster is on Shiran's Windows computer, outside this repo:

- Windows: `C:\Users\ran\Downloads\Research Poster Template_36x24-3.pptx`
- From WSL: `/mnt/c/Users/ran/Downloads/Research Poster Template_36x24-3.pptx`

An untouched copy of the template sits next to it as `Research Poster Template_36x24-3.original.pptx`. Don't edit that
copy; it's there so we can always go back.

The template is called "New Khoury Slide Design". It has one slide, 36 × 24 inches, which PowerPoint measures as
2592 × 1728 points. Its own title text says the fonts and sizes are ours to choose.

## What's on it now

Checked on 2026-12-09, after draft 2 of [`content.md`](content.md) was put on the poster and saved, and again after
the renovation the same day (one look for every picture, conclusions that say what the results mean, a picture to fill
the left column). A copy of the file from just before draft 2 is
`Research Poster Template_36x24-3.before-draft2.pptx`, next to it in Downloads.

- Every box holds draft 2's text, which is still a draft (see "Still open" in `content.md`). The title is option 1,
  "Words, eyes or habit? What a robot AI really relies on, tested in 2,412 kitchen runs", standing in until Shiran
  and Jingyi pick one.
- The headings now read BACKGROUND, PROBLEM STATEMENT, APPROACHES, RESULTS and CONCLUSIONS, without the template's
  "(or ...)" hints. The References heading is gone: the references sit in one line of 13 pt grey text along the
  bottom margin, under the three columns, because the right column had no room for them.
- Every picture shares one look, Physical Intelligence's diagram palette on paper cards (`content.md`, "One look
  for every picture"). The diagram shows one real model call from our runs; the kitchens and the plate frame carry
  rings measured in the simulator by `poster/scene_marks.py`.
- The conclusions open with the answer to the title's question and then say what the results mean, in three bold-led
  paragraphs: a high score doesn't prove a robot listens, its mistakes look like work, it looks but only so far.
- Pictures: `how-it-works.png` and `three-robots.png` in the Background column (the second under the problem
  statement), `two-kitchens.png` and `what-we-changed.png` in Approaches, and `results-chart.png` (rendered 8.75 in
  wide, placed at 600 pt) in Results. The two "moment" frames from `content.md` aren't on the poster, for lack of room.
- PowerPoint reads the pictures from `C:\Users\ran\Downloads\poster-assets\`, copies of `poster/assets/`. After
  `make_figures.py` rebuilds a picture, copy it there and replace it on the slide (delete it, add the new file at the
  same left, top and width, and give it the old name).
- Text sizes: body 24 pt (the template's was 27), the two-test-sets text 22 pt, conclusions 19 pt with 4 pt after
  each paragraph and the limits line at 15 pt in grey, captions 16 to 17 pt, the chart's reading key 15 pt. The
  template's bullets are turned off in every body box.
- Positions that moved in the renovation (points): Key results chart top 1156, H Conclusions 1224, Content
  Placeholder 26 1287; Fig two kitchens 884 (560 wide, now 375 tall), Content Placeholder 25 1268, Fig what we changed
  1384, Cap what we changed 1572; Fig three robots 175.04 / 1480, 682.09 wide.
- The author line reads "Jingyi Fu and Shiran Wang · Group 19 · CS 6180, Khoury College". The template also asked for
  an adviser's name, and we haven't added one.
- The fonts are the ones Shiran chose on 2026-12-09 (see "Fonts" below): Inter Display Bold for the title, Inter
  SemiBold for the author line, Berkeley Mono Bold for the section headings, and Inter for everything else.

`ppt_check_layout` reports no errors. Its four warnings are expected: the title, the author line and the references
start a little left of the columns, as the template places them, and the heading row's gaps are uneven, as in the
template.

## How an agent edits it

Claude Code runs in WSL, while PowerPoint runs on Windows. An MCP server called `powerpoint` connects the two. It is
[ppt-mcp](https://pypi.org/project/ppt-mcp/) by ykuwai (version 3.3.1, MIT licence, checked 2026-12-09), and it drives
the real PowerPoint window over COM. You see each change appear in PowerPoint as it happens, and the previews it
returns are drawn by PowerPoint itself, so they show what PowerPoint will print. We chose it over editing the file's XML (as
Anthropic's `pptx` skill does) because the XML route needs LibreOffice to draw a preview, and LibreOffice can lay out fonts
and fit text differently from PowerPoint.

### Setting it up

The server runs through uv on Windows. On Shiran's computer it's registered for this repo only, and only for Shiran:

```bash
claude mcp add --scope local powerpoint -- /mnt/c/Users/ran/.local/bin/uvx.exe ppt-mcp
```

It isn't in a shared `.mcp.json`, because that path belongs to one Windows user. On another computer you need
PowerPoint and [uv](https://docs.astral.sh/uv/) installed on Windows, and then the same command with your own path to
`uvx.exe`. Restart Claude Code afterwards, because MCP tools load when a session starts.

### Calling the tools

The server works in catalog mode, so its tools aren't called directly. `ppt_describe()` lists all of them,
`ppt_describe(["ppt_set_text", ...])` gives the arguments of the ones you name, and `ppt_run` or `ppt_run_steps` runs
them. Pass the poster's full Windows path as `presentation` on every call. That keeps the call on our file even if
another deck is open.

### The steps for an edit

1. Open the file with `ppt_open_presentation`, giving the Windows path. Opening it also makes it the deck the server
   works on.
2. Read what's there with `ppt_get_all_text`, and get the shapes with `ppt_list_shapes` (slide 1).
3. Change wording with `ppt_find_replace_text`, or with `ppt_set_text` and `search_text`. Both keep the font, size and
   colour of the text they replace. If you give `ppt_set_text` plain `text` instead, it replaces the whole box and
   flattens its formatting.
4. Run `ppt_check_layout` on slide 1 and act on what it reports. Then look at the slide with `ppt_get_slide_preview`,
   whose image has 2 pixels per point.
5. Save with `ppt_save_presentation`, which overwrites the file. To try something without keeping it, close the deck
   with `ppt_close_presentation` (`save_changes: false`, `keep_powerpoint_open: true`) and open it again.

Two findings from `ppt_check_layout` are expected until the poster is filled in. It reports that the title overflows
its box, because the placeholder text is longer than a real title will be, and it reports every content box as an
empty placeholder.

### The shapes on the slide

Every shape now has a name of its own, so use names, not indices: indices shift whenever a shape is added or deleted.
Read on 2026-12-09.

| Name | What it is |
|---|---|
| Title 8 | the title, Inter Display bold, 86 pt |
| Content Placeholder 9 | the author line, Inter SemiBold, 43.2 pt |
| H Background, H Problem, H Approaches, H Results, H Conclusions | the section headings, TX-02 bold, 37.8 pt |
| Content Placeholder 1 | Background text |
| Fig how it works, Cap how it works | the diagram of the model and its caption |
| Content Placeholder 2 | Problem statement text |
| Fig three robots | the "three robots, one score" picture under the problem statement |
| Content Placeholder 7 | Approaches text, upper (the bold lead and how we tested) |
| Fig two kitchens | the LIBERO-Goal and LIBERO-Spatial starting tables |
| Content Placeholder 25 | the text on the two test sets |
| Fig what we changed, Cap what we changed | the strip of the table camera's view and its caption |
| Content Placeholder 24 | the Results lead sentence |
| Fig results chart, Key results chart | the results chart and its reading key |
| Content Placeholder 26 | Conclusions text, with the limits line as its last paragraph |
| References | the references line along the bottom margin |

## Fonts

Shiran chose option 1 below on 2026-12-09: Inter for everything people read, and Berkeley Mono only for the section
headings. It's applied to the poster and saved. Keep to it when you add text:

- Body text needs nothing. The theme's font is now Inter, so text typed into any content box comes out in Inter at the
  box's own size. Claude checked this by typing into the Background box and reading the font back, then discarded the
  test.
- The title is "Inter Display" with bold on, and the author line is "Inter SemiBold" with bold off.
- A new section heading is "TX-02" with bold on, at 37.8 pt like the others.
- Berkeley Mono has no π. If a heading ever needs π0.5, write it with `ppt_set_text` and `runs`, and put the "π" in a
  run of its own in "Geist Mono" with bold on (see the findings below).

### How we chose

On 2026-12-09 Claude set the same sample content in six ways on the live poster:
a sample title with π0.5 in it (only a test, not a title we chose), the README's paragraph about π0.5 on LIBERO, our
five experiments as a bullet list, and our reproduction numbers. Claude exported each one and then closed the poster
without saving. The pictures are in `C:\Users\ran\Downloads\poster-font-test\`:

| File | Title | Author line | Section labels | Body text |
|---|---|---|---|---|
| `0-template-arial-calibri.png` | Arial Bold | Arial Bold | Arial Bold | Calibri |
| `1-inter-with-berkeley-bold-labels.png` | Inter Display, bold | Inter SemiBold | TX-02, bold | Inter |
| `2-berkeley-mono-only-weight-mix.png` | TX-02 ExtraBold | TX-02, 38 pt | TX-02 SemiBold | TX-02, 24 pt |
| `3-geist-and-geist-mono.png` | Geist, bold | Geist Medium | Geist Mono SemiBold | Geist |
| `4-berkeley-mono-display-neue-haas-text.png` | TX-02, bold | TX-02 Medium, 38 pt | TX-02 SemiBold | Neue Haas Grotesk Text Pro |
| `5-inter-only.png` | Inter Display, bold | Inter Medium | Inter SemiBold, letters spread 1.5 pt | Inter |

Where the table gives no size, the template's size stands: title 86 pt, author line 43.2 pt, labels 37.8 pt and body
27 pt. In options 2 and 4 the author line drops to 38 pt because Berkeley Mono is wider, and at 38 pt it measured
1411 pt of the 1448 pt its box gives it.

Shiran liked a first try of option 1, which had lighter labels, and asked to see a single unified font and mixes of
weights next to it. That's why options 2 to 5 exist. After looking at all of them, Shiran chose option 1.

What we found, all on Shiran's computer on 2026-12-09:

- Berkeley Mono is installed in every weight from Thin to Black, with obliques. Windows calls it "TX-02". Regular and
  Bold are "TX-02" with bold off or on, and every other weight has its own name, such as "TX-02 SemiBold" or
  "TX-02 ExtraBold". Most of the family had been installed since October. Claude only re-registered Regular and
  Medium from the package in `C:\Users\ran\Downloads\Berkeley Mono TX-02 2.002\`, and moved two older copies of those
  to `C:\Users\ran\Downloads\berkeley-mono-old-install-backup\`. PowerPoint only sees a new font after it restarts.
- Berkeley Mono has no Greek letters (π, α, β) and no ≈, which we read from the font file's character map. Left alone,
  PowerPoint draws the π in "π0.5" from a fallback font that doesn't match. Options 2 and 4 fix this by setting that
  one character in Geist Mono, at the same weight as the text around it. To do it, write the text with `ppt_set_text`
  and `runs`, putting "π" in a run of its own. Every new π0.5 in Berkeley Mono text needs the same treatment, so check
  for it after every edit.
- Geist, Geist Mono, Inter, Inter Display and Neue Haas Grotesk Text Pro all have π. Instrument Serif, which is also
  installed, doesn't, so it can't set a title with π0.5 in it.
- Neue Haas Grotesk Text Pro is one of Office's cloud fonts. It sits in Office's font cache rather than in Windows'
  font folder, and Microsoft 365 downloads it by itself on any computer where the file is opened.
- People most often pair Berkeley Mono with grotesque sans-serif fonts, such as FK Grotesk and Suisse Int'l
  ([maxibestof.one](https://maxibestof.one/typefaces/berkeley-mono), checked 2026-12-09). Inter, Geist and Neue Haas
  Grotesk are in that family of designs. U.S. Graphics, the maker of Berkeley Mono, doesn't offer a sans-serif
  companion of its own.
- The template's upper Approaches body box (index 7) sits 3.8 pt lower than the boxes beside it, and
  `ppt_check_layout` reports it as misaligned. It came that way in the template, and we've left it.

The computer that prints the poster probably won't have Berkeley Mono or Inter. So export a PDF for printing, or turn on File → Options → Save → "Embed fonts in the file" before sending the .pptx.
