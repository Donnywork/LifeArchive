---
title: Configuration guide
description: Choose a site name, languages, local port and optional GitHub blog.
type: docs
---

**Edit only `vault/config.json` in the application folder.** The first launch creates this file. If it is missing, run `python3 life.py setup` from the app directory. On Windows use `py -3` in place of `python3`.

`config.example.json` supplies defaults for new users. LifeArchive manages the cache in `.local/`. Leave both alone when changing your preferences.

## Start with the defaults

This complete configuration works without a blog. Save it as UTF-8. Stop the previous preview with Ctrl+C, then run `python3 life.py dev` to apply changes.

```json
{
  "name": "",
  "languages": ["zh", "en"],
  "blog": {
    "enabled": false,
    "repository": ""
  },
  "server": {
    "port": 1313
  }
}
```

| Preference | Field | Example |
| --- | --- | --- |
| Site title | `name` | Enter `"My journal"` or leave it empty for LifeArchive |
| Default language | `languages` | `["en", "zh"]` for English first, `["zh", "en"]` for Chinese first |
| One language | `languages` | `["en"]` or `["zh"]` keeps both original files |
| Local port | `server.port` | Set `1314` and open `http://127.0.0.1:1314/` |

For a single session use `python3 life.py dev --port 1314` or `make dev PORT=1314`. Choose another free port if the demo is already using 1314.

## Read a GitHub blog

1. Install Git. On GitHub open a trusted Hugo source repository and select **Code → HTTPS**. Copy the clone URL ending in `.git`. Avoid website URLs and never include credentials.
2. Check for a section file for each enabled language, such as `content/blog/_index.en.md` and `content/blog/_index.zh.md`. Posts can live under `content/blog/my-post/` as `index.en.md` and `index.zh.md`. Other layouts and custom shortcodes may need adaptation.
3. Set `blog.enabled` to `true` and paste the clone URL into `blog.repository`. This example shows only the value of the `blog` field. Replace OWNER and REPO.

```json
{
  "enabled": true,
  "repository": "https://github.com/OWNER/REPO.git"
}
```

4. Run `python3 life.py dev`. The first run downloads the blog. Later runs check GitHub for updates. Look for the branch and commit in the terminal and blog posts on the home page. Use `python3 life.py sync` to update without opening the site.

Sync downloads into `.local/blog/` and never writes private notes to the blog repository. Set `enabled` back to `false` and restart to hide the blog. The cached copy stays on disk. Future backups will omit it.

**After moving to another computer**, the launcher opens the snapshot in `vault/blog/` first. To resume updates, install Git and run `python3 life.py sync` once. The launcher will check for updates on subsequent starts.

## Troubleshooting

- **Changing repositories**. Stop the server, inspect `git -C .local/blog status -sb` and save any local work. Move the old checkout outside the app, change the URL and run `dev`. A mismatched origin stops the update.
- **No connection or invalid blog URL**. Use `python3 life.py notes` for notes alone. With the correct URL, `python3 life.py offline` can read a cached checkout with Git or a matching snapshot without Git.
- **Invalid JSON**. Check double quotes, commas and braces. Use an integer from 1 to 65535 for the port. Use lowercase `true` or `false` for the switch. Leave both values unquoted.
