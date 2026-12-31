# LifeArchive

[Live demo](https://donnywork.github.io/LifeArchive/en/) · [中文](README.md) · [Configuration guide](demo/content/configuration/index.en.md) · [User guide](demo/content/guide/index.en.md)

LifeArchive is a local, bilingual Markdown archive for projects, work, learning, everyday life and reflections. Browse a timeline, switch languages and search full text in your browser. You can optionally read a public Hugo blog alongside your own notes.

![Xiaoman’s fictional sample archive](docs/demo-en.png)

## Try it

Download and extract the application. Install Python 3.9 or later. Run commands in the extracted folder. On Windows, replace `python3` with `py -3`.

- Run `python3 life.py demo` and open the [English sample](http://127.0.0.1:1314/en/). The demo uses fictional entries only.
- For your own empty archive, double-click `start.cmd` on Windows or run `sh start.command` on macOS or Linux. The first launch fetches Hugo and the theme. Press Ctrl+C to stop.
- To use Make, run `make setup` once and `make dev` to start. Open [your archive](http://127.0.0.1:1313/en/).

## Add a note

Run `python3 life.py new projects/reading-map`. Choose any of `projects`, `work`, `learning`, `life` or `reflections`. Each folder contains a pair of Markdown files. Turn the title and prompts into your own entry. See the [example](demo/content/projects/reading-map/index.en.md).

```text
vault/
├── content/projects/reading-map/
│   ├── index.zh.md
│   └── index.en.md
├── inbox/           Unsorted material, excluded from the site
├── evidence/        Original attachments, excluded from the site
└── config.json      Display name, languages, blog and port
```

Your vault stays on this computer. The [configuration guide](demo/content/configuration/index.en.md) explains how to choose a language, change the port and connect a GitHub blog.

## Move or back up

- `python3 life.py pack` creates a portable ZIP of the app, theme, vault and optional cached blog. Extract on another computer and launch as above. A machine without Hugo needs internet access once.
- `python3 life.py export` backs up data only. Restore into a fresh app with `python3 life.py import backup.zip`.
- `python3 life.py app` produces the shareable app with fictional examples. The other ZIPs in `dist/` contain private, unencrypted data, including attachments. Keep them private.

CI skips documentation-only changes and tests shared code on Linux, macOS and Windows in parallel. After the relevant checks pass, run GitHub Pages manually from `main` to publish the isolated example. Never publish your private site or vault.
