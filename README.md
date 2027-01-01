# Awesome-Obsidian-zh

<p>
  <img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FPKM-er%2Fawesome-obsidian-zh%2Fmain%2Fplugins.json&query=$.counts.plugins&style=flat-square&label=plugins&color=2f6754&cacheSeconds=3600" alt="Curated plugins">
  <img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FPKM-er%2Fawesome-obsidian-zh%2Fmain%2Fplugins.json&query=$.counts.zh_ui&style=flat-square&label=zh%20UI&color=ad3e32&cacheSeconds=3600" alt="Chinese UI verified">
  <img src="https://img.shields.io/github/last-commit/PKM-er/awesome-obsidian-zh?style=flat-square&label=updated&color=6d665d" alt="Last commit">
  <img src="https://img.shields.io/github/stars/PKM-er/awesome-obsidian-zh?style=flat-square&color=d0a85c" alt="GitHub stars">
</p>

快速跳转：[中文插件列表](#原生中文插件欢迎支持) · [精选主题](#精选中文主题) · [AI Agent 索引](#给-ai-agent-的插件索引) · [新手与社区](GUIDE.md) · [社区汉化](I18N_GUIDE.md) · [贡献指南](CONTRIBUTING.md)

<details>
<summary>展开完整目录</summary>

<!-- TOC:START -->
## 目录

- [简介](#简介)
- [原生中文插件，欢迎支持](#原生中文插件欢迎支持)
  - [界面与视图增强](#界面与视图增强)
  - [编辑与格式化](#编辑与格式化)
  - [链接与知识管理](#链接与知识管理)
  - [任务与日程管理](#任务与日程管理)
  - [多媒体与附件](#多媒体与附件)
  - [AI 辅助](#ai-辅助)
  - [数据同步与集成](#数据同步与集成)
  - [效率与系统](#效率与系统)
  - [学术与写作](#学术与写作)
  - [思维导图与阅读](#思维导图与阅读)
  - [娱乐与多媒体](#娱乐与多媒体)
  - [其他工具](#其他工具)
- [精选中文主题](#精选中文主题)
- [给 AI Agent 的插件索引](#给-ai-agent-的插件索引)
- [参与共建](#参与共建)
- [Star History](#star-history)
<!-- TOC:END -->

</details>

## 简介

🀄 持续汇集 GitHub 上的 [Obsidian](https://obsidian.md/) **原生中文插件**、**自带中文翻译的活跃插件**与中文主题（主表 + [观察区](OBSERVE.md) 合计约 400 条精选）。首次安装插件或寻找官方中文社区，见 **[新手入门与中文社区资源](GUIDE.md)**。

> **只想让 Agent 帮你挑插件？** 把下面这段复制给它：
>
> 「结合你对我的长期记忆和日常使用习惯，用 awesome-obsidian-zh 的插件索引（`plugins.json`，约 400 条中文精选）帮我挑 Obsidian 插件。先用一句话说明你推断出我当下最需要的场景和偏好，再直接给 3 个候选（1 主推 + 2 替代），每条写明中文支持情况、安装方式和一句为什么适合我；如果你对我不够了解，先问 1～2 个简短问题再推荐；没有合适的就直说，不要硬凑。」

## 原生中文插件，欢迎支持

以下插件大部分由中文开发者创作或深度优化，对中文环境非常友好。

> **安装提示**：标有 `[BRAT]` 的插件尚未上架社区插件市场，需要在 [BRAT](https://github.com/TfTHacker/obsidian42-brat) 中填入仓库地址安装；未标记者可直接在「设置 → 第三方插件 → 浏览」中搜索安装。
### 界面与视图增强

| 插件 | 作者 | 核心功能 |
| --- | --- | --- |
| [Bucket Sidebar](https://github.com/BADtoBad/obsidian-bucket-sidebar) | `BADtoBad` | 按项目把笔记、PDF 和文件夹分组，不移动也不复制原文件 · 最后更新 2026-10 |
| [Vault Workbench](https://github.com/Bevis23/vault-hub) | `Bevis23` | 在一个界面里浏览、预览、编辑多个本地库，不用切换窗口 · 最后更新 2026-10 |
| [SmoothCursor](https://github.com/busyoGG/SmoothCursor) | `busyoGG` | 美化光标，使其移动和键入时如丝般顺滑。 · 最后更新 2026-06 |
| [Note Toolbar](https://github.com/chrisgurney/obsidian-note-toolbar) | `chrisgurney` | 在笔记顶部添加可自定义的命令工具栏。 · 最后更新 2026-12 |
| [Grid Explorer](https://github.com/Devon22/obsidian-gridexplorer) | `Devon22` | 以网格视图浏览笔记文件。 · 最后更新 2026-12 |
| [ParaFlow](https://github.com/flovst/obsidian-paraflow) | `flovst` | 实时预览下的结构化列表编辑，附 Typora 风格的阅读与编辑样式 · 最后更新 2026-12 |
| [Quiet Outline](https://github.com/guopenghui/obsidian-quiet-outline) | `guopenghui` | 提供一个功能更强大、更美观的大纲视图。 · 最后更新 2026-11 |
| [PDF Preview Print](https://github.com/H9-G/pdf-preview-print) | `H9-G` | 把笔记按 PDF 页面预览后保存或打印，可选纸张、行号与黑白，保留原有空行 · 最后更新 2026-11 |
| [Ask Your Notes](https://github.com/haochen12/obsidian-ask-your-notes) | `haochen12` | 把笔记或选中段落带进侧边栏问答，可接 OpenAI 兼容接口，不自动索引整个库 · 最后更新 2026-12 |
| [Nav Dock](https://github.com/ichris007/nav-dock) | `ichris007` | 把导航笔记和速查页放在侧栏图标旁的浮窗里，不占标签页 · 最后更新 2026-12 |
| [Vault Dock](https://github.com/Ivansushkin/obsidian-vault-dock) | `Ivansushkin` | 在侧边栏为每个已登记仓库生成磁贴，点击即可一键切换仓库并把对应窗口调到前台。 · 最后更新 2026-11 |
| [gogoga icons](https://github.com/JackWeiGogoga/gogoga-icons) | `JackWeiGogoga` | gogoga 主题的配套插件：用 addIcon() 把约 110 个内置 Lucide 图标换成 Phosphor 图标。 · 最后更新 2026-11 |
| [Beautify](https://github.com/jiangyugang/obsidian-beautify) | `jiangyugang` | 让文件列表像 Notion：目录即页面、拖拽排序、彩色图标、按属性切换视图 · 最后更新 2026-12 |
| [EzIndex](https://github.com/jmedzen/ezindex) | `jmedzen` | 为笔记和文件夹快速生成索引与目录 · 最后更新 2026-10 |
| [Aio Explorer](https://github.com/Juhao147/aio-explorer) | `Juhao147` | 文件浏览器的一站式增强：排序、拖拽、专注模式、文件计数与清理 · 最后更新 2026-11 |
| [Super Table](https://github.com/kingbeyond/obsidian-super-table) | `kingbeyond` | 在笔记里做类数据库表格：类型化字段、筛选、排序、分组与多视图 · 最后更新 2026-12 |
| [Virtual Mount](https://github.com/ko-Ani/obsidian-virtual-mount) | `ko-Ani` | 在文件列表中把真实文件夹或单篇笔记挂载成虚拟子目录，文件不复制不移动，同一文件可出现在多处 · 最后更新 2026-11 |
| [OneNote Like Navigator](https://github.com/KOFKINO/onenote-like-navigator) | `KOFKINO` | 以 OneNote 风格浏览文件夹，左栏显示子目录右栏显示直属笔记，可直接管理真实文件。 · 最后更新 2026-11 |
| [ReadEase](https://github.com/LCPYM/readease-obsidian) | `LCPYM` | 在阅读视图用浮动面板调节主题、字体、行距与页宽，并开启护眼滤色和阅读辅助。 · 最后更新 2026-12 |
| [Notebook Navigator Folder Tools](https://github.com/letheli710/obsidian-notebook-navigator-folder-tools) | `letheli710` | 给 Notebook Navigator 列表加子文件夹下钻、目录缩进线与子文件夹分组 · 最后更新 2026-11 |
| [Drawio Preview](https://github.com/nnq7/obsidian-drawio-preview) | `nnq7` | 在 Obsidian 里直接预览 .drawio 图表，支持缩放、平移与多页 · 最后更新 2026-11 |
| [Floating TOC](https://github.com/PKM-er/obsidian-floating-toc-plugin) | `PKM-er` | 在笔记侧边生成一个浮动的目录大纲。 · 最后更新 2026-01 |
| [Desktop Stickies](https://github.com/springrain1/obsidian-desktop-sticky-notes) | `springrain1` | 拟物风格的桌面便笺与小组件，实时预览，贴壁纸，与库同步 · 最后更新 2026-10 |
| [Any Viewer](https://github.com/tingke/obsidian-any-viewer) | `tingke` | 在笔记中插入并预览任意文件，Word、Excel、PPT 可内嵌渲染，其他格式显示文件卡片并用系统应用打开 · 最后更新 2026-12 |
| [VitePress Theme](https://github.com/weizwz/obsidian-vitepress) | `weizwz` | 把笔记排成 VitePress 文档风格：标题行高与正文对齐，渲染属性容器与代码组 · 最后更新 2026-12 |
| [Mobile Home](https://github.com/ZhaoFeng521/mobile-navigator) | `ZhaoFeng521` | Mobile Home 为 Obsidian 提供专为手机设计的首页和文件浏览界面，也适配平板和电脑。 · 最后更新 2026-12 |

### 编辑与格式化

| 插件 | 作者 | 核心功能 |
| --- | --- | --- |
| [cm-chs-patch](https://github.com/aidenlx/cm-chs-patch) | `aidenlx` | 优化中文分词，使得双击可以精确选中中文词语。 · 最后更新 2026-12 |
| [Transfer LaTeX from AI](https://github.com/crazy5/obsidian-transfer-latex-from-AI) | `crazy5` | 一键把 AI 回复里的 LaTeX 公式转成 Obsidian 能渲染的 MathJax 语法。 · 最后更新 2026-11 |
| [LaTeX Super Converter](https://github.com/fqm1149/latex-super-converter) | `fqm1149` | 一键把 AI 输出的不规范 LaTeX 改成可渲染写法，转换定界符并识别无定界符的裸公式，不动表格与代码块。 · 最后更新 2026-11 |
| [Merged Table](https://github.com/Frecely/obsidian-merged-table) | `Frecely` | 创建并编辑带合并单元格的表格，也能把已有普通 Markdown 表格转换成可合并表格。 · 最后更新 2026-11 |
| [Editor-like Reading View](https://github.com/H9-G/editor-like-reading-view) | `H9-G` | 阅读视图按编辑器的样子渲染，保留空行、缩进、行内空格以及引用与标注块内的空行缩进，不改动原笔记 · 最后更新 2026-12 |
| [gogoga Table](https://github.com/JackWeiGogoga/gogoga-table) | `JackWeiGogoga` | 把笔记里的表格变成可点击编辑的表格视图，支持单元格配色、合并与公式列，文件内容仍是纯文本表格 · 最后更新 2026-12 |
| [CJK Emphasis Fix](https://github.com/JiayuREN1127/cjk-emphasis-fix) | `JiayuREN1127` | 修复实时预览中加粗、斜体紧邻中日韩标点时被显示成星号的问题 · 最后更新 2026-10 |
| [HomePulse](https://github.com/jukkau/HomePulse) | `jukkau` | 组件化的个人主页仪表盘：网格布局、拖拽编辑与工作流小组件 · 最后更新 2026-12 |
| [Zone Scroll Zoom](https://github.com/kqint/obsidian-zone-scroll-zoom) | `kqint` | 用快捷键缩放界面或字号，缩放位置跟随鼠标 · 最后更新 2026-10 |
| [Fuzzy Chinese Pinyin](https://github.com/lazyloong/obsidian-fuzzy-chinese) | `lazyloong` | 提供中文拼音模糊搜索功能，支持拼音、首字母搜索。 [BRAT] · 最后更新 2026-10 |
| [Mapdown](https://github.com/leftlive/mapdown) | `leftlive` | 把 Markdown 笔记当思维导图编辑，图与正文共用同一文件、双向同步，可嵌入笔记 · 最后更新 2026-12 |
| [Zh Search](https://github.com/louis-1448-2/obsidian-zh-search) | `louis-1448-2` | 面向中文的全文搜索：分词、BM25 相关度排序与摘要预览 · 最后更新 2026-12 |
| [Keyword Decorator](https://github.com/Moyf/keyword-decorator) | `Moyf` | 给关键词加可视标记：文字样式、emoji、图标或图片，不改原文 · 最后更新 2026-10 |
| [Word Mode](https://github.com/NatLee/obsidian-word-mode) | `NatLee` | 像用 Word 一样编辑笔记，提供功能区工具栏和表格、公式、图表编辑器，文件仍保存为纯 Markdown。 · 最后更新 2026-11 |
| [Text Finder](https://github.com/nyable/obsidian-text-finder) | `nyable` | 在编辑模式下提供一个类似 VSCode 的查找/替换窗口。 · 最后更新 2026-11 |
| [Visual Math](https://github.com/oranipost/visual-math-editor) | `oranipost` | 不写 LaTeX 也能记数学、化学、物理笔记，可画函数图与三维曲面 · 最后更新 2026-12 |
| [Collate](https://github.com/ouatis/obsidian-bigao) | `ouatis` | 并排对照两篇笔记，按词高亮差异 · 最后更新 2026-12 |
| [Desk Lamp](https://github.com/ouatis/obsidian-desklamp) | `ouatis` | 房间大灯关掉，只留一盏——高亮当前行、句、段落或小节，其余内容柔和变暗的写作聚焦插件。 · 最后更新 2026-12 |
| [Faircopy](https://github.com/ouatis/obsidian-qinggao) | `ouatis` | 面向中英文混排的克制型 Markdown 排版与写作输入 · 最后更新 2026-12 |
| [HandNote](https://github.com/Pilgrimagecoding/obsidian-handnote-public) | `Pilgrimagecoding` | 在笔记页上手写绘图，可转文字与公式，也能批注 PDF 与 Office 文档 · 最后更新 2026-12 |
| [Editing Toolbar](https://github.com/PKM-er/obsidian-editing-toolbar) | `PKM-er` | 添加一个类似 Word 的浮动编辑工具栏，提供可视化操作。 · 最后更新 2026-12 |
| [Best Mermaid](https://github.com/play2003/best-mermaid) | `play2003` | 接管阅读视图的 Mermaid 渲染：跟随主题、风格包、缩放平移与导出 PNG · 最后更新 2026-12 |
| [Rich Property](https://github.com/SdKay/obsidian-rich-property) | `SdKay` | 用下拉选择代替手动输入来编辑笔记属性，字段随笔记类型变化并标出违规值 · 最后更新 2026-11 |
| [Natural Language Dates - Chinese](https://github.com/skyue/obsidian-nldates-chinese) | `skyue` | 支持中文自然语言输入日期，如 @今天、@下周三、@3天后 · 最后更新 2026-11 |
| [Formula Library](https://github.com/strangelion/obsidian-formula-library) | `strangelion` | 可视化 LaTeX 编辑、公式库检索、模板、Mermaid 与函数绘图 · 最后更新 2026-10 |
| [Easy Typing](https://github.com/Yaozhuwa/easy-typing-obsidian) | `Yaozhuwa` | 增强中文输入体验，如智能标点转换、格式清理等。 [BRAT] · 最后更新 2026-11 |
| [Org Live](https://github.com/zzeitt/obsidian-org-live) | `zzeitt` | 在 Obsidian 里编辑与阅读 Org-mode 文件，带实时预览与阅读视图 · 最后更新 2026-10 |

### 链接与知识管理

| 插件 | 作者 | 核心功能 |
| --- | --- | --- |
| [Better Search Result Views](https://github.com/1012-web/better-search-result-views) | `1012-web` | 搜索结果按标题分组，文内查找统一在浮窗，跨换行、标签或页码也能搜到 · 最后更新 2026-10 |
| [Any Block](https://github.com/any-block/any-block) | `any-block` | 灵活创建内容块，支持列表转表格、引用转换等。 [BRAT] · 最后更新 2026-12 |
| [With Keyline](https://github.com/BADtoBad/with-keyline) | `BADtoBad` | 选区工具、块手柄、页面提及与文件图标等写作导航增强，配 Keyline 主题 · 最后更新 2026-11 |
| [Syntax Palette](https://github.com/bilibilijojo/obsidian-syntax-palette) | `bilibilijojo` | 给 Markdown 代码块上色，15 套主题，可选行号与自动换行 · 最后更新 2026-12 |
| [Linker](https://github.com/bratietokone/Linker4Obsidian) | `bratietokone` | 自动嵌入附件和 YouTube 视频，同时让笔记保持普通 Wiki 链接 · 最后更新 2026-12 |
| [Hierarchy Navigator](https://github.com/butfool/obsidian-hierarchy-navigator) | `butfool` | 在每篇笔记顶部渲染父级、同级、子级导航块，不改源文件 · 最后更新 2026-12 |
| [Text Reference](https://github.com/cimuyang/text-reference) | `cimuyang` | 选中任意文字即可复制引用并粘贴进别的笔记，引文与出处合成行内链接，接入原生反向链接，原文改动时提示核对。 · 最后更新 2026-11 |
| [Tag Graph](https://github.com/elliott-json-park/obsidian-tag-graph) | `elliott-json-park` | Bases 关系图谱：标签、文件夹与属性成为枢纽节点，拖动笔记即可打标签，可合并、重命名或隐藏标签 · 最后更新 2026-12 |
| [Vault Orrery](https://github.com/elliott-json-park/obsidian-vault-orrery) | `elliott-json-park` | 把库画成星系：文件夹是恒星、笔记是行星，可倒带重放整个库逐年长成的过程；点行星即读笔记，侧栏常驻迷你星图，界面含中文。 · 最后更新 2026-12 |
| [Close and Switch to Recent Tab](https://github.com/GitHub-Xzhi/obsidian-close-and-switch-to-recent-tab) | `GitHub-Xzhi` | 关闭当前标签页后，自动切换到最近使用的标签页。 · 最后更新 2026-08 |
| [Relation Weaver](https://github.com/guilier/relation-weaver) | `guilier` | 管理人物关系、阵营、时间线，支持热力图、亲密度演化、生命周期可视化、写作仪表盘 · 最后更新 2026-12 |
| [WebNovel Assistant](https://github.com/HatanoChihiro/obsidian-webnovel-assistant) | `HatanoChihiro` | 网文与故事写作一站式套件：字数统计与每日目标、章节快照、时间线与伏笔、设定图谱。 · 最后更新 2026-12 |
| [AntV Infographic](https://github.com/hcg1023/obsidian-infographic-plus) | `hcg1023` | 把 AntV Infographic 语法嵌进笔记渲染信息图，支持缩放平移、全屏查看与 PNG/SVG 导出，拖拽可改尺寸。 · 最后更新 2026-11 |
| [Link Peek](https://github.com/iam1maker/obsidian-link-peek) | `iam1maker` | 悬停外链弹出 OpenGraph 预览卡片，支持实时预览、阅读视图与画布 · 最后更新 2026-12 |
| [Tab Tray](https://github.com/iceblyte/tab-tray) | `iceblyte` | 给原生标签栏加上浏览器式的固定与分组，并持久保存 · 最后更新 2026-11 |
| [Tab Groups](https://github.com/imsang27/obsidian-tab-groups) | `imsang27` | 像 Chrome 一样给标签分组并加彩色标签，可折叠、重排、整组拖动 · 最后更新 2026-12 |
| [Awesome Brain Manager](https://github.com/JuckZ/awesome-brain-manager) | `JuckZ` | 集成多种实用功能，解决日常使用中的琐碎问题。 [BRAT] · 最后更新 2026-02 |
| [Better Quiz Box](https://github.com/Junzi-ana/better-quizbox) | `Junzi-ana` | 专为配合 Spaced Repetition 插件的复习流程而设计：记忆卡翻面重渲染时，选项顺序与已作答的内容都会保留。 · 最后更新 2026-10 |
| [Harbor Tab](https://github.com/Moyf/harbor-tab) | `Moyf` | 浏览器式首页标签页：即时搜索文件、星标与最近文件 · 最后更新 2026-10 |
| [Vault Curate](https://github.com/notoriouslab/vault-curate) | `notoriouslab` | 本地中文语义搜索与 AI 整理插件，三路融合检索（BM25 + 语义 + 模糊），WebGPU 加速，AI 整理默认关闭。 · 最后更新 2026-12 |
| [Thought Navigator](https://github.com/qingxuanlin-s/obsidian-thought-navigator) | `qingxuanlin-s` | 可视化知识工作台：连接笔记、搭 MOC、做思维导图，把卡片盒变成可导航的思考地图 · 最后更新 2026-10 |
| [SixDots](https://github.com/saltcoffee/six-dots) | `saltcoffee` | 给 Markdown 块加拖拽手柄，像 Notion 一样重排段落与列表 · 最后更新 2026-12 |
| [Rich Search](https://github.com/SdKay/obsidian-rich-search) | `SdKay` | 跨文件搜索：全词与正则，可限定目录与文件类型，也能搜 PDF、Excel 等格式 · 最后更新 2026-11 |
| [Code Block Toolkit](https://github.com/silence-lei/code-block-toolkit) | `silence-lei` | 给围栏代码块加上语言自动补全、复制按钮、行号、折叠与智能选区，编辑体验接近 Typora。 · 最后更新 2026-12 |
| [iJipu](https://github.com/snailhome/obsidian-ijipu) | `snailhome` | 在笔记里用 jps 代码块写简谱，渲染为 SVG 并可试听，桌面端内置完整编辑器。 · 最后更新 2026-12 |
| [Update Relative Links](https://github.com/val3344/obsidian-update-relative-links) | `val3344` | 当文件移动时，自动更新指向该文件的相对路径链接。 · 最后更新 2025-10 |
| [Pensea](https://github.com/y15865708228-pixel/yang) | `y15865708228-pixel` | 基于 PARA 的知识管理插件，整合灵感流与间隔重复复习。 · 最后更新 2026-12 |

### 任务与日程管理

| 插件 | 作者 | 核心功能 |
| --- | --- | --- |
| [Easy Bookkeeping](https://github.com/beimohai/Easy-Bookkeeping-Obsidian) | `beimohai` | 本地优先的极简记账：键盘速录、手机表单、图表看板，数据存为 Markdown · 最后更新 2026-10 |
| [Deck homepage](https://github.com/bigmanbaron/qingjian-home) | `bigmanbaron` | 一个简洁的 Obsidian 自用首页：RSS 阅读、待办、每日瞬间、提醒、内容收集和快捷入口。 · 最后更新 2026-12 |
| [Today Sidebar](https://github.com/Chartreuse310/obsidian-today-sidebar) | `Chartreuse310` | 原生侧栏：每日笔记、文件快捷入口与任务进度 · 最后更新 2026-10 |
| [Lunar Calendar](https://github.com/DevilRoshan/obsidian-lunar-calendar) | `DevilRoshan` | 一个支持显示农历和节气的日历插件。 [长期未更新] · 最后更新 2025-12 |
| [Class Timetable](https://github.com/elliott-json-park/obsidian-class-timetable) | `elliott-json-park` | 侧栏周课表：课程时间取自笔记 frontmatter，点课程展开该课的作业与讲义，可一键建当天笔记，界面支持中文。 · 最后更新 2026-12 |
| [Hans Kanban](https://github.com/hansai-art/obsidian-hans-kanban) | `hansai-art` | 为 Bases 提供看板与瀑布流卡片视图：整卡按属性着色、卡片上直接切换状态、可调列宽、泳道与极简模式，界面支持英文与繁体中文。 · 最后更新 2026-08 |
| [Calendar Panel](https://github.com/lizijing98/calendar-panel) | `lizijing98` | 日记与周记的日历面板，用日历视图浏览和跳转每日笔记 · 最后更新 2026-08 |
| [Astra](https://github.com/nightfall-yl/obsidian-astra) | `nightfall-yl` | 把速记、任务、项目看板、日历和写作统计收进一页仪表盘，另带全文搜索与 OneDrive 同步 · 最后更新 2026-12 |
| [better-calender](https://github.com/nkyeah/better-calender) | `nkyeah` | 在右侧栏显示月历，有日记的日期带圆点，点击日期即可打开或按自定义路径格式新建日记。 · 最后更新 2026-11 |
| [Tideline](https://github.com/Qua-Drant/Tideline) | `Qua-Drant` | 手绘航海风日程与任务工作台，用来规划每日安排与待办。 · 最后更新 2026-12 |
| [Thino (Formerly Memos)](https://github.com/Quorafind/Obsidian-Thino) | `Quorafind` | 强大的日记与信息捕捉工具，支持回顾和碎片化记录。 · 最后更新 2026-12 |
| [Planfold](https://github.com/remi-huang/planfold) | `remi-huang` | 在一个首页里规划日、周、月、年，纯 Markdown 计划器 · 最后更新 2026-11 |
| [TaskNotes Countdown](https://github.com/Rexxall/tasknotes-countdown) | `Rexxall` | 为 TaskNotes 任务的截止日期做倒计时，给出剩余步骤数、所需节奏、应开始日期以及正在等待的对象 · 最后更新 2026-12 |
| [Task Genius](https://github.com/taskgenius/taskgenius-plugin) | `taskgenius` | 提供全面的任务管理功能。 · 最后更新 2026-11 |
| [A-Diary-Habits](https://github.com/VinVinVin444/A-Diary-Habits-Releases) | `VinVinVin444` | 把习惯打卡、日记记录、话题标签与每日复盘集中在一个 Obsidian 主页中的个人记录插件。 · 最后更新 2026-12 |
| [A-Home](https://github.com/VinVinVin444/A-Home-Releases) | `VinVinVin444` | All-in-one 个人工作台，在一个主页中集中管理看板、计划、任务、笔记、倒数日、进度与生活记录。 · 最后更新 2026-12 |
| [Trade Journal](https://github.com/wangxiaoqian2042/trade-journal) | `wangxiaoqian2042` | 本地优先的交易日志：CSV 导入、盈亏看板、日历热力图与资金曲线 · 最后更新 2026-10 |
| [Pulsewright](https://github.com/yhjes2019/pulsewright) | `yhjes2019` | 本地知识脉冲：贡献分、年度热力图、知识地层、月相日历、年度画像、知识复盘、笔记地图、笔记洞察、分享卡。全部本地计算，无授权校验. · 最后更新 2026-12 |
| [Diary Cards](https://github.com/YuunJiee/diary-cards) | `YuunJiee` | 把每日笔记呈现成卡片，支持照片月历、心情记录与快速记录。 · 最后更新 2026-12 |
| [Journal Partner](https://github.com/zhaohongxuan/journal-partner) | `zhaohongxuan` | 自动高亮日记区的时间戳，用快速记录面板写入想法、图片、语音与待办 · 最后更新 2026-12 |
| [Progressbar](https://github.com/zwpaper/obsidian-progressbar) | `zwpaper` | 使用代码块在笔记中轻松生成和展示各种样式的进度条。 [长期未更新] · 最后更新 2025-10 |

### 多媒体与附件

| 插件 | 作者 | 核心功能 |
| --- | --- | --- |
| [Media Marker](https://github.com/Blontern/obsidian-media-marker) | `Blontern` | 点转录文档里的时间戳即可跳转播放嵌入的音视频 · 最后更新 2026-10 |
| [Native File Drag](https://github.com/crisxuan/native-file-drag) | `crisxuan` | 把文件面板中的笔记和附件直接拖到系统文件管理器或桌面应用中。 · 最后更新 2026-12 |
| [Video Note Studio](https://github.com/FlowerSea111222/obsidian-video-note-studio) | `FlowerSea111222` | 独立播放器窗口播放链接/本地视频；B站、抖音、公众号、网盘、网页贴链接转笔记；时间戳、AI 摘要、翻译、OCR、Canvas 拆解、拆书、使用习惯记录。 · 最后更新 2026-12 |
| [Video Library](https://github.com/hotdog-box/obsidian-video-library) | `hotdog-box` | 把 B 站、YouTube 与本地视频收进带封面的网格，按分类、标签和收藏整理 · 最后更新 2026-11 |
| [Screenshot Selection](https://github.com/HWY1dot0/obsidian-screenshot-selection) | `HWY1dot0` | 把选中的内容截成 PNG 并复制到剪贴板 · 最后更新 2026-10 |
| [AutoGallery](https://github.com/JH0531/obsidian-autogallery) | `JH0531` | 自动排布笔记中的图片，连续图片合成等高行，单图按比例定宽并可让文字环绕，排版参数写在图片标题里 · 最后更新 2026-11 |
| [Qiaomu Audio](https://github.com/joeseesun/qiaomu-audio) | `joeseesun` | 把笔记导出成音频或带字幕视频，支持朗读与听写，可选系统、本地或云端语音 · 最后更新 2026-10 |
| [Cozy Read Aloud](https://github.com/laginae/note-reader-cosyvoice) | `laginae` | 朗读笔记、文本 PDF、本地 HTML 与网页，支持高亮、大纲导航与音频导出 · 最后更新 2026-12 |
| [PaperMark](https://github.com/laginae/papermark) | `laginae` | 把图片合成 PDF、加可搜索的 OCR 文字并编辑书签，默认本地处理 · 最后更新 2026-11 |
| [Attachmenter](https://github.com/NatLee/obsidian-attachmenter) | `NatLee` | 每篇笔记一个附件夹：粘贴图片归档、远程图片下载到本地、扫描修复旧附件 · 最后更新 2026-11 |
| [Noctilucent](https://github.com/sarahokra/noctilucent) | `sarahokra` | 为 PDF、Office 与 Markdown 阅读视图提供自由高亮和批注卡片，批注以可移动便签贴近原文展开。 · 最后更新 2026-12 |
| [Pick Me](https://github.com/sxinyuhoo/pickme) | `sxinyuhoo` | 在笔记与 PDF 里选中即提问，批注存成独立 Markdown 文件，原文不改 · 最后更新 2026-11 |
| [Penbook Notes](https://github.com/wangcccccct/penbook) | `wangcccccct` | 本地手写笔记本、S Pen 压感书写、PDF 批注、页面管理与导入导出。 · 最后更新 2026-12 |
| [Attachment Cards](https://github.com/Wing-zlatan/obsidian-attachment-cards) | `Wing-zlatan` | 把 PDF、Word 等文档嵌入压成可点的文件卡片，保留原生语法，点击即打开原文件 · 最后更新 2026-11 |
| [Emo Uploader](https://github.com/yaleiyale/obsidian-emo-uploader) | `yaleiyale` | 聚合多种图床，支持 GitHub、腾讯云 COS 等。 · 最后更新 2024-08 |
| [PageInk](https://github.com/ZZZdragondYNGPHX/pageink) | `ZZZdragondYNGPHX` | 在 Obsidian 中写文字、逐页绘写、展开无边画布，也能批注 PDF，用独立草稿纸演算和摘录。 · 最后更新 2026-12 |

### AI 辅助

| 插件 | 作者 | 核心功能 |
| --- | --- | --- |
| [MD Annotator](https://github.com/AIPMwx/obsidian-md-annotator) | `AIPMwx` | 选中文字写修改意见，以 CriticMarkup 格式写入 Markdown，方便交给 AI 按批注修改。 · 最后更新 2026-11 |
| [AI Connected](https://github.com/ArctiCat14/obsidian-ai-connected) | `ArctiCat14` | 把 Obsidian 笔记库变成 AI Agent 可直接读写的工作区。 · 最后更新 2026-11 |
| [Codian](https://github.com/BCS1037/codian) | `BCS1037` | 多 Provider 的 AI 代理工作台：把本地编码代理接进库、会话、技能与工具 · 最后更新 2026-10 |
| [LingXi1949](https://github.com/Cyber-bike1949/LingXi1949) | `Cyber-bike1949` | 把笔记与上下文一键送给 AI 代理，支持本地与远程终端会话 · 最后更新 2026-12 |
| [ICAP Learning Agent](https://github.com/EdwinZhanCN/obsidian-icap-agent) | `EdwinZhanCN` | 在笔记段落间做解释、回忆提问与反馈的学习助手，保留内容为纯 Markdown · 最后更新 2026-12 |
| [EVC Team Relay MCP](https://github.com/entire-vc/evc-team-relay-mcp) | `entire-vc` | 通过 MCP 协议让 AI 编程工具直接读写 Obsidian 笔记库。 [BRAT] · 最后更新 2026-02 |
| [Harness Like](https://github.com/frank6com/obsidian-harness-like) | `frank6com` | DeepSeek Harness 理念的桌面端实现：内置 Cordis 插件体系与 AI agent，可带审批读写笔记，并支持在对话内创建 Cordis 插件。 · 最后更新 2026-09 |
| [Pimate](https://github.com/gorazenxu/pimate) | `gorazenxu` | 在库内嵌入 Pi Coding Agent 与 Antigravity CLI，不离编辑器即可对话、改文件和执行命令。 · 最后更新 2026-12 |
| [Vault Codex](https://github.com/HoHoLab/vault-codex) | `HoHoLab` | 与本地 Codex 对话、处理笔记，并审阅代理的每一步操作 · 最后更新 2026-12 |
| [Nihong AI explaination](https://github.com/iikira/obsidian-nihong-ai-explain) | `iikira` | 选中日语词句，生成 AI 讲解笔记、语法拆解、翻译、离线词典与朗读 · 最后更新 2026-12 |
| [Agent Review](https://github.com/jiaoxiu20040903-crypto/Agent_Review) | `jiaoxiu20040903-crypto` | 结构化阅读批注：高亮、便签、关系线，支持人机协作，纯本地 · 最后更新 2026-12 |
| [Visual Agent Map](https://github.com/kevcltsai/visual-agent-map) | `kevcltsai` | 用可视化研究导图与 AI 协作拆解和探索复杂问题。 · 最后更新 2026-12 |
| [DeepSeek Chat](https://github.com/KivenBig/obsidian-deepseek-chat) | `KivenBig` | 自带 API Key 在 Obsidian 里用 DeepSeek 对话，支持联网与深度搜索 · 最后更新 2026-12 |
| [YOLO](https://github.com/Lapis0x0/obsidian-yolo) | `Lapis0x0` | Agent 式 AI 助手：对话、写作、白板、学习，支持 RAG、MCP、Skills 与工具调用 · 最后更新 2026-12 |
| [DSH Math Notes Assistant](https://github.com/maple110011/dsh-obsidian-math) | `maple110011` | 数学笔记的 AI 长期记忆助手：跨会话收集、打磨并连接证明与灵感，纯本地 · 最后更新 2026-12 |
| [Chinese Market](https://github.com/miaoziguan/obsidian-chinese-plugin-market) | `miaoziguan` | 面向中文用户的 Obsidian 社区插件搜索工具：输入关键词即可检索并展示翻译后的插件卡片，支持 AI 语义 / 名称 / 作者搜索。 · 最后更新 2026-12 |
| [Kimi Assistant](https://github.com/Morning-Liu/kimidian) | `Morning-Liu` | 在 Obsidian 右侧边栏嵌入 Kimi Code CLI，让 Kimi 直接成为你的笔记仓库 AI 协作者。 · 最后更新 2026-09 |
| [Better Canvas](https://github.com/OneLastHuman/obsidian-better-canvas) | `OneLastHuman` | 给画布加主题、卡片样式、标注与 AI 提问，边写边把零散想法连成一张图 · 最后更新 2026-11 |
| [AI Note Agent](https://github.com/open-center/ai-note-agent) | `open-center` | 侧边栏内与多家大模型对话，让 AI 直接读取、检索、新建与修改笔记，每次改动都有差异预览和撤销按钮。 · 最后更新 2026-11 |
| [Cobrain](https://github.com/originem0/obsidian-cobrain) | `originem0` | 文本副脑：以选中的笔记为对话材料，可讨论指定段落，材料、历史与草稿分别存档 · 最后更新 2026-12 |
| [Skill Switchboard](https://github.com/ouatis/obsidian-skill-switchboard) | `ouatis` | 在 Obsidian 里维护技能，并分发到各 agent 运行时 · 最后更新 2026-12 |
| [3D Model Gallery](https://github.com/Paipa03/obsidian-three-d-model-gallery) | `Paipa03` | 在笔记中直接查看三维模型，可浏览同目录模型并播放动画与骨架。 · 最后更新 2026-11 |
| [HiLighter](https://github.com/PandoraReads/HiLighter) | `PandoraReads` | 把高亮变成可管理的笔记卡片：多色标注、AI 分析、思维导图与 FSRS 复习 · 最后更新 2026-12 |
| [Claude Studio](https://github.com/perezamadorluisenrique-gif/claude-studio) | `perezamadorluisenrique-gif` | Notion 风格的 AI 写作、对话与库操作，由本地 Claude Code CLI 驱动 · 最后更新 2026-12 |
| [Trans-Hub Localizer](https://github.com/SakenW/trans-hub-obsidian-localizer) | `SakenW` | 给社区插件界面套本地化翻译：优先自带译文、复用社区译词，不用 AI · 最后更新 2026-11 |
| [Note Agent](https://github.com/sigmalos/Note-Agent) | `sigmalos` | 接入自有大模型，集侧边栏对话、仓库级 Agent、Diff 预览编辑、行内补全与本地语义检索。 · 最后更新 2026-11 |
| [DuoAI Assistant](https://github.com/sxpwx/obsidian-ai-assistant) | `sxpwx` | 自定义大模型接口地址与密钥，在笔记里完成续写、总结、翻译、润色和光标停留自动续写。 · 最后更新 2026-11 |
| [DuoAI-Agent-hub](https://github.com/sxpwx/DuoAI-Agent-hub) | `sxpwx` | 侧边栏调用千问办公、Qoder、Claude Code、Codex、豆包等 Agent 操作笔记库，操作前分级确认。 · 最后更新 2026-11 |
| [Tars](https://github.com/TarsLab/obsidian-tars) | `TarsLab` | 基于笔记标签和上下文，提供智能文本生成建议。 · 最后更新 2026-08 |
| [Agent Terminal](https://github.com/VaalRL/obsidian-agent-terminal) | `VaalRL` | 在 Obsidian 内嵌真实终端运行 Claude Code 等 AI 编程助手，支持新会话、续接上次会话与跳过授权 · 最后更新 2026-12 |
| [Vault Coach](https://github.com/Wanjin5508/vault-coach) | `Wanjin5508` | AI 学习助手：带引用的问答、语义检索、按笔记出练习题、学习地图与掌握度 · 最后更新 2026-11 |
| [Claudian Plus](https://github.com/wuyifan-code/Claudian-plus) | `wuyifan-code` | 以 Codex 为主的多智能体工作台，把编码代理接进库里的笔记与会话 · 最后更新 2026-12 |
| [Claudian Scheduler](https://github.com/XIKONGSAKET/claudian-scheduler) | `XIKONGSAKET` | 定时向 Claudian 的指定对话框发送任务：把请求排到 DeepSeek 低谷时段（北京时间 00:30-08:30）自动发出，节省 API 成本。 · 最后更新 2026-08 |
| [AI Vault Assistant](https://github.com/XinwangTao/obsidian-ai-vault-assistant) | `XinwangTao` | 本地 AI 助手：整理库内笔记、构建关联、列出插件与命令，可接 MCP 供外部 Agent 调用 · 最后更新 2026-09 |
| [IStart-Note-AI](https://github.com/yan-istart/IStart-Note-AI-Plugin) | `yan-istart` | AI 知识管理与写作助手，支持在 Obsidian 内对话检索库内笔记并辅助整理内容。 · 最后更新 2026-12 |
| [Vault Agent](https://github.com/yanqingwang/opensource-AI-vault-agent) | `yanqingwang` | 国内可直连的 AI 库代理，支持 DeepSeek、GLM、Kimi、Qwen，能自主搜索与编辑笔记 · 最后更新 2026-11 |
| [bz Reader](https://github.com/yeshimei/bz-reader) | `yeshimei` | 把 Obsidian 变成全能本地阅读器，支持 PDF 与漫画、AI 全书问答、离线有声书及阅读统计。 · 最后更新 2026-12 |
| [bz Review](https://github.com/yeshimei/bz-review) | `yeshimei` | 由 AI 自动制卡与整理卡片，并结合 FSRS-7 间隔重复算法安排复习，让你专注阅读与记忆。 · 最后更新 2026-12 |
| [claudian](https://github.com/YishenTu/claudian) | `YishenTu` | 把 Claude Code／Codex 嵌进 Obsidian，当 AI 协作者做代码与写作辅助 · 最后更新 2026-12 |
| [Canvas Smart Paste](https://github.com/zhao414/canvas-smart-paste) | `zhao414` | Obsidian 插件：智能粘贴剪贴板内容到 Canvas。 · 最后更新 2026-11 |

### 数据同步与集成

| 插件 | 作者 | 核心功能 |
| --- | --- | --- |
| [Notes to HTML Pages](https://github.com/afanos/notes-to-html-pages) | `afanos` | 将 Markdown 长笔记导出为清晰可读、带目录和批注的 HTML 阅读页，并支持在 Obsidian 内直接阅读。 · 最后更新 2026-06 |
| [Wechat Public Platform](https://github.com/ai-chen2050/obsidian-wechat-public-platform) | `ai-chen2050` | 将笔记内容排版并同步到微信公众号平台。 · 最后更新 2026-04 |
| [ZotLit](https://github.com/aidenlx/zotlit) | `aidenlx` | Zotero 文献研究台：库内检索与批注 PDF、生成文献笔记、边写边引并导出带参考文献的 Word。 · 最后更新 2026-12 |
| [AI Linzi](https://github.com/AlinaWang321/ai-linzi-obsidian) | `AlinaWang321` | 把 AI霖子接入 Obsidian 数字大脑，支持侧边栏对话、Vault 搜索、内容创作、文章配图、公众号排版与发布。 · 最后更新 2026-12 |
| [AniLink](https://github.com/beimohai/AniLink-Obsidian) | `beimohai` | 番剧检索、RSS 订阅下载、媒体播放与弹幕，支持 Bangumi 收藏、观看进度和评价同步。 · 最后更新 2026-12 |
| [MeshSync](https://github.com/cimu233/obsidian-mesh-sync) | `cimu233` | 无服务器局域网同步：自动发现设备、加密传输、亚秒级更新 · 最后更新 2026-08 |
| [WeChat Reader](https://github.com/Cynthia2023XY/obsidian-wechat-reader) | `Cynthia2023XY` | 订阅 RSS、Atom 和微信公众号，阅读、收藏并归档为 Markdown. · 最后更新 2026-11 |
| [Synology QuickSync](https://github.com/fangjing2021/obsidian-synology-sync) | `fangjing2021` | 通过群晖 File Station 与 QuickConnect 把笔记库双向同步到 NAS · 最后更新 2026-11 |
| [Multi Backup](https://github.com/Hong-Da/Obsidian-multi-backup) | `Hong-Da` | 一次备份到多处：本地文件夹、Git、WebDAV、S3 兼容存储与网盘，可选主目标 · 最后更新 2026-11 |
| [Flomo ZIP Import](https://github.com/iBlinkQ/Flomo2Obsidian) | `iBlinkQ` | 纯本地离线导入 flomo 导出的 ZIP 压缩包，批量转为 Obsidian Markdown 笔记 · 最后更新 2026-11 |
| [WP Publisher](https://github.com/irisable/wp-publisher-for-obsidian) | `irisable` | 把笔记发布到 WordPress 并做受控双向同步：Gutenberg 区块、媒体去重、预览与多站点发布。 · 最后更新 2026-11 |
| [PDFmark](https://github.com/Johns18104/obsidian-pdfmark) | `Johns18104` | 在库内阅读和批注 PDF，支持高亮、手写、形状和便签，批注可导出为 Markdown 笔记或写入 PDF。 · 最后更新 2026-12 |
| [Citekey Import Bridge](https://github.com/KeiYuHin/zotero-obsidian-bridge) | `KeiYuHin` | 为 Zotero → Obsidian 的 citekey 文献笔记流程提供的两个配套插件，需配合安装。 · 最后更新 2026-12 |
| [Dedao KB Sync](https://github.com/leschamy4-del/obsidian-dedao-kb-sync) | `leschamy4-del` | 同步得到大脑知识库与订阅内容到 Obsidian，按库/博主自动建文件夹并打标签 · 最后更新 2026-09 |
| [LUMI Sync](https://github.com/lufei150426/lumi-sync) | `lufei150426` | 跨平台知识入库工具：将微信、飞书、网页的文章、聊天与音视频经 AI 整理后沉淀到笔记库 · 最后更新 2026-08 |
| [Wucai](https://github.com/makediff/obsidian-wucai) | `makediff` | 同步"五彩"高亮标注服务中的内容。 [BRAT] · 最后更新 2026-12 |
| [YPP Book Shelf](https://github.com/mazaoshe/ypp-book-shelf) | `mazaoshe` | 把知识库里的书籍笔记显示成封面书架，并从微信读书 / 豆瓣补全封面与书籍属性。 · 最后更新 2026-11 |
| [WeChat Inbox Sync](https://github.com/mingjuner123-spec/wechat-inbox-sync) | `mingjuner123-spec` | 将微信小程序收集的文字、网页、音频与文件同步进 Obsidian 笔记库。 · 最后更新 2026-12 |
| [Enhancing Export](https://github.com/mokeyish/obsidian-enhancing-export) | `mokeyish` | 通过 Pandoc 增强导出功能，支持多种格式如 Docx, LaTeX。 [BRAT] · 最后更新 2026-11 |
| [WeLink](https://github.com/nextcaicai/WXLink) | `nextcaicai` | 微信与库之间的消息桥：收发消息、附件与文章 · 最后更新 2026-11 |
| [Bi Ji Tong Bu](https://github.com/notesynchelper/obsidian-notehelper-v2) | `notesynchelper` | 同步微信「笔记同步助手」收集的公众号、小红书、得到等内容到 Obsidian · 最后更新 2026-12 |
| [Nutstore Sync](https://github.com/nutstore/obsidian-nutstore-sync) | `nutstore` | 通过 WebDAV 协议与坚果云进行双向同步，支持增量同步和智能冲突解决。 [BRAT] · 最后更新 2026-12 |
| [Moye Notes](https://github.com/onecat-77/moye-notes-free) | `onecat-77` | 在库内手写批注 PDF、创建手写笔记本，批注单独保存并能导出带标注的 PDF 副本。 · 最后更新 2026-11 |
| [Zisuzi-Weread-MP](https://github.com/pixelxzen/Zisuzi-Weread-MP) | `pixelxzen` | 微信读书公众号盯采：登录后自动抓取书架里订阅的公众号更新，把每篇文章（含图片）归档为本地 Markdown 笔记。 · 最后更新 2026-10 |
| [360AI Cloud Sync](https://github.com/Qihoo360/obsidian-yunpan-sync) | `Qihoo360` | 与 360AI 云盘双向同步整个仓库：增量传输、跟随删除与重命名、冲突时保留本地副本。 · 最后更新 2026-12 |
| [QYY Baidu Sync](https://github.com/QYY542/qyy-baidu-sync) | `QYY542` | 通过百度网盘增量同步笔记和附件，保留冲突版本并记录待同步改动. · 最后更新 2026-11 |
| [Dinox Sync](https://github.com/ryzencool/dinox-sync) | `ryzencool` | 将 Dinox 笔记同步到 Obsidian，也可以将 Obsidian 笔记推送到 Dinox。 · 最后更新 2026-11 |
| [LAN Vault Sync](https://github.com/senjanson/lan-vault-sync) | `senjanson` | 局域网内多台设备直连同步笔记与附件，按字符合并双方编辑避免冲突，无需云端与服务器 · 最后更新 2026-12 |
| [Daoru](https://github.com/shiyi-sun/obsidian-plugins-sun-daoru) | `shiyi-sun` | 把 Word (.docx) 文档导入为 Markdown 笔记，提取图片和替代文字，保留标题、列表、表格与链接，并列出没能导入的内容。 · 最后更新 2026-11 |
| [ConfigSync Hub](https://github.com/silence-lei/configsync-hub) | `silence-lei` | 跨库同步配置：插件、主题、CSS 片段、快捷键与设置一次配置多库生效 · 最后更新 2026-12 |
| [Quark Note Sync](https://github.com/Skyonesss/quark-note-sync) | `Skyonesss` | 通过夸克网盘在 Windows 与 Android 之间直接同步笔记，无需电脑中转或常驻辅助服务。 · 最后更新 2026-12 |
| [LiveSync](https://github.com/vrtmrz/obsidian-livesync) | `vrtmrz` | 利用自托管的 CouchDB 或类似服务实现多设备实时同步。 · 最后更新 2026-12 |
| [Douban](https://github.com/Wanxp/obsidian-douban) | `Wanxp` | 从豆瓣导入你的书影音数据。 [BRAT] · 最后更新 2026-08 |
| [Feishu Wiki Sync Double](https://github.com/wsa0227/feishu-sync-double) | `wsa0227` | 把飞书知识库的多层目录与单篇分享文档拉取到本地，支持多库管理与只读保护 · 最后更新 2026-12 |
| [Messager](https://github.com/xiaotianhu/obsidian-messager) | `xiaotianhu` | 通过微信、HTTP API 或邮件把消息发进 Obsidian · 最后更新 2026-03 |
| [bz bill](https://github.com/yeshimei/bz-bill) | `yeshimei` | 把支付宝、微信和银行流水导入 Obsidian，自动查重归类，并用 AI 复核与解答。 · 最后更新 2026-12 |
| [WeRead Plugin](https://github.com/zhaohongxuan/obsidian-weread-plugin) | `zhaohongxuan` | 同步微信读书的书籍、标注和想法。 · 最后更新 2026-12 |
| [Zhihu on Obsidian](https://github.com/zimya/zhihu_obsidian) | `zimya` | 允许你在 Obsidian 内将 markdown 内容直接发布到知乎（中文问答平台）。 · 最后更新 2026-11 |

### 效率与系统

| 插件 | 作者 | 核心功能 |
| --- | --- | --- |
| [MySecret](https://github.com/abismalmx/MySecret) | `abismalmx` | 用 AES-256-GCM 与 Argon2id 加密笔记和附件，不破坏搜索与关系图 · 最后更新 2026-12 |
| [Personal Assistant](https://github.com/edonyzpc/personal-assistant) | `edonyzpc` | 自动化管理你的库，如定期创建笔记、整理文件等。 · 最后更新 2026-12 |
| [Download Pulse](https://github.com/elliott-json-park/obsidian-download-pulse) | `elliott-json-park` | 插件作者的下载分析看板：各插件下载量、排名与里程碑，可监控竞品并导出分享卡片 · 最后更新 2026-12 |
| [File Ignore](https://github.com/Feng6611/Obsidian-File-Ignore) | `Feng6611` | 用点前缀管理文件索引，真正隐藏或排除文件，体验类似 .gitignore · 最后更新 2026-10 |
| [Chinese Notes](https://github.com/Frank998-dpf/plugin-zh-notes) | `Frank998-dpf` | 给已装插件补充中文别名、用途说明和个人备注，内置 6329 条离线译名 · 最后更新 2026-12 |
| [Remember Settings Window](https://github.com/GitHub-Xzhi/obsidian-remember-settings-window) | `GitHub-Xzhi` | 记住并恢复【在独立窗口中打开设置】窗口的尺寸和位置。 · 最后更新 2026-08 |
| [Files Cooker](https://github.com/ivaneye/obsidian-files-cooker) | `ivaneye` | 对库内文件进行批量操作和处理。 · 最后更新 2026-10 |
| [Storage Cleanup](https://github.com/jiaoyingxing/storage-cleanup) | `jiaoyingxing` | 像手机存储空间一样查看仓库占用，按类目统计内容、插件数据与回收站大小，可清理大文件、0 字节文件与空文件夹。 · 最后更新 2026-12 |
| [Bamboo Immortals](https://github.com/miaoziguan/obsidian-bamboo-immortals) | `miaoziguan` | 竹林修仙传：基于 OGAS 理念的中国风目标自动化管理 · 最后更新 2026-12 |
| [PrismGlass](https://github.com/neoalex11/prism-glass) | `neoalex11` | 一键为 Obsidian 加上仿 macOS 毛玻璃界面与窗口透明，并用四级配色区分笔记、标题与正文。 · 最后更新 2026-12 |
| [China BRAT](https://github.com/notesynchelper/chinabrat) | `notesynchelper` | 粘贴插件仓库地址即可安装社区插件，面向国内网络环境提供镜像示例地址 · 最后更新 2026-08 |
| [obsidian-i18n](https://github.com/obsidian-forged/i18n) | `obsidian-forged` | 一个帮助用户翻译其他插件界面的工具。 [BRAT] · 最后更新 2026-12 |
| [obsidian-manager](https://github.com/obsidian-forged/better-manager) | `obsidian-forged` | 更强的插件管理器：延迟启动、批量启停、分组与标签、从 GitHub 安装与冲突诊断 · 最后更新 2026-12 |
| [Password Protection](https://github.com/qing3962/password-protection) | `qing3962` | 为指定的笔记或文件夹设置访问密码。 · 最后更新 2026-08 |
| [Pluscan](https://github.com/quasicry/pluscan) | `quasicry` | 从库内的本地文件夹或 zip 安装插件，安装前有确认卡片 · 最后更新 2026-10 |
| [SVG Sticker](https://github.com/rimpk901/obsidian-svg-sticker) | `rimpk901` | 给笔记、文件夹和 Make.md 空间贴上自定义 SVG 图标，可批量分配 · 最后更新 2026-11 |
| [Bring to Front](https://github.com/rockbenben/bring-obsidian-to-front) | `rockbenben` | 后台出现弹窗或通知时自动把 Obsidian 窗口置顶 · 最后更新 2026-10 |
| [Content Library Dashboard](https://github.com/sourit2001/content-library) | `sourit2001` | 给书、播客、网页剪辑与任意文件夹做液态玻璃风格看板首页，自动识别目录，主题包部分带环境音。 · 最后更新 2026-12 |

### 学术与写作

| 插件 | 作者 | 核心功能 |
| --- | --- | --- |
| [Hypomnema](https://github.com/Floernt/hypomnema) | `Floernt` | 在段落或某个点上写批注、回复并分类，批注以纯文本存回笔记，可全库搜索 · 最后更新 2026-12 |
| [AindentPaper](https://github.com/louvlwu/obsidian-aindentpaper) | `louvlwu` | 按东亚排版习惯给段落加首行缩进，可拆分硬换行，并叠加纸质纹理背景；段距与行高可调。 · 最后更新 2026-10 |
| [Banxin Typography](https://github.com/simoneven/obsidian-banxin) | `simoneven` | 像 Word 一样用图形界面排版中文笔记：字号、中英文字体、行距、首行缩进、标题编号，内置国标公文与学术论文模板 · 最后更新 2026-11 |
| [NoteToMP](https://github.com/sunbooshi/note-to-mp) | `sunbooshi` | 保留 Obsidian 原生语法与公式图表，30+ 主题一键排版并发送至微信公众号草稿箱。 · 最后更新 2026-12 |
| [LaTeX Autofill](https://github.com/yikhan519/latex-autofill) | `yikhan519` | 在 $…$ 里输中文关键词就补出 LaTeX 模板，Tab 跳占位符，内置公式搜索，完全离线 · 最后更新 2026-12 |

### 思维导图与阅读

| 插件 | 作者 | 核心功能 |
| --- | --- | --- |
| [MindFlow](https://github.com/AuroraEchop/MindFlow) | `AuroraEchop` | 把任意笔记原位切成可编辑放射状导图，同一文件不新建，改动直写回 Markdown · 最后更新 2026-11 |
| [MindTree](https://github.com/Awen-9/obsidian-mindtree) | `Awen-9` | 把 Markdown 大纲渲染成 XMind 风格导图，标题与列表即节点，改动写回 Markdown · 最后更新 2026-11 |
| [Excali Canvas Optimizer](https://github.com/changxi4848/excalidraw-canvas-optimizer) | `changxi4848` | Excalidraw 配套优化：导航小地图 + 顺滑缩放拖动，几千笔画也不卡。 · 最后更新 2026-12 |
| [Foxycape PDF](https://github.com/foxycape/obsidian-pdf) | `foxycape` | 内嵌 PDF 阅读器，高亮、引文与深链都能回到原文 · 最后更新 2026-11 |
| [MindCanvas](https://github.com/gengyabc/naotu) | `gengyabc` | 在 Obsidian 中创建和编辑脑图与思维地图，支持节点展开与结构化梳理 · 最后更新 2026-06 |
| [Canvas Joy](https://github.com/joyitang/canvas-joy) | `joyitang` | 在原生 Canvas 上提供 Heptabase 风格的笔记卡、分区、思维导图、聚焦模式与画布内搜索。 · 最后更新 2026-12 |
| [Advanced Mindmap](https://github.com/junhuihuang/obsidian-advanced-mindmap) | `junhuihuang` | 把 Markdown 笔记渲染成可编辑的思维导图，增删改节点直接写回原笔记 · 最后更新 2026-11 |
| [Link Mindmap](https://github.com/licfcn/link-mindmap) | `licfcn` | 卢曼卡片盒式的链接思维导图：节点即笔记，用 frontmatter 建立关联 · 最后更新 2026-10 |
| [Grove Reader](https://github.com/LLllCCC/grove-reader) | `LLllCCC` | 支持多种电子书格式的阅读与划线批注，一键生成可回跳原文的笔记。 · 最后更新 2026-11 |
| [MarkMind](https://github.com/MarkMindCkm/obsidian-markmind) | `MarkMindCkm` | 在 Obsidian 中创建和编辑思维导图，并支持 PDF 标注。 · 最后更新 2026-11 |
| [Canvas Quick Mindmap](https://github.com/RainaJIA716/obsidian-canvas-quick-mindmap) | `RainaJIA716` | 在 Canvas 上用键盘画思维导图：Enter 加子节点、Tab 加同级节点并自动连线，可自动布局与搜索。 · 最后更新 2026-10 |
| [MindBraid](https://github.com/Soren-ac/MindBraid) | `Soren-ac` | 将 Markdown 笔记转为可交互编辑的思维导图，支持多种布局、主题、搜索与导入导出。 · 最后更新 2026-12 |
| [Mind Elixir Mindmap](https://github.com/SSShooter/obsidian-mindmap) | `SSShooter` | 为 Obsidian 提供 Markdown 转思维导图 + 内嵌思维导图功能。 · 最后更新 2026-11 |
| [Easy Text Highlighter](https://github.com/tiffanyiong/easy-text-highlighter) | `tiffanyiong` | 高亮、下划线并归类选中文字，可按颜色或样式筛选后复制或导出 · 最后更新 2026-11 |
| [MindMap Studio](https://github.com/WinterMosquito/Obsidian-Mindmap-Studio) | `WinterMosquito` | 在 Obsidian 里创建和编辑专业思维导图：六种布局、节点搜索、拖拽排序，支持内部链接、附件导入和图片导出 · 最后更新 2026-11 |
| [Mind Tree](https://github.com/wucy-personal/obsidian-mind-tree) | `wucy-personal` | AI 导图与主题笔记深度绑定：层级即思路路径，每个主题对应一篇独立笔记 · 最后更新 2026-12 |
| [Mubu Mindmap](https://github.com/xkk1213/mubu-mindmap) | `xkk1213` | 把 Markdown 笔记转成幕布式思维导图，标题列表自动成树，正文表格图片不截断，调层级不改原文。 · 最后更新 2026-11 |
| [Canvas Mind Map](https://github.com/Zenolzx/Canvas-Mind-Map) | `Zenolzx` | 从 Markdown 生成可折叠的 Canvas 思维导图，内置七种布局 · 最后更新 2026-11 |

### 娱乐与多媒体

| 插件 | 作者 | 核心功能 |
| --- | --- | --- |
| [Vault Pet](https://github.com/elliott-json-park/obsidian-vault-pet) | `elliott-json-park` | 写作养成游戏：每日字数目标、专注计时与完成任务换经验金币，像素猫随写作成长 · 最后更新 2026-12 |
| [Hans TW TTS](https://github.com/hansai-art/obsidian-tw-tts) | `hansai-art` | 用系统内置繁中语音朗读笔记，逐句反白跟读，界面全为繁体中文。 · 最后更新 2026-09 |
| [Library](https://github.com/venvk/obsidian-library-plugin) | `venvk` | 把电影、剧集、书籍、动漫、游戏和音乐整理成封面卡片墙：应用内搜索自动填充元数据，按集和章节记录进度与评分，界面和说明文档均有中文。 · 最后更新 2026-12 |
| [A-Life-Archive](https://github.com/VinVinVin444/A-Life-Archive-Releases) | `VinVinVin444` | 个人作品与人生档案管理工作台，在一个界面中集中整理书籍、电影、音乐、旅行、游戏、自定义作品、章节资料、统计与时间轴。 · 最后更新 2026-12 |
| [Chess Tree](https://github.com/west-shell/obsidian-chess-tree) | `west-shell` | 国际象棋（含 Chess960）的变着树，在 Obsidian 中展开棋局分支。 · 最后更新 2026-11 |
| [obsidian-xiangqi](https://github.com/west-shell/obsidian-xiangqi) | `west-shell` | 中国象棋变体树，用于在 Obsidian 中可视化棋局分支。 · 最后更新 2026-11 |

### 其他工具

| 插件 | 作者 | 核心功能 |
| --- | --- | --- |
| [Sub Page](https://github.com/aStudyMachine/sub-page) | `aStudyMachine` | 在侧栏把笔记组织成可展开的页面树，正文可用列表或卡片展示子页面。 · 最后更新 2026-12 |
| [xiaoji](https://github.com/cimuyang/xiaoji) | `cimuyang` | 简洁的小记空间：在原生 Markdown 里记录、查找与回顾想法 · 最后更新 2026-11 |
| [Mermaid Standard](https://github.com/dmstory/obsidian-mermaid-standard) | `dmstory` | 接管 Obsidian 自研的 Pele 渲染引擎，改用官方 mermaid，使主题与外观配置重新生效。 · 最后更新 2026-11 |
| [Canvas Authoring](https://github.com/guopanqi/obsidian-canvas-authoring) | `guopanqi` | 沿用标准的 nodes 和 edges 数组。需要自定义外观时，在节点对象上直接写入以下可选值。 · 最后更新 2026-12 |
| [HTML Widget Embed](https://github.com/MrDongShan/obsidian-html-widget) | `MrDongShan` | 把库里的 .html 文件渲染成笔记中的可交互组件。 · 最后更新 2026-11 |
| [Note Galaxy](https://github.com/remageht/note-galaxy) | `remageht` | 三维笔记关系图，笔记化作星体绕黑洞运转，带仪表盘与辉光特效，界面支持简体中文。 · 最后更新 2026-12 |
| [Hover Bar](https://github.com/saltcoffee/hover-bar) | `saltcoffee` | 选中文字弹出轻量浮动工具栏，可调颜色、高亮与内链 · 最后更新 2026-12 |
| [Chinese UI Translator](https://github.com/Tangerine-Cat888/chinese-ui-translator) | `Tangerine-Cat888` | 按需将插件界面汉化为简体中文，保存词典后离线应用，保留插件名称与原始文件。 · 最后更新 2026-12 |
| [Target Copy](https://github.com/tanjialin-labs/target-copy) | `tanjialin-labs` | 按目标应用生成合适格式复制笔记：文档、Notion、Slack 等，本地转换不改原文。 · 最后更新 2026-12 |
| [A-Personal-Records](https://github.com/VinVinVin444/A-Personal-Records-Releases) | `VinVinVin444` | 用于管理个人记录、物品、关系、账单与数据画板的 Obsidian 插件。 · 最后更新 2026-12 |
| [Bilingual Reader](https://github.com/zhouweico/obsidian-bilingual-reader) | `zhouweico` | 把当前笔记译成指定语言并另存为新文件——原文一个字都不改。 · 最后更新 2026-10 |
| [Family Tree Canvas](https://github.com/zyk-13/family-tree-canvas) | `zyk-13` | 在画布上手绘家谱：一行一代，不必为每个人建笔记 · 最后更新 2026-10 |

> 新收录的插件候选池已移出首页，见 [OBSERVE.md](OBSERVE.md)。

## 精选中文主题

| 主题 | 作者 | 一句话介绍 |
| --- | --- | --- |
|[Border](https://github.com/Akifyss/obsidian-border)|`Akifyss`|干净且高度自定义——卡片化布局、背景图与主色随心配|
|[Oreo](https://github.com/carols12352/Oreo-theme)|`carols12352`|奥利奥配色：巧克力黑与奶油白双模式，圆润可爱|
|[Zen](https://github.com/laughmaker/Zen)|`laughmaker`|为专注写作与舒适阅读而生的现代极简|
|[Maple](https://github.com/subframe7536/obsidian-theme-maple)|`subframe7536`|现代圆润、动效精致，内嵌自研字体 Maple Mono|
|[Scriptorium](https://github.com/ouatis/obsidian-scriptorium)|`ouatis`|把笔记变回一页暖纸——学术衬线排版，为长文读写而设|

## 给 AI Agent 的插件索引

列表同时提供机器可读入口（随每轮扫描自动更新），直接交给 Agent 检索、推荐或给已有插件库做体检即可：

```bash
npx skills add PKM-er/awesome-obsidian-zh --skill awesome-obsidian-plugins
```

- **数据与说明**：[`plugins.json`](plugins.json)（约 400 条精选结构化索引）· [`llms.txt`](llms.txt)（字段说明、推荐与排序规则、CLI 用法）· [`SKILL.md`](skills/awesome-obsidian-plugins/SKILL.md)（Agent Skill 与推荐/体检脚本）
- **插件库体检提示词与新手安装指南**：见 [GUIDE.md](GUIDE.md)

## 参与共建

- **给国际插件做汉化**（零代码也可让 Agent 协助提 PR）：见 [社区汉化指引（I18N_GUIDE.md）](I18N_GUIDE.md)
- **推荐插件 / 补充描述 / 查看自动收录门槛**：见 [贡献指南（CONTRIBUTING.md）](CONTRIBUTING.md) 或直接 [提交 Issue](https://github.com/PKM-er/awesome-obsidian-zh/issues)

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=PKM-er/awesome-obsidian-zh&type=Date)](https://star-history.com/#PKM-er/awesome-obsidian-zh&Date)
