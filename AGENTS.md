# AGENTS.md

This is the CS 6180 final project of Jingyi Fu and Shiran Wang, about vision-language-action models (VLAs). On
2026-11-11 the team chose a direction: small experiments on what π0.5 actually goes by (the words, its cameras, the
layout it remembers), first in LIBERO's kitchen scenes and then on laundry folding in simulation. `topic.md` has the
question, the stages, the experiments and the steps. No code has been written yet. The chapters in `docs/learn/` (also
a website, https://blueif16.github.io/vla_final/) teach the background. `docs/learn/` also holds a second, separate series on
reinforcement learning (`rl-*.md`, its own table in `docs/learn/README.md`); it is background, not a project decision,
and its sources are in `library/rl.yaml`.

## If someone asks you to teach them this

The chapters in `docs/learn/` are written to be taught in order. Their index is `docs/learn/README.md`.

1. Ask what they already know about robot learning, VLAs and LIBERO, and what they need it for. Skip or slow down from
   their answer.
2. Teach one chapter at a time. Start from the chapter's concrete case, ask them to predict what happens before you
   tell them, and give the answer plainly if they get stuck.
3. Before moving on, ask the chapter's "Check yourself" questions. Each chapter names a wrong belief newcomers often
   hold; listen for it.
4. Answer from the chapters and the sources they cite. If the chapters don't cover a question, say so, then look it up
   and give the source.
5. End each session by asking them to say in two sentences what they now understand and what is still fuzzy. Note the
   fuzzy part and start there next time.

## What is decided and what is open

`docs/learn/06-where-we-stand.md` is the only place that says what the team has decided. Anything not listed there as
decided is open, including the options in that chapter and any idea in the other chapters. Never present an open item
as the plan. When the team decides something together, move it to "Decided" with the date and who decided.

## The poster

Our CS 6180 poster is a PowerPoint file on Shiran's Windows computer, outside the repo. Before you touch it, read
`poster/README.md`. It says where the file is, what's on it now, how to edit it through the `powerpoint` MCP server
(which drives the real PowerPoint), the shapes and their indices, and what's still open, such as the title and the
fonts. After an edit, update that page's "What's on it now" in the same turn.

## Writing in this repo

New chapters follow the shape in `.claude/skills/teaching/SKILL.md`, and their web pages follow
`.claude/skills/teaching-web/SKILL.md`. Check `library/` before searching the web, and record every new clip time,
image licence or checked number there. Every fact carries its source and the date it
was checked, and our own readings are labelled as ours. Numbers are copied from their source, never rounded into new
ones.

## Facts that are easy to get wrong

- `pi05_libero` gets two camera images and the instruction, and no robot state (`discrete_state_input=False` in
  openpi's `pi05_libero` config). In LIBERO the state is the hand's position and rotation and the two finger
  positions; openpi's client still sends it and the model's input code drops it. Chapter 2 explains how we read this
  from the code.
- openpi's fine-tuning doesn't use knowledge insulation, so `pi05_libero`'s fine-tune updated the VLM too. Insulation
  was used only in pre-training `pi05_base` (openpi issue #649, Physical Intelligence, 2025-09-11).
- Only LIBERO-Goal has all ten tasks starting from the same scene. In the other suites the scene identifies the task
  for all but two pairs. In LIBERO-Spatial, "the bowl on the stove" and "the bowl on the wooden cabinet" share a
  starting table, and in LIBERO-10 so do the two "put both … in the basket" tasks in LIVING_ROOM_SCENE2 (checked in
  LIBERO's task files, 2026-11-11; chapter 3).
- The blank-instruction numbers for `pi05_libero` are already published (LIBERO-CF, Table I). See chapter 5.
