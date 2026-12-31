# LifeArchive

[Live demo](https://donnywork.github.io/LifeArchive/en/) · [中文](README.md)

LifeArchive is a bilingual personal archive that lives on your computer. Write Markdown entries about projects, work, learning, life and decisions. Browse by year, filter by section, follow tags across entries or search the full text in your browser. No account required.

## [Get started · Write your first entry →](demo/content/guide/index.en.md)

Install Python 3.9+ and GNU Make, then run `make start` in the project folder. The first launch downloads Hugo and the OINK theme automatically. Your files live in `vault/`.

Curious to see an example? [Read Xiaoman’s story](https://donnywork.github.io/LifeArchive/en/), starting with a river drawn on a library desk. The people, books and events in the demo are fictional.

## Where do my files go?

```text
LifeArchive/
├── vault/                         Personal files, ignored by Git
│   ├── content/
│   │   ├── life/river-walk/        One folder per entry
│   │   │   ├── index.en.md         English text
│   │   │   ├── index.zh.md         Chinese text
│   │   │   └── bridge.jpg          Optional shared photo
│   │   ├── projects/
│   │   ├── work/
│   │   ├── learning/
│   │   └── reflections/
│   ├── inbox/                     Unsorted notes, excluded from the site
│   ├── evidence/                  Original attachments, excluded from the site
│   └── config.json                Name, languages, port and optional blog URL
├── demo/content/                  Fictional sample and guides
├── archetypes/                    Writing templates
├── .local/                        Local tools and cached blog
└── dist/                          Exported ZIPs
```

**Use `make export-encrypted` for encrypted backups.** Plain `make export` and `make pack` include unencrypted private data. Only share the application package from `make app`.

## Further reading

- [Personal settings](demo/content/configuration/index.en.md) covers languages, ports, GitHub blog sources and offline reading.
- The [maintenance notes](MAINTENANCE.md) and [contributor guide](AGENTS.md) are in Chinese.
