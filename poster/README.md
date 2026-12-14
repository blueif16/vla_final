# Our poster

Our CS 6180 poster is a PowerPoint file, and the file itself isn't in this repo. Everything on it starts here.

[`content.md`](content.md) is the poster's text. It also lists the choices still open, the source of every number on
the poster, what we planned before the runs and what we found afterwards, and where we departed from the plan.

The numbers in the poster's chart come from `python3 stage1/results_table.py`, which counts the episode records and
writes [`stage1/results/table.md`](../stage1/results/table.md). [`make_figures.py`](make_figures.py) draws the chart
from the same function, and it draws the poster's other pictures from our records, stills and videos.
[`scene_marks.py`](scene_marks.py) measures in the simulator where things sit in two of those pictures, so the rings
drawn on them come from the scene's geometry. The pictures are in [`assets/`](assets/).

`make_figures.py` needs matplotlib, Pillow, ffmpeg and the Inter font, and it cuts some frames from the episode
videos, which stay on our machine. So the chart can be checked from a clone, while those frames can't be rebuilt from
one.
