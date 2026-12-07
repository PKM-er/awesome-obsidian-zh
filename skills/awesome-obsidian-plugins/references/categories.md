# Categories

The index mirrors the 12 README categories. Use the Chinese name verbatim for
`--category`; the keywords column is for mapping vague requests.

| 分类 | What belongs here | Typical keywords |
| --- | --- | --- |
| 界面与视图增强 | Themes-adjacent layout, panes, tabs, status bar, command palette | 界面 / 标签页 / 状态栏 / 命令面板 / 外观 / UI |
| 编辑与格式化 | Editing experience, formatting, tables, lists, typing aids | 编辑 / 格式化 / 表格 / 列表 / 自动补全 / typing |
| 链接与知识管理 | Backlinks, graph, tags, metadata, note organization | 双链 / 图谱 / 标签 / 属性 / MOC / 知识管理 |
| 任务与日程管理 | Tasks, todos, kanban, projects, calendars, daily notes | 任务 / 待办 / 看板 / 日程 / 日历 / GTD |
| 多媒体与附件 | Images, audio, video, PDFs, attachments | 图片 / 音频 / 视频 / PDF / 附件 / 图床 |
| AI 辅助 | LLM chat, copilots, summarization, translation, embeddings | AI / LLM / GPT / 对话 / 摘要 / 翻译 |
| 数据同步与集成 | Sync, backup, encryption, import/export, third-party services | 同步 / 备份 / 加密 / 导入 / 导出 / 网盘 |
| 效率与系统 | Launchers, macros, automation, system integration | 快捷 / 启动器 / 自动化 / 宏 / 系统 |
| 学术与写作 | Citations, BibTeX, Zotero, long-form writing, word counts | 论文 / 引用 / Zotero / 写作 / 字数 |
| 思维导图与阅读 | Mindmaps, outlines, reading mode, e-book readers | 思维导图 / 大纲 / 阅读 / 电子书 / EPUB |
| 娱乐与多媒体 | Games, media playback, ambient, fun tools | 游戏 / 音乐 / 播放 / 娱乐 |
| 其他工具 | Anything that does not fit above | 工具 / 杂项 |

Notes:

- `--category` does substring matching, so `任务` also matches
  `任务与日程管理`; prefer the full name when scripting.
- New plugins that are not yet in the main table live under
  `新插件观察区` (`tier=observe`): younger than 30 days or under 5 stars.
  They are intentionally not force-fitted into a category until promotion.
- A plugin's category is an editorial choice, not an upstream fact. If a match
  looks miscategorized, say so and search keywords too.

## Keyword mapping cheatsheet

When the user's words do not match a category, translate intent:

| Request | Start with |
| --- | --- |
| "我笔记太多找不到" | 搜索 / 链接与知识管理 |
| "想按项目管任务" | 任务与日程管理 + 看板 / 项目管理 |
| "手机和电脑同步" | 数据同步与集成 + 同步 / 网盘 / WebDAV |
| "让 AI 帮我总结笔记" | AI 辅助 |
| "画关系图 / 白板" | 思维导图与阅读（canvas）/ 链接与知识管理（graph） |
| "写论文要引用" | 学术与写作 + Zotero / BibTeX |
| "美化界面" | 界面与视图增强（插件）/ 精选中文主题（主题） |
