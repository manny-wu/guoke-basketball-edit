# Guoke Basketball Edit

[中文](README.md) · [Download v1.0.0](https://github.com/manny-wu/guoke-basketball-edit/releases/download/v1.0.0/guoke-basketball-edit-v1.0.0.zip) · [MIT license](LICENSE)

A local basketball editor and Codex skill. Create a player-grouped highlights reel and a Top 10 countdown from reviewed scoring events. The Python CLI runs without an API key or subscription. An AI assistant is optional.

## Run

Use Python 3.11–3.13 with a virtual environment. On Windows use .venv/Scripts/python.exe in place of .venv/bin/python.

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/scan.py game.mp4 review 0.56 0.19 0.038 0 90
.venv/bin/python scripts/edit.py job.json both
.venv/bin/python -m unittest discover -s tests
```

The optional scanner takes a new review folder, normalized rim center x/y, rim width divided by frame width, start seconds and duration. It flags motion. Review the contact sheets and footage for misses, warmups, duplicates and missed plays. Recalibrate after camera moves. A human or video-capable assistant assigns player IDs and ranks.

Before editing, copy [the example](job.example.json) to job.json and replace the paths and events. Paths resolve against the manifest directory. Use only trusted local media. Each event needs a zero-based source index src, basket time t in seconds, and a player ID. Ranked plays also need consecutive ranks starting at 1, short cn and en labels, and optionally focus [x, y, zoom] in normalized frame coordinates. Mark three-pointers with three set to true. Maximum two threes and ten ranked plays.

- all groups clips by player and merges overlapping windows from five seconds before each basket to two seconds after. Shared windows belong to the first scorer.
- top plays the countdown in descending rank order. Each 15-second segment includes a three-second title, seven seconds of live action and five seconds of 0.5× replay.
- both exports both reels. Existing names get a numeric suffix.

Per-event local files can supply opening (first title), voice (live), replay (slow motion), music (full segment) or transition (first 90 frames of a 30 fps custom rank card). Defaults use court audio and generated graphics. No original game footage, announcer recordings or institution marks are included.

Tested on Windows with Python 3.13. Install a CJK font and DejaVu Sans on Linux, or set GUOKE_FONT to a suitable font file. Set GUOKE_QSV=1 to try Intel acceleration. For Codex, install the repository under the skills directory as guoke-basketball-edit and invoke $guoke-basketball-edit with the recording. Third-party services may have separate costs.
