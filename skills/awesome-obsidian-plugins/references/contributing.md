# Contributing to the index

`plugins.json` is generated. Edit the sources, never the JSON by hand.

| Source | Feeds |
| --- | --- |
| `README.md` plugin tables | `tier: listed`, `category` |
| `OBSERVE.md` | `tier: observe` (新插件观察区) |
| `.github/scripts/freshness_cache.json` | `updated`, `archived`, `stale` |
| `.github/scripts/zh_cache.json` | `zh`, `zh_evidence` |
| `obsidianmd/obsidian-releases` | `in_registry`, `plugin_id` |

## Add a plugin to the main table

1. Find the right category table in `README.md` (see `references/categories.md`).
2. Append one row, same shape as neighbours:

   ```markdown
   | [插件名](https://github.com/owner/repo) | `author` | 一句话核心功能，中文。 |
   ```

   Column order is 插件 / 作者 / 核心功能 (CI appends `· 最后更新 YYYY-MM` inside column 3 on a schedule; the exporter strips it cleanly).
3. Keep the description to one clause: what it does, not how. No trailing
   punctuation soup, no stray `<br>`.

## New or unproven plugins

Plugins younger than 30 days or under 5 stars go to `OBSERVE.md`, not the main
tables. Move them up once they prove staying power; the two files share the same
table format, so promotion is a copy-paste.

## Fixing Chinese support evidence

- A wrong `ui`/`docs` tier usually means the repo moved its locale files. Run:

  ```bash
  GITHUB_TOKEN=$(gh auth token) python .github/scripts/check_plugins.py --export --refresh-zh
  ```

- If the plugin actually has a Chinese UI but the exporter misses it, the fix is
  in `find_zh_locale` / `detect_zh_support` (path exclusions), not in the JSON.
- `listed` is the safe default; do not hand-edit a tier upward without evidence.

## Adding Chinese to a plugin

This index is not a translation host. Point users at
[I18N_GUIDE.md](https://github.com/PKM-er/awesome-obsidian-zh/blob/main/I18N_GUIDE.md):
it ships an AI-agent prompt and a 4-step procedure (pre-check repo status,
follow Obsidian's official glossary, translate values only, verify locally).
Translation PRs go to the plugin repo, not here.

## Validate before PR

```bash
GITHUB_TOKEN=$(gh auth token) python .github/scripts/check_plugins.py --export
python .github/scripts/check_plugins.py --validate
```

`--validate` checks table shape and freshness decoration; the export must be
idempotent (second run produces no diff). CI runs the same commands on
`check-plugins.yml`, so a local pass means the bot will not comment.
