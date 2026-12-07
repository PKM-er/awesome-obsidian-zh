"""Capability tag taxonomy and derivation for plugins.json."""
import re

CAPABILITY_LABELS = {
    "sync": "同步备份",
    "publish": "发布导出",
    "writing": "写作辅助",
    "knowledge": "知识管理",
    "tasks": "任务日程",
    "reading": "阅读标注",
    "media": "图片附件",
    "ai": "AI 助手",
    "ui": "界面外观",
    "editing": "编辑排版",
    "canvas": "画布白板",
    "search": "搜索检索",
    "chinese": "中文增强",
    "learning": "学习记忆",
    "data": "数据处理",
    "translation": "翻译本地化",
    "security": "安全加密",
    "dev": "开发调试",
    "automation": "自动化流程",
    "fun": "趣味娱乐",
}

# Each capability is (Chinese substrings, ASCII words). ASCII entries match on
# word boundaries; Chinese ones are plain substring hits. Keep terms specific:
# a generic word like 生成 or 编辑 tags dozens of unrelated plugins.
CAPABILITY_KEYWORDS = {
    "sync": (
        ("同步", "备份", "云盘", "网盘", "云端", "多端", "增量", "副本", "快照"),
        ("sync", "backup", "webdav", "s3", "dropbox", "onedrive", "snapshot"),
    ),
    "publish": (
        ("发布", "导出", "博客", "静态站点", "站点", "公众号", "导出为", "打印", "纸张"),
        ("publish", "deploy", "export", "hugo", "hexo", "jekyll", "blog", "print"),
    ),
    "writing": (
        ("写作", "长篇", "小说", "写书", "字数", "稿件", "正文", "草稿", "专注写作"),
        ("writing", "novel", "draft", "prose", "longform", "wordcount"),
    ),
    "knowledge": (
        ("知识", "双链", "图谱", "卡片", "反向链接", "索引", "大纲", "关系图", "别名", "译名", "笔记历史", "目录", "相对路径"),
        ("graph", "backlink", "zettel", "dataview", "outline", "index"),
    ),
    "tasks": (
        ("任务", "待办", "日程", "日历", "提醒", "番茄", "甘特", "看板", "习惯", "倒数日", "纪念日", "日记", "时间线", "短想法"),
        ("task", "todo", "calendar", "gantt", "kanban", "habit", "project"),
    ),
    "reading": (
        ("阅读", "划线", "摘录", "书签", "高亮", "标注", "文献", "豆瓣", "微信读书", "读完", "诗歌", "朗读"),
        ("reader", "highlight", "annotation", "epub", "kindle", "weread", "book", "excerpt"),
    ),
    "media": (
        ("图片", "附件", "图床", "压缩", "视频", "音频", "相册", "截图", "素材", "录音"),
        ("image", "attachment", "upload", "media", "gallery", "photo", "video"),
    ),
    "ai": (
        ("大模型", "问答", "提示词", "对话", "向量", "AI 助手", "智能体", "代理", "文本生成"),
        ("ai", "llm", "gpt", "copilot", "ollama", "openai", "embedding", "chat", "agent"),
    ),
    "ui": (
        ("界面", "主题", "图标", "外观", "侧边栏", "侧栏", "标签页", "面板", "布局", "字体", "动画", "美化", "视图", "浏览", "工具栏", "光标", "托盘", "窗口", "导航", "浮窗", "文件列表", "组件"),
        ("theme", "icon", "sidebar", "panel", "layout", "css", "style", "tab", "view", "browser", "toolbar", "cursor", "tray", "window", "navigator", "widget"),
    ),
    "editing": (
        ("排版", "缩进", "快捷键", "代码块", "公式", "拼写", "格式化", "行内编辑", "查找", "替换", "粘贴", "剪贴板", "加粗", "斜体", "标点", "复制笔记", "复制并追加"),
        ("markdown", "latex", "vim", "snippet", "format", "spell", "editor", "paste", "clipboard", "codeblock", "code block"),
    ),
    "canvas": (
        ("画布", "白板", "手绘", "绘图", "思维导图", "思维地图", "电路图", "家谱", "手写", "星图", "涂鸦"),
        ("canvas", "whiteboard", "excalidraw", "draw", "sketch", "mindmap", "diagram"),
    ),
    "search": (
        ("搜索", "检索", "全文", "正则", "查找替换", "模糊搜索"),
        ("search", "grep", "query", "fulltext", "regex"),
    ),
    "chinese": (
        ("中文分词", "拼音", "汉字", "中文学习", "中文搜索", "中文别名", "中文输入", "中文标点", "中文自然语言", "字形", "注音"),
        ("pinyin", "cjk", "chinese"),
    ),
    "learning": (
        ("记忆", "复习", "闪卡", "词典", "背单词", "练习", "精听", "间隔重复"),
        ("flashcard", "spaced", "quiz", "vocabulary", "learning"),
    ),
    "data": (
        ("数据", "表格", "数据库", "查询", "统计", "图表", "元数据", "属性", "字段", "清单", "成本", "价格"),
        ("csv", "json", "spreadsheet", "chart", "frontmatter", "properties", "sql", "table"),
    ),
    "translation": (
        ("翻译", "汉化", "本地化", "多语言"),
        ("translate", "translation", "i18n", "localization", "locale"),
    ),
    "security": (
        ("加密", "密码", "密文", "锁屏", "隐私"),
        ("encrypt", "password", "aes", "lock"),
    ),
    "dev": (
        ("开发", "调试", "测试", "热重载", "开发者", "插件模板", "版本控制", "提交"),
        ("api", "debug", "sdk", "typescript", "brat", "dev", "git", "commit", "version"),
    ),
    "automation": (
        ("自动化", "模板", "脚本", "定时", "命令", "工作流", "批量", "批处理", "实用功能", "工具箱"),
        ("template", "script", "automation", "workflow", "macro", "command"),
    ),
    "fun": (
        ("象棋", "棋局", "棋盘", "游戏", "养成"),
        ("chess", "xiangqi", "bingo", "game"),
    ),
}


def _capability_hit(term, text):
    if term.isascii():
        return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text) is not None
    return term in text


def derive_capabilities(name, description):
    """Return capability keys in canonical order for a plugin row."""
    text = f"{name} {description}".lower()
    return [
        cap
        for cap, (cjk_terms, ascii_terms) in CAPABILITY_KEYWORDS.items()
        if any(_capability_hit(t, text) for t in cjk_terms)
        or any(_capability_hit(t, text) for t in ascii_terms)
    ]
