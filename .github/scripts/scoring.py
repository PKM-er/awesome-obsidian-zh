"""Pure scoring, classification, Chinese-signal and lifecycle decision helpers."""
import math
import re
from datetime import datetime

try:
    import zhconv
except ImportError:
    zhconv = None

SECTION_KEYWORDS = {
    "界面与视图增强": ["光标", "大纲", "视图", "目录", "网格", "悬浮", "侧边", "面板", "toolbar",
                      "outline", "toc", "view", "explorer", "preview", "缩略", "缩图", "minimap"],
    "编辑与格式化": ["编辑", "格式化", "输入法", "标点", "拼音", "分词", "typing", "edit", "format",
                    "pinyin", "思维导图", "mindmap", "mind map", "markmind", "标注", "latex", "公式"],
    "链接与知识管理": ["链接", "知识", "块", "block", "link", "knowledge", "反向链接", "图谱", "graph",
                      "relation", "语义", "标签", "tag", "dataview"],
    "任务与日程管理": ["任务", "日程", "日历", "农历", "节气", "lunar", "calendar", "task", "进度",
                      "progress", "看板", "kanban", "日记", "diary", "memo", "thino", "提醒", "reminder", "计划"],
    "多媒体与附件": ["图片", "图床", "附件", "音频", "视频", "媒体", "emoji", "表情", "image", "upload",
                    "attachment", "audio", "video", "相册", "pdf", "ocr"],
    "AI 辅助": ["ai", "人工智能", "智能", "gpt", "llm", "agent", "rag", "mcp", "claude", "deepseek",
                "对话", "大模型", "模型", "copilot", "提示词", "prompt"],
    "数据同步与集成": ["同步", "云", "webdav", "坚果云", "微信读书", "weread", "知乎", "公众号", "wechat",
                      "豆瓣", "导出", "发布", "导入", "得到", "五彩", "邮件", "消息", "sync", "export",
                      "publish", "import", "douban", "zhihu", "webhook", "rss"],
    "效率与系统": ["翻译", "i18n", "插件管理", "管理器", "自动化", "批量", "文件操作", "文件处理",
                   "窗口", "密码", "加密", "安装", "brat", "字符", "清理", "正则", "快捷", "工具箱", "util"],
    "学术与写作": ["化学", "化学式", "chem", "论文", "排版", "缩进", "段落", "paper", "学术",
                   "参考文献", "citation", "公式"],
    "思维导图与阅读": ["思维", "导图", "脑图", "mind", "播放列表", "阅读", "导航", "playlist", "outline"],
    "娱乐与多媒体": ["象棋", "棋", "xiangqi", "朗读", "语音", "tts", "跟读", "游戏", "game"],
}

CLASSIFY_PRIORITY = [
    "任务与日程管理", "数据同步与集成", "AI 辅助", "编辑与格式化",
    "链接与知识管理", "多媒体与附件", "界面与视图增强",
    "效率与系统", "学术与写作", "思维导图与阅读", "娱乐与多媒体",
]

CN_CITIES = [
    "china", "chinese", "taiwan", "hong kong", "beijing", "shanghai",
    "shenzhen", "guangzhou", "chengdu", "nanjing", "wuhan",
    "中国", "台湾", "香港",
]
CH_TOPICS = {"chinese", "zh", "zh-cn", "chinese-translation", "obsidian-zh"}

KANA_RE = re.compile(r"[぀-ゟ゠-ヿ]")  # hiragana + katakana
CN_MARK_RE = re.compile(r"中文|简体|繁體|繁体|汉语|漢語|汉化|漢化")
CODE_FENCE_RE = re.compile(r"```.*?```", re.S)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
README_CJK_BODY_MIN = 200

CN_SIGNAL_WEIGHTS = {
    "locale": 30,
    "readme_zh": 20,
    "topic": 15,
    "docs_cn": 15,
    "desc_cn": 10,
    "author_cn": 10,
    "location": 10,
    "name_cn": 5,
}

REVIEWED_TAIL_RE = re.compile(
    r"\s*[-–—]\s*this plugin has not been manually reviewed by obsidian staff\.?",
    re.IGNORECASE,
)


def classify_section(name, desc):
    """Best-fit section for a plugin from keyword hits in name+desc."""
    text = f"{name} {desc}".lower()

    def kw_match(kw):
        if kw.isascii() and kw.isalpha() and len(kw) <= 3:
            return bool(re.search(r"(?<![a-z])" + re.escape(kw) + r"(?![a-z])", text))
        return kw in text

    scores = {}
    for section, kws in SECTION_KEYWORDS.items():
        s = sum(1 for kw in kws if kw_match(kw))
        if s:
            scores[section] = s
    if not scores:
        return "其他工具"
    return max(
        scores,
        key=lambda s: (scores[s], -CLASSIFY_PRIORITY.index(s) if s in CLASSIFY_PRIORITY else 0),
    )


def has_cn(s):
    return bool(re.search(r"[一-鿿]", s))


def outside_code(text):
    """README text with fenced blocks and inline code spans removed."""
    if not text:
        return ""
    return INLINE_CODE_RE.sub(" ", CODE_FENCE_RE.sub(" ", text))


def readme_zh_evidence(text):
    """Return matching rule name ('cjk-body' / 'zh-word') or None."""
    if not text or KANA_RE.search(text):
        return None
    if len(re.findall(r"[一-鿿]", text)) >= README_CJK_BODY_MIN:
        return "cjk-body"
    if CN_MARK_RE.search(outside_code(text)):
        return "zh-word"
    return None


def extract_chinese_summary(readme_text, max_len=60):
    """First Chinese sentence in a repo README, trimmed for fallback description."""
    if not readme_text:
        return ""
    for line in readme_text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "|", "!", "[", "```", ">", "-", "*")):
            continue
        if not has_cn(line):
            continue
        line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)
        line = re.sub(r"[`*_#>]", "", line)
        line = re.sub(r"\s+", " ", line).strip()
        if len(re.findall(r"[一-鿿]", line)) >= 5:
            if len(line) > max_len:
                line = line[:max_len].rstrip("，。；：,.;: ") + "…"
            return line
    return ""


def clean_desc(desc, readme_text=None, max_len=60):
    """Normalize an official-list description for the README."""
    if not desc:
        return desc
    text = REVIEWED_TAIL_RE.sub("", desc).strip()
    if zhconv is not None:
        text = zhconv.convert(text, "zh-cn")
    text = text.strip()
    if not has_cn(text):
        summary = extract_chinese_summary(readme_text, max_len=max_len)
        if summary:
            return summary
    return text


def parse_github_time(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def compute_scores(signals, stars=0, downloads=0, release_age_days=None):
    """Return (cn_score, quality_score)."""
    cn = sum(CN_SIGNAL_WEIGHTS.get(s, 0) for s in signals)
    q = 0
    if stars:
        q += min(40, int(math.log2(max(1, stars)) * 4))
    if downloads >= 1000:
        q += 15
    elif downloads >= 200:
        q += 8
    if release_age_days is not None and release_age_days <= 180:
        q += 10
    return cn, q


def collect_signals(plugin, meta, author_loc, has_locale, has_docs, has_readme_zh=False):
    """All Chinese-relevance text signals for a plugin, as a set."""
    name, author = plugin.get("name", ""), plugin.get("author", "")
    signals = set()
    if has_locale:
        signals.add("locale")
    if has_readme_zh:
        signals.add("readme_zh")
    if has_cn(author):
        signals.add("author_cn")
    if any(t.lower() in CH_TOPICS for t in meta.get("topics", [])):
        signals.add("topic")
    if has_cn(meta.get("description", "")) and len(re.findall(r"[一-鿿]", meta.get("description", ""))) > 5:
        signals.add("desc_cn")
    if any(kw in author_loc.lower() for kw in CN_CITIES):
        signals.add("location")
    if has_cn(name):
        signals.add("name_cn")
    if has_docs:
        signals.add("docs_cn")
    return signals


def decide_stale(repo_data, latest_release_published, cutoff):
    """Return stale record dict or None."""
    pushed = parse_github_time(repo_data.get("pushed_at"))
    if pushed and pushed >= cutoff:
        return None
    released = parse_github_time(latest_release_published)
    if released and released >= cutoff:
        return None
    return {
        "last_update": latest_release_published or repo_data.get("pushed_at") or "unknown",
        "stale": True,
    }


def observe_last_activity_days(meta, cutoff):
    """Days since the most recent visible activity (push or latest release)."""
    dates = []
    for key in ("pushed_at", "latest_release"):
        try:
            parsed = parse_github_time(meta.get(key) or "")
        except ValueError:
            parsed = None
        if parsed:
            dates.append(parsed)
    if not dates:
        return None
    return (cutoff - max(dates)).days


def observe_repo_listed(repo, registry_repos):
    """True when the community registry still knows this repo or its owner."""
    key = repo.casefold()
    if key in registry_repos:
        return True
    owner_prefix = key.split("/")[0] + "/"
    return any(r.startswith(owner_prefix) for r in registry_repos)


def decide_missing_repo_action(exists, listed):
    """Decide what happens to a row whose repository cannot be read."""
    if exists is False and not listed:
        return "drop"
    return "keep"


def follow_repo_rename(repo, full_name):
    """Canonical 'owner/name' when GitHub reports that the repository moved."""
    if not full_name or not isinstance(full_name, str) or "/" not in full_name:
        return repo
    if full_name == (repo or ""):
        return repo
    return full_name
