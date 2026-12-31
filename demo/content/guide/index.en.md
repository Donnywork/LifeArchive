---
title: User guide
type: docs
description: Write your first bilingual entry and move it to another computer.
---

This public demo follows Xiaoman, a fictional library volunteer. Press `/`, search for “map”, open a result and switch languages. Keep your own archive on your computer.

[Change your name, languages, port or blog](../configuration/index.en.md)

<!-- download -->

## Open the app

Download the application ZIP and extract it to a personal folder. Install Python 3.9 or later. The first launch downloads Hugo and the theme.

- **macOS** Open `start.command` or run `sh start.command`.
- **Windows** Double-click `start.cmd`.
- **Linux** Run `sh start.command` from the extracted directory.

The browser opens your own empty archive. Press `Ctrl+C` in the terminal to stop it. You can use the app without a GitHub account.

## Write your first entry

Open another terminal in the app directory. On Windows use `py -3` in place of `python3`.

```bash
python3 life.py new projects/reading-map
```

Edit `index.zh.md` and `index.en.md` under `vault/content/projects/reading-map/`. Give the project a title and describe what you did. Save the files and check the timeline.

Replace `projects` with `work`, `learning`, `life` or `reflections` for other topics. The preview excludes original notes in `vault/inbox/` and source files in `vault/evidence/`.

## Back up or move

Run `python3 life.py export` for a data backup or `python3 life.py pack` for a complete copy. Unzip the complete copy on another computer and follow the same launch steps. The private ZIP includes original attachments and is unencrypted. Keep it private.
