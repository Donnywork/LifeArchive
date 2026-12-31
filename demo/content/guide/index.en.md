---
title: Get started
type: docs
description: Download LifeArchive, write a bilingual entry and find it on your own timeline.
---

In four steps you’ll have a bilingual entry on your own computer. The defaults work without an account or a blog.

## 1. Download and launch

[Download LifeArchive (ZIP)](https://github.com/Donnywork/LifeArchive/archive/refs/heads/main.zip) and extract it. Open a terminal in the folder containing `Makefile`. Connect to the internet and run the following command.

```sh
make start
```

The first launch downloads and verifies Hugo and the OINK theme. After `Ready.` your browser opens your local archive. An empty timeline is normal. **Leave the terminal open.** If the browser doesn’t open, follow the address printed in the terminal.

**You need Python 3.9+ and GNU Make.** If a command is missing, install [Python](https://www.python.org/downloads/) or use the command below for Make. Reopen the terminal afterwards.

| System | Install Make |
| --- | --- |
| macOS | `xcode-select --install` |
| Windows (PowerShell) | `winget install -e --id ezwinports.make` |
| Ubuntu / Debian | `sudo apt install make python3-venv` |

You can also double-click `start.command` on macOS or `start.cmd` on Windows. Use `make setup` to install or retry downloads without starting the preview.

## 2. Create an entry

Open a second terminal in the same folder and create an entry about a walk.

```sh
make new ENTRY=life/river-walk
```

Open the new folder at `vault/content/life/river-walk/`. Each entry has its own folder with two Markdown files. Both versions can use photos you place alongside them.

## 3. Write down one detail

Open `index.en.md` in a text editor and replace its contents with the example below. Keep both lines of `---`.

```markdown
---
title: The bridge after the rain
date: 2025-04-26
description: I followed the river to the old pier and found a blue umbrella.
params:
  tags: ["walks", "old-pier"]
---

The paving stones were still shining. The repairman had opened a blue umbrella on the lowest stone seat.
```

Replace `index.zh.md` in the same folder with the Chinese version.

```markdown
---
title: 雨后的石桥
date: 2025-04-26
description: 我沿着河走到旧码头，发现了一把蓝伞。
params:
  tags: ["walks", "old-pier"]
---

雨刚停，桥上的石板还亮着。修伞师傅把一把蓝伞撑在最矮的石墩上。
```

Only the title is required. The `date` sets the position on the timeline. If you don’t remember the date, remove that line and the entry will appear under “Undated”. The optional `description` is the summary on the home page.

The `params.tags` list is optional. Indent `tags` two spaces under `params:` as shown above. Use a list even for one tag, such as `tags: ["walks"]`, or leave `tags: []` for none. Choose your own names and use the same ones in both languages so Hugo can link the translated tag pages. Start any headings in the body with `##`.

## 4. Find it on your timeline

Save both files and return to the home page from step 1. Select English and find *The bridge after the rain* under **2025 → Apr 26**. Try the Life filter. Open the entry, switch to 简体中文 and check that you see 雨后的石桥.

Add `walks` to another entry. Choose **All tags** on the home page and follow the tag to read both entries together.

To display “Walks” and “散步”, copy `demo/content/tags/walks/` to `vault/content/tags/walks/` and edit only the `title` in each file. If you already used `散步` as a tag, change those entries to use `walks` first. Display names can include special characters. For example, use `c-sharp` as the ID and `C#` as the title. See [Hugo’s guide to term names](https://gohugo.io/content-management/taxonomies/#term-names).

You can now replace the example with your own memory. Press `Ctrl+C` in the original terminal to stop the preview. Next time, launch the app as in step 1 and edit the same files.

> **Tags or spacing look wrong?** Run `make lint FILE=vault/content/life/river-walk` to check this entry. Replace `lint` with `fmt` to tidy blank lines. The first use downloads the optional tools. Your notes stay on your computer.

## What else can I write about?

Replace `life/river-walk` in step 2 with any of the paths below. Choose a short name after the slash using lowercase letters, numbers and hyphens.

| Topic | Example path | A question to start with |
| --- | --- | --- |
| Projects | `projects/reading-map` | Where did the first person to try it get stuck? |
| Work | `work/library-desk` | What did I leave for the next shift? |
| Learning | `learning/place-names` | Which example did I use to test my hunch? |
| Life | `life/river-walk` | What was different on my walk today? |
| Reflections | `reflections/scope` | What alternative did I give up, and why? |

## Back up or move

Your personal files live in `vault/`. Put unsorted notes in `inbox/` and original attachments in `evidence/`. Both stay off the site.

| Goal | Run in the app folder |
| --- | --- |
| Back up data | `make export` |
| Encrypt a backup with a password | `make export-encrypted` |
| Restore a plain backup | `make import FILE=backup.zip` |
| Restore an encrypted backup | `make import FILE=backup.zip.enc` |
| Move the app and data together | `make pack` |

Backups appear in `dist/`. To restore, replace the example after `FILE=` with the actual path. The destination archive must be empty. On macOS, Linux or PowerShell, use single quotes if the path contains spaces or `$`, as in `make import 'FILE=dist/notes $1.zip'`. To use a migration package, extract it and run `make start`.

**Only `make export-encrypted` encrypts your data.** Enter your password twice when prompted. The terminal hides the characters you type. Import detects AES-256 backups and asks for the password. The first encrypted export or restore on each computer downloads the required library. Keep the password separately in a safe place. Lost passwords cannot be recovered.

Plain backups and migration packages contain unencrypted records and original attachments. To move securely, download the app on the new computer and import the `.zip.enc` file. Use `make app` to share the application.

See the [configuration guide](../configuration/index.en.md) for your name, languages, port and GitHub blog. For a temporary port, run `make start PORT=1320`.
