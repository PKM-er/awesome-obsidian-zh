# Obsidian 插件社区汉化指引

无需代码背景，你也可以为社区做贡献。现在最省力的方式是借助 AI Agent（如 Claude Code、Codex、Cursor 等）按本页规程完成翻译与校验，由你把关译文并在确认 diff 后提交 PR。

## 一键交给 AI Agent

直接复制下面这句提示词发给你的 AI Agent（将 `<owner/repo>` 替换为目标插件的 GitHub 仓库）：

```text
请先阅读 https://raw.githubusercontent.com/PKM-er/awesome-obsidian-zh/main/I18N_GUIDE.md 并按其中的「给 AI Agent 的执行规程」，帮我为 GitHub 仓库 <owner/repo> 补全或润色简体中文翻译，先展示改动摘要和 diff，等我确认后再 fork 并提交 PR。
```

## 给 AI Agent 的执行规程

执行插件汉化或译文润色任务时，按以下 4 个步骤依次完成：

### 1. 预检仓库状态（防撞车）

- **检查仓库是否已归档或停更**：若目标仓库已标为 `archived` 或明确停止维护，立即停止并告知用户。
- **检查是否已有待合并的中文 PR**：检索目标仓库的 open PR（如 `zh`、`zh-cn`、`Chinese`、`中文`、`i18n`、`l10n`、`translation`）。若已存在同类 PR，列出链接与当前状态并询问用户是否继续，避免重复贡献。
- **定位语言文件**：查找语言目录（常见为 `lang`、`locale`、`locales`、`i18n`[^1]、`l10n`[^2]），确认英文基准文件（如 `en.json`、`en.ts`）与简体中文文件（如 `zh.json`、`zh-cn.json`、`zh-cn.ts`、`zh.ts`），以及是否需要在语言索引文件中注册。

### 2. 对照 Obsidian 官方中文译名表

翻译或润色前，对照 Obsidian 官方简体中文译名表以保持术语统一：

- [Obsidian 官方翻译库 translations/zh.txt](https://github.com/obsidianmd/obsidian-translations/blob/master/translations/zh.txt)

常见界面术语应与官方保持一致（例如 Vault → 仓库、Graph view → 关系图谱、Callout → 标注、Frontmatter / Properties → 属性、Command palette → 命令面板、Daily notes → 日记等），行文简洁自然。

### 3. 严守编辑边界（只改译文 value）

- **只修改或补全中文译文的 value**：不要改动、重命名或删除任何 key，不要修改英文原文件或其他无关代码。
- **保持占位符与格式语法完整**：保留所有变量占位符（如 `{{name}}`、`{0}`、`%s`、`${value}`、`$1`）、转义字符（`\n`、`\"`）、引号闭合、逗号以及内嵌的 HTML/Markdown 标记。
- 按英文基准文件的 key 顺序补全缺失条目；润色现有译文时，聚焦修正机翻、错译和术语不统一之处。

### 4. 本地校验与人工确认（确认后再提 PR）

- **本地语法校验**：
  - JSON 文件：校验 JSON 语法解析无误。
  - TS/JS 文件：运行仓库的 `tsc --noEmit`、lint 或类型检查；若环境未安装依赖，至少完成语法检查确保无语法错误。
- **展示改动摘要与 diff**：向用户汇报修改的文件路径、新增/润色条目数、关键术语说明以及完整 `git diff`。
- **等待用户确认后再提交 PR**：务必在用户明确确认 diff 无误后，再执行 fork、新建分支（如 `i18n/zh-cn`）、推送并提交 Pull Request；PR 标题与描述使用清晰简洁的英文，方便原作者审阅。

## 手动参与步骤

如果你想直接手动翻译，按下面几步即可：

1. 在目标插件仓库中找到语言目录（通常名为 `lang`、`locale`、`i18n`[^1] 或 `l10n`[^2]）及中文文件（如 `zh.json`、`zh-cn.ts`）。
2. 对照同目录下的英文基准文件（如 `en.json`、`en.ts`）和 [Obsidian 官方中文译名表](https://github.com/obsidianmd/obsidian-translations/blob/master/translations/zh.txt)，补全未翻译或优化翻译不佳的文本，注意不要修改 key 和占位符。
3. Fork 仓库、提交修改，并通过 Pull Request (PR) 提交给原作者等待合并。

## 欢迎参与汉化的热门插件

| 插件 | 汉化文件路径 |
| --- | --- |
| [Admonition](https://github.com/ebullient/obsidian-admonition) | `src/lang/locale/zh-cn.ts` |
| [Commander](https://github.com/jsmorabito/obsidian-commander) | `locale/zh-cn.json` |
| [DB Folder](https://github.com/RafaelGB/obsidian-db-folder) | `src/lang/locale/zh-cn.ts` |
| [Excalidraw](https://github.com/zsviczian/obsidian-excalidraw-plugin) | `src/lang/locale/zh-cn.ts` |
| [RSS Reader](https://github.com/joethei/obsidian-rss) | `src/l10n/locales/zh.ts` |
| [Spaced Repetition](https://github.com/st3v3nmw/obsidian-spaced-repetition) | `src/lang/locale/zh-cn.ts` |

[^1]: i18n 意为 internationalization，国际化，i 和 n 之间有 18 个字母。
[^2]: l10n 意为 localization，本地化，l 和 n 之间有 10 个字母。
