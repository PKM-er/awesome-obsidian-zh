# 贡献指南

我们欢迎所有用户参与共建，让 [Awesome-Obsidian-zh](README.md) 变得更好！

如果你发现或开发了优秀的中文插件/主题，或希望对现有条目进行补充修改，请通过 **[提交一个 Issue](https://github.com/PKM-er/awesome-obsidian-zh/issues)** 或提交 Pull Request。

## 收录标准与自动化规则

1. **强相关性**：插件/主题由中文开发者主导，或对中文环境有特别优化，或拥有高质量的中文翻译。
2. **可用性与自动升降档**：插件/主题在 Obsidian 最新版中可稳定运行。新条目先进入「[新插件观察区](OBSERVE.md)」，建仓满 30 天且有 5 个以上 Star 或 500 次以上下载后，自动转入首页主题表格；建仓满 120 天仍不足 3 个 Star、200 次下载且 180 天没有更新的条目会被自动移出。
3. **遵循格式**：提交时请参考 [README.md](README.md#原生中文插件欢迎支持) 的表格格式。

> 多数条目由脚本从 Obsidian 社区插件市场自动筛选，升降档也由脚本自动完成，没有人工闸门。因门槛被挡但有实际用户或中文适配的插件，欢迎在 Issue 中说明。

## 补充中文描述

被脚本跳过、等待人工补一句中文描述的插件，都记在 [`.github/needs-desc.md`](.github/needs-desc.md) 里；补充方式是在 `.github/scripts/curated.json` 的 `descriptions` 中加一行即可。

## 参与插件汉化

无需代码背景，你也可以直接借助 AI Agent 为热门国际插件补全简体中文翻译。完整执行规程、提示词与待汉化插件列表见 **[社区汉化指引（I18N_GUIDE.md）](I18N_GUIDE.md)**。
