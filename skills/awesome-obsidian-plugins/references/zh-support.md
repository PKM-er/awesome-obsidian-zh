# Chinese-support tiers

`zh` is a claim about **evidence**, not about the author's intent. The exporter
(`check_plugins.py --export`) assigns it with this precedence:

| tier | Rule | Evidence field |
| --- | --- | --- |
| `ui` | The repo tree contains an i18n locale file under a real UI locale path, e.g. `src/locale/zh-CN.ts`, `src/langs/zh.ts`, `locales/zh-TW.json` | that path |
| `docs` | No locale file found, but the default README or a standalone Chinese README (`README.zh-CN.md`, `README_zh.md`, etc.) contains at least 200 CJK characters | `README 中文` or that file path |
| `listed` | Repo reachable and README fetched with no meaningful Chinese (or repo has no standard README) | empty |
| `unknown` | Repo unreachable or rate-limited | empty |

`docs` therefore means "the documentation explains itself in Chinese", **not**
"the plugin menu is Chinese". Most Obsidian plugins read settings from
`obsidian.i18n` or ship a `lang` folder; a missing locale file usually means the
UI stays English even with a Chinese README.

## How to verify beyond the index

When it matters (user explicitly needs a Chinese UI), check the repo directly:

1. Look for locale files:
   `https://github.com/<repo>/tree/HEAD/src` → search `locale`, `i18n`,
   `lang`, `langs`, `translations`.
   Accept only `zh`, `zh-CN`, `zh-TW`, `zh-Hans` (and `zh_Hans`).
2. If a locale file exists, confirm it is wired into the UI: the file name or a
   nearby `i18n.ts` should be imported by settings/components, not only by the
   CLI or docs site. The exporter already excludes `cli/`, `docs/`, `scripts/`,
   `test/`, `node_modules/`, `dist/`, `build/`, and `vendor/` paths for this reason.
3. Locale file present but the settings tab has a language dropdown defaulting
   to English: report `ui (需手动切换为中文）` — the tier is still honest, the
   experience is not automatic.
4. README Chinese but no locale file: say `有中文文档，界面英文`. Do not
   promise translated UI.

## Honest phrasing

- `ui` → "自带中文界面（证据：src/locale/zh-CN.ts）"
- `ui` with manual switch → "有中文界面，需要在设置里切换语言"
- `docs` → "有中文文档，界面未核验"
- `listed` → "列表收录，中文支持未核验"
- `unknown` → "没能自动核验"

Never turn `docs` into "支持中文界面". If the user's hard requirement is a
Chinese UI and no `ui` candidate fits, say the constraint cannot be met by this
list today and point at
[I18N_GUIDE.md](https://github.com/PKM-er/awesome-obsidian-zh/blob/main/I18N_GUIDE.md)
or at the few `ui` plugins that are close.

## Refresh cadence

- `zh_cache.json` entries are reused for 30 days; `--refresh-zh` forces a full
  re-check (about 8 threads, ~3–5 minutes for 400 repos).
- A plugin that adds a locale file will climb from `docs` to `ui` only after a
  refresh, so stale tiers are possible within a month. When precision matters,
  open the repo; the tier is a pointer, not a verdict.
