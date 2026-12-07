---
name: awesome-obsidian-plugins
description: Find and recommend Obsidian community plugins for a user need, preferring ones with Chinese support, and check whether a plugin has a Chinese UI or Chinese docs. Use when the user asks which Obsidian plugin does something, wants Chinese plugin recommendations (中文插件、汉化、插件推荐), or asks how to install an Obsidian plugin. Companion to the official obsidianmd/obsidian-skills: this skill covers plugins only; notes, vault CLI, Bases, Canvas and sync belong to those skills.
license: MIT
---

# Awesome Obsidian Plugins

Answer "which Obsidian plugin should I use?" with a curated, Chinese-first
index. The index is [awesome-obsidian-zh](https://github.com/PKM-er/awesome-obsidian-zh)
(`plugins.json`): ~400 plugins picked by a human editor, each carrying a
Chinese-support tier and evidence. The official marketplace (11k+ plugins) is a
fallback, not the default.

## Quick start

```bash
# inside this skill directory
python scripts/recommend.py --ask                     # the two questions to ask on cold start
python scripts/recommend.py --need "手机上同步笔记" --prefer zh
python scripts/recommend.py --need "手机上同步笔记" --installed-file /path/to/vault/.obsidian/community-plugins.json
python scripts/recommend.py --need "看板" --mobile --exclude "obsidian-kanban,Thino"
python scripts/audit.py --installed-file /path/to/vault/.obsidian/community-plugins.json
python scripts/find.py 看板 --mobile                   # keyword/category browsing (exclude desktop-only)
python scripts/find.py 同步 --zh ui,docs --limit 3
python scripts/find.py --category 任务与日程管理
python scripts/find.py 搜索 --json
python scripts/find.py 本地搜索 --registry             # curated miss -> full marketplace, unvetted
```

If Python is unavailable, query `plugins.json` directly: it is a flat JSON list
with the fields described under [Data](#data).

## Workflow

0. **Use memory first; ask only on cold start.** If conversation context,
   long-term memory, or vault context already shows the user's workflow,
   preferences, or installed plugins, state your inference in one sentence and
   jump straight to recommending (avoid suggesting plugins they already have).
   Only when key context is missing, ask 1–2 short questions and stop:

   1. 你要解决的具体场景是什么？（例如「手机上也想看笔记」「把公众号文章存进来」）
   2. 你更看重哪一点？中文界面 / 上手快 / 稳定省心 / 功能最全

   Then run `python scripts/recommend.py --need "<their answer>" --prefer zh|easy|stable|rich`.
   Give exactly 3 candidates: one main pick plus two alternatives, each with a
   one-line reason. Do not dump the table.
1. **Map the need.** Turn the request into one category (see
   [references/categories.md](references/categories.md)) plus 1–3 keywords.
   Use the user's own words; the synonym table in `find.py` already covers
   common CN/EN pairs (看板/kanban, 白板/canvas, 图谱/graph …).
2. **Query the curated index first.** `find.py` ranks main-table entries ahead of
   `observe`, and within each tier weights query relevance, Chinese support,
   maintenance and popularity.
3. **Rank.** Prefer `zh=ui`, then `docs`, then `listed`. Never rank an
   `observe`-tier entry above a main-table entry; mark it as 观察区.
4. **Answer with the contract below.** One or two concrete candidates beat a
   list of ten. Explain the trade-off in one line each.
5. **If nothing fits**, say so plainly, then optionally rerun with
   `--registry` and label those results **未收录、未核验**. Point to
   [I18N_GUIDE.md](https://github.com/PKM-er/awesome-obsidian-zh/blob/main/I18N_GUIDE.md)
   if the user wants to add Chinese themselves.

## Answer contract

For each recommended plugin, give: **name** (linked), **repo/author**, **plugin
id** (installable via community store search or BRAT), **Chinese-support tier +
evidence**, **last update**, and **why it fits**. If the user's language needs
Chinese UI, state the tier explicitly:

| tier | Meaning | Say it as |
| --- | --- | --- |
| `ui` | Source has a `zh`/`zh-CN`/`zh-TW` locale file | 自带中文界面 |
| `docs` | Chinese README or `README.zh-CN.md` (≥200 CJK chars), UI not verified | 有中文文档，界面未核验 |
| `listed` | Only listed by the editor, nothing verified | 仅收录，中文未核验 |
| `unknown` | Could not be checked | 未核验 |

Do not upgrade a claim: `docs` never means "UI is Chinese". When you have not
checked a plugin yourself, say the tier comes from the index and give its
evidence path (`zh_evidence`).

## Rules

- **Never install or modify the user's vault** without explicit consent. This
  skill recommends; installation is the user's action.
- **Prefer `zh=ui`/`docs` when the user asks in Chinese**, but do not hide
  better non-Chinese options — mention them with a one-line trade-off.
- **Check liveness**: `archived` or a stale `updated` (> 6 months) is a warning
  worth surfacing, especially for plugins doing sync or encryption.
- **Do not invent plugin ids.** Only use `plugin_id` from the index; if it is
  empty, tell the user to install via BRAT or a URL and give the repo.
- This is a curated list of ~400 plugins, not a mirror of the marketplace.
  Absence from the index is not evidence a plugin does not exist.

## Hand-offs

Obsidian has an official agent skill set; route non-plugin work there instead
of stretching this skill:

| Need | Skill |
| --- | --- |
| Read/write notes, wikilinks, callouts, properties | `obsidian-markdown` |
| Drive a vault from the command line (search, tasks, plugins, themes) | `obsidian-cli` |
| `.base` database views, filters, formulas | `obsidian-bases` |
| `.canvas` whiteboards | `json-canvas` |
| Template → Markdown rendering | `knap` |
| Clean Markdown from a web page | `defuddle` |
| Sync/publish from a server or CI | `obsidian-headless` |

## Data

`plugins.json` (raw: `https://raw.githubusercontent.com/PKM-er/awesome-obsidian-zh/main/plugins.json`)
is regenerated from README.md + OBSERVE.md by `.github/scripts/check_plugins.py --export`.

| field | meaning |
| --- | --- |
| `name`, `repo`, `author` | identity; `repo` is `owner/name` |
| `category` | one of the 12 README categories (`observe` entries use their own) |
| `tier` | `listed` (main table) or `observe` (新插件观察区, <30 days or <5 stars) |
| `description` | original one-line description, may contain `[已归档]`/`[长期未更新]` markers |
| `capabilities` | ability tags (`sync`, `writing`, `ui`, …) derived from the name + description; Chinese labels live in the top-level `capability_labels` |
| `updated`, `archived`, `stale` | freshness evidence from GitHub |
| `stars` | GitHub stars at export time |
| `zh`, `zh_evidence` | Chinese-support tier and the file/path that proved it |
| `in_registry`, `plugin_id` | membership in the official marketplace + install id |
