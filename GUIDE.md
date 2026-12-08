# 新手入门与中文社区资源

## 新手入门

第一次用 Obsidian 或第一次装社区插件？按下面三步即可：

1. **开启社区插件市场**：打开 Obsidian → `设置` → `第三方插件` → 关闭「安全模式」→ 点击「浏览」即可搜索并安装插件。
2. **装社区商店里搜不到的插件**：部分小众或刚发布的中文插件标有 `[BRAT]`，尚未进入官方市场。可先安装 [BRAT](https://github.com/TfTHacker/obsidian42-brat) 插件，再填入对应 GitHub 仓库地址（形如 `用户名/仓库名`）即可安装。
3. **装中文主题**：到 `设置 → 外观 → 主题 → 管理 → 打开社区主题市场` 搜索 [README](README.md#精选中文主题) 里的主题名即可一键应用。

> 提示：社区插件与主题都保存在你的本地库里，随时可在「第三方插件 / 外观」里停用或卸载；不确定的插件，先用一个测试库试用更稳妥。

## 官方中文社区与资源

- **[Obsidian 中文论坛](https://forum-zh.obsidian.md/)**：官方的中文用户交流社区。
- **[Discord 官方中文频道](https://discord.com/channels/686053708261228577/735629542906920993)**：实时的在线聊天频道。
- **[Obsidian 官方中文文档](https://publish.obsidian.md/help-zh/%E7%94%B1%E6%AD%A4%E5%BC%80%E5%A7%8B)**：官方文档的中文翻译版（更新稍有延迟）。
- **[PKMer](https://pkmer.cn/)**：致力于打造东半球强大的知识管理社区，提供丰富的教程和资源。
- **[LifeOS](https://github.com/quanru/obsidian-example-lifeos)**：一个基于 Obsidian 打造的个人生活管理系统范例。

## 用 AI Agent 给已有插件库做体检

如果你的库里已经装了不少插件，可以把下面这段发给能读本地文件的 Agent：

> 「读取我 Obsidian 库里的 `.obsidian/community-plugins.json`，结合 awesome-obsidian-zh 的 `plugins.json`（或运行 `skills/awesome-obsidian-plugins/scripts/audit.py`）帮我体检已装插件：标出已归档/长期未更新的风险项、功能重叠可以精简的组合、有中文界面替代的插件，以及适合发起汉化 PR 的英文插件。」

更多机器可读字段与命令行脚本用法，见 [`llms.txt`](llms.txt) 和 [`skills/awesome-obsidian-plugins/SKILL.md`](skills/awesome-obsidian-plugins/SKILL.md)。
