#!/usr/bin/env python3
"""Scan the official Obsidian plugin list for Chinese-relevant plugins.

Modes:
  (default)       fetch official list + cache diff, score candidates, report
                  dormant rows, write GitHub Actions outputs. Review-tier rows
                  are routed to the fixed "新插件观察区" section instead of the
                  theme tables; rows already in that zone are re-checked and
                  returned as promote_rows / drop_repos (no human gate).
  --apply-readme  edit README.md only from the ADD_ROWS / OBSERVE_ROWS /
                  PROMOTE_ROWS / DROP_REPOS env vars,
                  write .github/pr-body.md and the PR title (no git, no network).
                  Also de-duplicates, re-files catch-all entries into their
                  keyword-matched section, scrubs broken descriptions and
                  regenerates the table of contents. Dormant plugins are never
                  removed here; see --freshness-readme.
  --cleanup-readme  one-off pass over README.md: dedupe, re-file 其他工具
                    entries, scrub broken descriptions, regenerate TOC.
  --freshness-readme  one-off pass: append [已归档]/[长期未更新] markers and a
                    '最后更新 YYYY-MM' freshness badge to existing plugin rows
                    from live repo metadata (archived flag + last push/release
                    older than STALE_DAYS). Cached for FRESHNESS_CACHE_DAYS;
                    idempotent and self-correcting.
  --validate      check README.md for duplicate rows and broken/placeholder
                  descriptions; exits non-zero on any issue (CI gate).
  --export        write plugins.json (machine-readable index for agents and
                  the skills/awesome-obsidian-plugins skill) from README.md /
                  OBSERVE.md / curated.json / the freshness cache, refreshing
                  Chinese-support evidence (cached ZH_CACHE_DAYS days).
                  --refresh-zh re-checks every entry instead of reusing cache.
  --skip-stale    skip the dormancy report (dry runs / rate-limit constrained
                  runs). Dormant rows are only reported either way, so this
                  never affects the README.

Improvements over the previous version:
  * quality scoring (stars, release downloads, release recency) in addition
    to text signals, split into "auto" (high confidence) and "review" tiers
  * stale detection uses the latest release date, falling back to pushed_at,
    instead of pushed_at alone
  * dormant plugins are marked `[长期未更新]`, never deleted: a year without a
    commit is weak evidence that a plugin is unwanted
  * cache-only runs no longer create PRs (workflow commits the cache directly)
  * denylist (denylist.json) prevents re-adding rejected plugins
  * review-tier rows wait in the fixed "新插件观察区" section; later scans
    promote them to a theme table or drop them, with no human gate
  * no subprocess git/gh calls; PR creation is delegated to the workflow
  * cache pruned of plugin ids removed from the official list
"""
import base64
import json
import math
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
from datetime import datetime, timedelta, timezone

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

try:
    import zhconv
except ImportError:
    zhconv = None

COMMUNITY_URL = "https://raw.githubusercontent.com/obsidianmd/obsidian-releases/master/community-plugins.json"
CACHE_FILE = ".github/scripts/checked_plugins.json"
DENY_FILE = ".github/scripts/denylist.json"
PR_BODY_FILE = ".github/pr-body.md"
NEEDS_DESC_FILE = ".github/needs-desc.md"
README_PATH = "README.md"
OBSERVE_PATH = "OBSERVE.md"
OBSERVE_DOC_HEADING = "# 新插件观察区"
OBSERVE_README_LINK = "> 新收录的插件候选池已移出首页，见 [OBSERVE.md](OBSERVE.md)。"
FRESHNESS_CACHE_FILE = ".github/scripts/freshness_cache.json"
FRESHNESS_CACHE_DAYS = int(os.environ.get("FRESHNESS_CACHE_DAYS", "7"))
# Serializes the load->modify->save of the freshness cache so concurrent
# freshness checks (ThreadPoolExecutor) cannot clobber each other's writes.
_FRESH_LOCK = threading.Lock()

PLUGIN_SECTION_START = "## 原生中文插件"
PLUGIN_SECTION_END = "## 精选中文主题"
OTHER_TOOLS_SECTION = "### 其他工具"

# Long-tail candidate pool for freshly-discovered plugins whose Chinese
# relevance is clear but whose traction is not yet proven. It lives in its own
# OBSERVE.md file so the README stays a short front page. The old in-README
# heading is still recognized for migration and test fixtures.
OBSERVE_SECTION = "### 新插件观察区"
OBSERVE_SECTION_NAME = "新插件观察区"
# Starts with '>' so find_unmanaged_rows() never reads it as a broken row.
OBSERVE_NOTE = (
    "> 新收录的插件先在此观察；达到活跃标准后自动转入上方的主题表格，"
    "长期没有动静的自动移出。"
)
OBSERVE_EMPTY_NOTE = "_（暂无观察中的插件）_"
OBSERVE_TABLE_SKELETON = "| 插件 | 作者 | 核心功能 |\n| --- | --- | --- |\n"
# Collapsed by default: the zone is a long tail of unproven entries, so it must
# not push the curated tables down. GitHub renders Markdown inside <details> as
# long as a blank line separates the tags from the table.
OBSERVE_DETAILS_OPEN = "<details>"
OBSERVE_DETAILS_CLOSE = "</details>"
OBSERVE_SUMMARY_LABEL = "展开查看观察中的插件"


def observe_summary(count):
    """Collapsed-block summary line; the count says how much is hidden."""
    return f"<summary>{OBSERVE_SUMMARY_LABEL}（{count}）</summary>"


def read_observe_text():
    """Read the standalone candidate file; None means legacy in-README mode."""
    path = OBSERVE_PATH
    if not os.path.isabs(path):
        base = os.path.dirname(os.path.abspath(README_PATH))
        path = os.path.join(base, OBSERVE_PATH)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return f.read()


def write_observe_text(text):
    path = OBSERVE_PATH
    if not os.path.isabs(path):
        base = os.path.dirname(os.path.abspath(README_PATH))
        path = os.path.join(base, OBSERVE_PATH)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def observe_doc_skeleton():
    return OBSERVE_DOC_HEADING + "\n\n" + OBSERVE_NOTE + "\n\n" + OBSERVE_EMPTY_NOTE + "\n"


def normalize_observe_doc(text):
    """Canonicalize the standalone file heading without rewriting its rows."""
    if not text:
        return observe_doc_skeleton()
    if text.startswith(OBSERVE_DOC_HEADING):
        return text if text.endswith("\n") else text + "\n"
    if text.startswith(OBSERVE_SECTION):
        return OBSERVE_DOC_HEADING + text[len(OBSERVE_SECTION):]
    return OBSERVE_DOC_HEADING + "\n\n" + text.lstrip("\n")


def observe_document_rows(text):
    """Parse rows from a standalone OBSERVE.md document."""
    wrapped = PLUGIN_SECTION_START + "\n\n" + normalize_observe_doc(text) + "\n" + PLUGIN_SECTION_END
    rows = parse_plugin_rows_full(wrapped)
    for r in rows:
        r["section"] = OBSERVE_SECTION_NAME
    return rows


def observe_details_header(count):
    return OBSERVE_DETAILS_OPEN + "\n" + observe_summary(count) + "\n\n"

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


def classify_section(name, desc):
    """Best-fit section for a plugin from keyword hits in name+desc.
    Falls back to '其他工具'. Routes both new scans and re-files the
    catch-all section's misplaced entries."""
    text = f"{name} {desc}".lower()

    def kw_match(kw):
        # Short ASCII keywords (ai, rag, mcp, ...) must be whole words so they
        # don't match inside larger words like "Aindent" or "explain".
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


STALE_DAYS = int(os.environ.get("STALE_DAYS", "365"))
HTTP_TIMEOUT = int(os.environ.get("HTTP_TIMEOUT", "30"))
STALE_HTTP_TIMEOUT = int(os.environ.get("STALE_HTTP_TIMEOUT", "10"))
STALE_CHECK_WORKERS = int(os.environ.get("STALE_CHECK_WORKERS", "12"))
MIN_CN_SCORE = int(os.environ.get("MIN_CN_SCORE", "35"))
AUTO_TOTAL_SCORE = int(os.environ.get("AUTO_TOTAL_SCORE", "100"))
MIN_QUALITY_SCORE = int(os.environ.get("MIN_QUALITY_SCORE", "20"))

# Observation-zone thresholds. Promotion moves a row out of the observation
# section into the theme tables; expiry deletes it from the README entirely.
# Every threshold is env-overridable so CI can retune without a code change.
OBSERVE_PROMOTE_STARS = int(os.environ.get("OBSERVE_PROMOTE_STARS", "5"))
OBSERVE_PROMOTE_DOWNLOADS = int(os.environ.get("OBSERVE_PROMOTE_DOWNLOADS", "500"))
OBSERVE_MIN_AGE_DAYS = int(os.environ.get("OBSERVE_MIN_AGE_DAYS", "30"))
OBSERVE_EXPIRE_DAYS = int(os.environ.get("OBSERVE_EXPIRE_DAYS", "120"))
OBSERVE_EXPIRE_MIN_STARS = int(os.environ.get("OBSERVE_EXPIRE_MIN_STARS", "3"))
OBSERVE_EXPIRE_MIN_DOWNLOADS = int(os.environ.get("OBSERVE_EXPIRE_MIN_DOWNLOADS", "200"))
# Expiry also needs the repo to look abandoned. This inactivity window is not
# env-configurable on purpose: the six knobs above are the full tuning surface.
OBSERVE_EXPIRE_INACTIVE_DAYS = 180
MIN_ADMIT_DOWNLOADS = int(os.environ.get("MIN_ADMIT_DOWNLOADS", "50"))

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
API_HEADERS = {"Authorization": f"Bearer {GITHUB_TOKEN}"} if GITHUB_TOKEN else {}

LOCALE_NAME_RE = re.compile(r"^zh[\-]?(cn|tw|hant|hans|hk)?\.")
PLUGIN_ROW_RE = re.compile(
    r"^\| \[([^\]]+)\]\(https://github\.com/([^/|)]+/[^)|\s]+)\)\s*\|\s*`?([^`|]+)`?\s*\|",
    re.M,
)
CN_CITIES = [
    "china", "chinese", "taiwan", "hong kong", "beijing", "shanghai",
    "shenzhen", "guangzhou", "chengdu", "nanjing", "wuhan",
    "中国", "台湾", "香港",
]
CH_TOPICS = {"chinese", "zh", "zh-cn", "chinese-translation", "obsidian-zh"}

# README-based Chinese evidence ("rule F"). Metadata alone is not enough: a
# plugin can be named, described and authored in English while its README is
# written entirely in Chinese (issue 36: Class Timetable, Vault Orrery).
KANA_RE = re.compile(r"[぀-ゟ゠-ヿ]")  # hiragana + katakana
CN_MARK_RE = re.compile(r"中文|简体|繁體|繁体|汉语|漢語|汉化|漢化")
CODE_FENCE_RE = re.compile(r"```.*?```", re.S)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
# A README with this many Han characters is Chinese-authored; below it we
# require an explicit Chinese marker outside code spans (a language link,
# '中文' in prose) so a stray CJK filename cannot admit a plugin.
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


# --------------------------------------------------------------------------
# HTTP helpers
# --------------------------------------------------------------------------

def create_retry_session(retries=3, backoff_factor=0.3, timeout=None):
    if timeout is None:
        timeout = HTTP_TIMEOUT
    session = requests.Session()
    strategy = Retry(
        total=retries,
        connect=retries,
        read=retries,
        backoff_factor=backoff_factor,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET", "OPTIONS"],
    )
    adapter = HTTPAdapter(max_retries=strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


# GitHub API calls that failed for a reason other than a plain 404. A scan
# that hits these must not persist anything: the id of a plugin it never
# actually read would be cached as checked, and its backlog row would
# vanish, which is exactly how the 2026-11-19 rate-limited run wiped the
# needs-desc list.
API_FAILURES = []
def gh_get(url):
    session = create_retry_session(timeout=HTTP_TIMEOUT)
    try:
        r = session.get(url, headers=API_HEADERS, timeout=HTTP_TIMEOUT)
        if r.status_code == 404:
            return None
        r.raise_for_status()
        return r.json()
    except requests.exceptions.RequestException as e:
        # Surface the HTTP status (401 => bad token, 403 => rate limit,
        # None => network) so a broken GH_PAT shows up in logs instead of a
        # silent `{}` freshness cache.
        status = getattr(getattr(e, "response", None), "status_code", None)
        auth = "GITHUB_TOKEN set" if GITHUB_TOKEN else "GITHUB_TOKEN absent (unauthenticated)"
        print(f"WARN: request failed for {url}: {e} [HTTP {status}, {auth}]", file=sys.stderr)
        # Record the failure BEFORE returning: this line used to sit after
        # `return None` in the try body, where it was unreachable, so a scan
        # that lost API calls looked clean and persisted a partial result.
        API_FAILURES.append(url)
        return None


def verify_api_auth(context=""):
    """Abort the run when the GitHub API token cannot be used.

    An unusable token used to degrade every API call into a silent `None`:
    the scan reported zero candidates, the freshness pass rewrote the README
    with no data, and the workflow still finished green for a month. An auth
    problem is deterministic, not transient, so it must fail the run loudly
    instead of degrading. Transient per-repo failures still degrade quietly.
    """
    where = f" ({context})" if context else ""
    if not GITHUB_TOKEN:
        print(
            f"ERROR: GITHUB_TOKEN is not set{where}. The plugin scan needs an "
            "authenticated GitHub API token: export GITHUB_TOKEN=$(gh auth token) "
            "locally, or set the GH_PAT secret for the workflow. Aborting before "
            "any README change.",
            file=sys.stderr,
        )
        sys.exit(1)
    session = create_retry_session(retries=0, timeout=min(HTTP_TIMEOUT, 15))
    try:
        # /rate_limit is free (does not consume the hourly budget) and returns
        # 401 for a rejected token, so it is the cheapest auth probe available.
        r = session.get(
            "https://api.github.com/rate_limit",
            headers=API_HEADERS,
            timeout=min(HTTP_TIMEOUT, 15),
        )
        if r.status_code == 401:
            print(
                f"ERROR: GitHub rejected GITHUB_TOKEN (HTTP 401){where}. The "
                "token is expired, revoked or malformed. Regenerate it and "
                "update the secret that feeds this workflow; until then the scan "
                "would silently find nothing. Aborting before any README change.",
                file=sys.stderr,
            )
            sys.exit(1)
        if r.status_code == 403:
            print(
                f"ERROR: GitHub refused the API request (HTTP 403){where} — "
                "rate limit exhausted or the token lacks access. Aborting before "
                "any README change.",
                file=sys.stderr,
            )
            sys.exit(1)
        r.raise_for_status()
        remaining = r.json().get("resources", {}).get("core", {}).get("remaining")
    except requests.exceptions.RequestException as e:
        print(
            f"ERROR: GitHub API unreachable{where}: {e}. Aborting before any "
            "README change.",
            file=sys.stderr,
        )
        sys.exit(1)
    print(
        f"GitHub API auth OK{where}: {remaining} core requests remaining",
        file=sys.stderr,
    )
    if remaining is not None and remaining < 100:
        print(
            f"ERROR: only {remaining} GitHub API requests left{where}. A scan of",
            file=sys.stderr,
        )
        print(
            "the backlog needs several hundred; running now would mark plugins as",
            file=sys.stderr,
        )
        print(
            "checked without reading them. Wait for the hourly reset. Aborting",
            file=sys.stderr,
        )
        print("before any README change.", file=sys.stderr)
        sys.exit(1)


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def has_cn(s):
    return bool(re.search(r"[一-鿿]", s))


def outside_code(text):
    """README text with fenced blocks and inline code spans removed, so a
    Chinese path inside a code sample is not read as documentation language."""
    if not text:
        return ""
    return INLINE_CODE_RE.sub(" ", CODE_FENCE_RE.sub(" ", text))


def readme_zh_evidence(text):
    """True when the README is Chinese-authored. Returns the matching rule
    name ('cjk-body' / 'zh-word') or None, for use in scan diagnostics."""
    if not text or KANA_RE.search(text):
        return None
    if len(re.findall(r"[一-鿿]", text)) >= README_CJK_BODY_MIN:
        return "cjk-body"
    if CN_MARK_RE.search(outside_code(text)):
        return "zh-word"
    return None


REVIEWED_TAIL_RE = re.compile(
    r"\s*[-–—]\s*this plugin has not been manually reviewed by obsidian staff\.?",
    re.IGNORECASE,
)


def extract_chinese_summary(readme_text, max_len=60):
    """First Chinese sentence in a repo README, trimmed for use as a
    fallback description. Returns '' when there is none."""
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
    """Normalize an official-list description for the README: strip the
    Obsidian review boilerplate, convert Traditional to Simplified Chinese,
    and fall back to a Chinese line from the repo README when the result
    contains no Chinese at all."""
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


def utcnow():
    return datetime.now(timezone.utc)


# --------------------------------------------------------------------------
# README parsing and editing (pure functions, no network)
# --------------------------------------------------------------------------

def plugin_section_bounds(text):
    start = text.find(PLUGIN_SECTION_START)
    if start == -1:
        return None, None
    end = text.find(PLUGIN_SECTION_END, start)
    if end == -1:
        return None, None
    return start, end


def markdown_cells(line):
    stripped = line.strip()
    if not stripped.startswith("|") or not stripped.endswith("|"):
        return []
    return [cell.strip() for cell in stripped.strip("|").split("|")]


def is_table_separator(line):
    cells = markdown_cells(line)
    if not cells:
        return False
    return all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells)


def parse_plugin_rows(readme_text):
    start, end = plugin_section_bounds(readme_text)
    if start is None:
        return []
    section = readme_text[start:end]
    rows = []
    current_section = ""
    for raw in section.splitlines():
        # A '### ' heading may be glued to the previous line (e.g. a note or a
        # table row with no trailing newline). Split it out so section tracking
        # still works; otherwise every row until the next clean heading would be
        # mis-filed under an empty section and dropped by reorganize_sections.
        for line in re.split(r"(?=### )", raw):
            if line.startswith("### "):
                current_section = line[4:].strip()
                continue
            m = PLUGIN_ROW_RE.match(line)
            if not m:
                continue
            rows.append({
                "section": current_section,
                "name": m.group(1).strip(),
                "repo": m.group(2).rstrip("/"),
                "author": m.group(3).strip(),
                "line": line,
            })
    return rows


def parse_current_plugins(readme_text):
    existing = set()
    for m in re.finditer(r"\]\(https://github\.com/([^/]+/[^/)\s]+)\)", readme_text):
        existing.add(m.group(1).rstrip("/").lower())
    return existing


def table_author_sort_key(row):
    cells = markdown_cells(row)
    author = cells[1] if len(cells) > 1 else ""
    plugin = cells[0] if cells else ""
    author = re.sub(r"[`*_~\[\]()]", "", author).strip()
    plugin = re.sub(r"[`*_~\[\]()]", "", plugin).strip()
    return author.casefold(), plugin.casefold(), row.casefold()


def sort_plugin_tables_by_author(text):
    start, end = plugin_section_bounds(text)
    if start is None:
        return text

    before = text[:start]
    section = text[start:end]
    after = text[end:]
    lines = section.splitlines(keepends=True)
    sorted_lines = []
    i = 0

    while i < len(lines):
        if (
            i + 1 < len(lines)
            and markdown_cells(lines[i])
            and is_table_separator(lines[i + 1])
        ):
            header = lines[i]
            separator = lines[i + 1]
            rows = []
            i += 2
            while (
                i < len(lines)
                and markdown_cells(lines[i])
                and not is_table_separator(lines[i])
            ):
                rows.append(lines[i])
                i += 1

            header_cells = markdown_cells(header)
            if len(header_cells) > 1 and header_cells[1] == "作者":
                rows = sorted(rows, key=table_author_sort_key)
            sorted_lines.extend([header, separator, *rows])
            continue

        sorted_lines.append(lines[i])
        i += 1

    return before + "".join(sorted_lines) + after


def append_rows_to_other_tools(text, rows):
    rows = [r for r in rows if r.get("repo")]
    if not rows:
        return text

    start, plugin_end = plugin_section_bounds(text)
    if start is None:
        return text

    section_start = text.find(OTHER_TOOLS_SECTION, start, plugin_end)
    if section_start == -1:
        return text

    next_section = text.find("\n### ", section_start + len(OTHER_TOOLS_SECTION), plugin_end)
    section_end = next_section if next_section != -1 else plugin_end
    block = text[section_start:section_end]

    existing = parse_current_plugins(text)
    new_rows = ""
    for r in sorted(rows, key=lambda row: row["author"].casefold()):
        if r["repo"].lower() in existing:
            continue
        desc = clean_desc_for_readme(r.get("desc", ""), name=r.get("name", "")).replace("|", "\\|")
        new_rows += f'| [{r["name"]}](https://github.com/{r["repo"]}) | `{r["author"]}` | {desc} |\n'
    if not new_rows:
        return text

    matches = list(re.finditer(r"^\| \[.*\n?", block, re.M))
    if matches:
        insert_pos = section_start + matches[-1].end()
        return text[:insert_pos] + new_rows + text[insert_pos:]

    # Empty table: insert directly after the table separator line.
    lines = block.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if is_table_separator(line):
            insert_pos = section_start + sum(len(l) for l in lines[: i + 1])
            return text[:insert_pos] + new_rows + text[insert_pos:]

    # No rows and no separator: the emptied catch-all was left as just its
    # heading and a note (what reorganize_sections leaves behind after the
    # last row is re-filed). Rebuild the table skeleton instead of silently
    # dropping the rows -- the scan has already reported content_changed, so
    # a silent no-op here crashes the workflow's commit step (2026-10-07).
    skeleton = "| 插件 | 作者 | 核心功能 |\n| --- | --- | --- |\n"
    header_end = text.find("\n", section_start)
    if header_end == -1 or header_end + 1 > section_end:
        return text[:section_end] + "\n" + skeleton + new_rows + text[section_end:]
    insert_pos = header_end + 1
    return text[:insert_pos] + "\n" + skeleton + new_rows + text[insert_pos:]


def observe_section_bounds(text):
    """Return (start, end) of the observation zone, or (-1, -1).

    Standalone OBSERVE.md is treated as one zone. Legacy README fixtures keep
    the old in-plugin-section behavior so migration and existing tests work.
    """
    if text.lstrip().startswith(OBSERVE_DOC_HEADING):
        return 0, len(text)
    start, plugin_end = plugin_section_bounds(text)
    if start is None:
        return -1, -1
    section_start = text.find(OBSERVE_SECTION, start, plugin_end)
    if section_start == -1:
        return -1, -1
    next_section = text.find("\n### ", section_start + len(OBSERVE_SECTION), plugin_end)
    section_end = next_section if next_section != -1 else plugin_end
    return section_start, section_end


def parse_observe_rows(text):
    """Rows currently sitting in the observation zone (never theme sections)."""
    if text and text.lstrip().startswith(OBSERVE_DOC_HEADING):
        return observe_document_rows(text)
    return [r for r in parse_plugin_rows_full(text) if r["section"] == OBSERVE_SECTION_NAME]


def append_rows_to_observe(text, rows):
    """Append rows at the end of the observation-zone table.

    The zone is a fixed section, so a missing section or table is rebuilt with
    the canonical skeleton (heading + explanatory quote + table) instead of
    silently dropping the rows: the scan has already reported content_changed,
    and a no-op here would leave the workflow's commit step with nothing new.
    """
    rows = [r for r in rows if r.get("repo")]
    if not rows:
        return text

    standalone = bool(text and text.lstrip().startswith(OBSERVE_DOC_HEADING))
    if not standalone:
        start, plugin_end = plugin_section_bounds(text)
        if start is None:
            return text

    existing = parse_current_plugins(text)
    for r in parse_observe_rows(text):
        existing.add(r["repo"].lower())
    new_rows = ""
    added = 0
    for r in sorted(rows, key=lambda row: row["author"].casefold()):
        if r["repo"].lower() in existing:
            continue
        desc = clean_desc_for_readme(r.get("desc", ""), name=r.get("name", "")).replace("|", "\\|")
        new_rows += f'| [{r["name"]}](https://github.com/{r["repo"]}) | `{r["author"]}` | {desc} |\n'
        added += 1
    if not new_rows:
        return text

    section_start, section_end = observe_section_bounds(text)
    if section_start == -1:
        if standalone:
            return normalize_observe_doc(
                OBSERVE_NOTE + "\n\n" + observe_details_header(added)
                + OBSERVE_TABLE_SKELETON + new_rows + "\n" + OBSERVE_DETAILS_CLOSE
            )
        # No section yet: create it at the end of the plugin section, right
        # before the theme section, so it stays inside the plugin section
        # (TOC + row pipelines cover it) and never buries the curated tables.
        prefix = text[:plugin_end].rstrip("\n") + "\n\n"
        block = (
            OBSERVE_SECTION + "\n\n" + OBSERVE_NOTE + "\n\n"
            + observe_details_header(added) + OBSERVE_TABLE_SKELETON + new_rows
            + "\n" + OBSERVE_DETAILS_CLOSE + "\n\n"
        )
        return prefix + block + text[plugin_end:]

    block = text[section_start:section_end]
    matches = list(re.finditer(r"^\| \[.*\n?", block, re.M))
    if matches:
        insert_pos = section_start + matches[-1].end()
        return text[:insert_pos] + new_rows + text[insert_pos:]

    # Table present but still empty: insert directly after the separator.
    lines = block.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if is_table_separator(line):
            insert_pos = section_start + sum(len(l) for l in lines[: i + 1])
            return text[:insert_pos] + new_rows + text[insert_pos:]

    # No table at all: rewrite the section body canonically, keeping the fixed
    # quote and dropping the empty-state placeholder.
    if standalone:
        return normalize_observe_doc(
            OBSERVE_NOTE + "\n\n" + observe_details_header(added)
            + OBSERVE_TABLE_SKELETON + new_rows + "\n" + OBSERVE_DETAILS_CLOSE
        )
    rebuilt = (
        OBSERVE_SECTION + "\n\n" + OBSERVE_NOTE + "\n\n"
        + observe_details_header(added) + OBSERVE_TABLE_SKELETON + new_rows
        + "\n" + OBSERVE_DETAILS_CLOSE + "\n\n"
    )
    tail = text[section_end:]
    return text[:section_start] + rebuilt + ("" if tail.startswith("\n") else "\n") + tail


def remove_rows_by_repo(text, repos):
    """Delete rows from the observation zone only.

    Matches the repo part of the first cell, case-insensitively. Main-table
    rows are never touched: that is what lets a promoted row leave the zone
    here and be re-added to a theme table later in the same pipeline, while a
    dropped row simply disappears.
    """
    wanted = {r.rstrip("/").lower() for r in (repos or []) if r}
    if not wanted:
        return text
    section_start, section_end = observe_section_bounds(text)
    if section_start == -1:
        return text
    block = text[section_start:section_end]
    kept = []
    removed = 0
    for line in block.splitlines(keepends=True):
        cells = split_row(line)
        if cells and len(cells) >= 3:
            m = PLUGIN_ROW_CELL_RE.match(cells[0])
            if m and m.group(2).rstrip("/").lower() in wanted:
                removed += 1
                continue
        kept.append(line)
    if not removed:
        return text
    kept_text = "".join(kept)
    if not re.search(r"^\| \[", kept_text, re.M):
        # The last row left: collapse the section back to its empty state so the
        # README never keeps an empty table (or an empty <details> block).
        if text.lstrip().startswith(OBSERVE_DOC_HEADING):
            return observe_doc_skeleton()
        rebuilt = (
            OBSERVE_SECTION + "\n\n" + OBSERVE_NOTE + "\n\n"
            + OBSERVE_EMPTY_NOTE + "\n\n"
        )
        tail = text[section_end:]
        return text[:section_start] + rebuilt + ("" if tail.startswith("\n") else "\n") + tail
    return text[:section_start] + kept_text + text[section_end:]


# --------------------------------------------------------------------------
# Row parsing / classification / cleanup helpers (pure, no network)
# --------------------------------------------------------------------------

def split_row(line):
    """Split a markdown table row into cells, honouring escaped '\\|'."""
    s = line.strip()
    if not (s.startswith("|") and s.endswith("|")):
        return None
    s = s[1:-1].replace("\\|", "\x00")
    parts = [p.replace("\x00", "|").strip() for p in s.split("|")]
    return parts


PLUGIN_ROW_CELL_RE = re.compile(
    r"\[([^\]]+)\]\(https://github\.com/([^/|)]+/[^)|\s]+)\)"
)


def parse_plugin_rows_full(readme_text):
    start, end = plugin_section_bounds(readme_text)
    if start is None:
        return []
    section = readme_text[start:end]
    rows = []
    current_section = ""
    for raw in section.splitlines():
        # A '### ' heading may be glued to the previous line (e.g. a note or a
        # table row with no trailing newline). Split it out so section tracking
        # still works; otherwise every row until the next clean heading would be
        # mis-filed under an empty section and dropped by reorganize_sections.
        for line in re.split(r"(?=### )", raw):
            if line.startswith("### "):
                current_section = line[4:].strip()
                continue
            cells = split_row(line)
            if not cells or len(cells) < 3:
                continue
            m = PLUGIN_ROW_CELL_RE.match(cells[0])
            if not m:
                continue
            rows.append({
                "section": current_section,
                "name": m.group(1).strip(),
                "repo": m.group(2).rstrip("/"),
                "author": cells[1].strip().strip("`").strip(),
                "desc": cells[2].strip(),
            })
    return rows


def is_broken_desc(desc):
    """True for placeholder / garbage descriptions that must not ship as-is."""
    if not desc:
        return True
    d = desc.strip()
    if "未分类" in d:
        return True
    if d.startswith("分类"):
        return True
    if re.search(r"install\s+--", d):
        return True
    if "pip install" in d or "npm install" in d or "npm i " in d:
        return True
    if d.endswith("…") or d.endswith("..."):
        return True
    return False


# Hand-verified Chinese descriptions for plugins whose source repo offers no
# usable description (placeholder / truncated / command-only). The automatic
# heuristic cannot recover these, so they are curated here and survive every
# cleanup / scan pass. Keyed by the exact plugin name as shown in the README.
CURATED_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "curated.json")


def _load_curated(path=CURATED_FILE):
    """Load curated Chinese descriptions and pinned sections from curated.json."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        descs = data.get("descriptions") if isinstance(data, dict) else {}
        secs = data.get("sections") if isinstance(data, dict) else {}
        return (
            descs if isinstance(descs, dict) else {},
            secs if isinstance(secs, dict) else {},
        )
    except Exception as exc:
        print(f"warning: could not load {path}: {exc}", file=sys.stderr)
        return {}, {}


CURATED_DESC, CURATED_SECTION = _load_curated()

LLM_DEFAULT_URL = "https://models.github.ai/inference/chat/completions"
LLM_DEFAULT_MODEL = "openai/gpt-4o-mini"


def generate_chinese_desc(name, raw_desc, readme_text=None, max_len=60):
    """Use an OpenAI-compatible chat endpoint (GitHub Models by default) to
    draft a concise Chinese description for plugins that would otherwise park
    in needs-desc.md. Opt-in via ENABLE_LLM_DESC=1; degrades to None on any
    error or validation failure so the scan never breaks."""
    if os.environ.get("ENABLE_LLM_DESC", "").strip().lower() not in ("1", "true", "yes"):
        return None
    api_key = (os.environ.get("LLM_API_KEY") or os.environ.get("GITHUB_TOKEN") or "").strip()
    if not api_key:
        return None
    api_url = (os.environ.get("LLM_API_URL") or LLM_DEFAULT_URL).strip()
    model = (os.environ.get("LLM_MODEL") or LLM_DEFAULT_MODEL).strip()
    timeout = int(os.environ.get("LLM_TIMEOUT", "20"))

    excerpt = (readme_text or "").strip()[:1500]
    user_prompt = (
        f"插件名：{name}\n"
        f"上游简介：{(raw_desc or '').strip()}\n"
        f"README 节选：\n{excerpt}\n\n"
        "请用一句简洁、客观的简体中文概括该 Obsidian 插件的核心用途："
        "不超过 55 字，以句号结尾，不要包含插件名、版本号、安装步骤、Markdown 格式或竖线符号。"
    )
    payload = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": 120,
        "messages": [
            {
                "role": "system",
                "content": "你是 Obsidian 中文插件清单维护者，只输出一句不超过 55 字的简体中文插件简介，不要加任何前缀或解释。",
            },
            {"role": "user", "content": user_prompt},
        ],
    }
    try:
        resp = requests.post(
            api_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json=payload,
            timeout=timeout,
        )
        if resp.status_code != 200:
            print(f"llm-desc: HTTP {resp.status_code} for {name}, falling back to needs-desc", file=sys.stderr)
            return None
        body = resp.json()
        content = (
            body.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )
    except Exception as exc:
        print(f"llm-desc: request failed for {name}: {exc}", file=sys.stderr)
        return None

    text_out = re.sub(r"\s+", " ", (content or "").strip())
    text_out = text_out.strip("\"\'「」『』` ")
    text_out = text_out.replace("|", "、")
    if len(text_out) > max_len:
        text_out = text_out[:max_len].rstrip("，,、；;：: ")
    if description_problem(text_out):
        return None
    return text_out



def clean_desc_for_readme(desc, readme_text=None, max_len=60, name=None):
    """Like clean_desc, but also flags placeholder/garbage text so the README
    never ships '分类: 未分类' or command snippets. Used by both the scan
    apply path and the one-off cleanup pass.
    If `name` matches a curated override, that hand-verified text is used
    verbatim (the automatic heuristic cannot recover these from the source)."""
    if name and name in CURATED_DESC:
        return CURATED_DESC[name].replace("|", "\\|")[:max_len]
    text = clean_desc(desc, readme_text, max_len=max_len)
    if is_broken_desc(text):
        return "[描述待补充]"
    return text


# Freshness markers kept in the description cell so they survive every
# cleanup / re-file pass. Bracket style matches the existing [描述待补充]
# placeholder. Archived outranks stale (a repo can be both).
FRESHNESS_MARKER_RE = re.compile(r"\s*\[(已归档|长期未更新)\]\s*$")
FRESHNESS_DATE_RE = re.compile(r"\s*·\s*最后更新\s*(\d{4}-\d{2})")


def strip_freshness_marker(desc):
    if not desc:
        return desc
    return FRESHNESS_MARKER_RE.sub("", desc).strip()


def _format_update_ym(last_update):
    """Render an ISO GitHub timestamp as YYYY-MM for the freshness badge."""
    if not last_update:
        return ""
    try:
        return parse_github_time(last_update).strftime("%Y-%m")
    except Exception:
        return ""


def strip_freshness_decorations(desc):
    """Strip both the archived/stale marker and the last-update badge so a row
    can be re-decorated from fresh flags. Date is stripped first (it sits behind
    the marker), then the marker; order-independent so re-running stays
    idempotent."""
    if not desc:
        return desc
    desc = FRESHNESS_DATE_RE.sub("", desc)
    desc = FRESHNESS_MARKER_RE.sub("", desc)
    return desc.strip()


DESC_MAX_CHARS = int(os.environ.get("DESC_MAX_CHARS", "80"))
DESC_REMNANT_RE = re.compile(r"安装\s*[:：]|当前版本|第三方插件|设置\s*→|生成后替换")
BRAT_MARK_RE = re.compile(r"\s*\[BRAT\]\s*$")


def description_problem(desc):
    """None when a description cell may ship, else a short reason tag.

    Descriptions have to read in Chinese and stay short. The scan builds them
    from upstream metadata that is often English, a version note or an install
    snippet; both the scan and --validate consult this, so such a cell cannot
    reach the README."""
    text = strip_freshness_decorations(desc or "").strip()
    if not text or text == "[描述待补充]":
        return "placeholder"
    if not has_cn(text):
        return "not-chinese"
    if len(text) > DESC_MAX_CHARS:
        return "too-long"
    if DESC_REMNANT_RE.search(text):
        return "remnant"
    if re.search(r"<(?:/?(?:p|b|div|span|a|h[1-6]|strong|em|summary|img)\b|[a-z]+<|br\s*/\s*$)", text, re.I):
        return "html-residue"
    return None


def append_freshness_marker(desc, flags):
    """Return desc with a single freshness marker appended. Idempotent: any
    prior marker is stripped first, so re-running self-corrects when a repo
    becomes active again."""
    desc = strip_freshness_marker(desc)
    if not desc:
        return desc
    if flags.get("archived"):
        return desc + " [已归档]"
    if flags.get("stale"):
        return desc + " [长期未更新]"
    return desc


def decorate_row_freshness(desc, flags):
    """Decorate a plugin row from fresh flags: an archived/stale marker (when
    applicable) followed by a '最后更新 YYYY-MM' badge (when repo metadata was
    fetched successfully). Idempotent and self-correcting."""
    if not flags.get("ok"):
        # Metadata unavailable (rate limit, network blip). Leave the row exactly
        # as it is: stripping here used to erase every freshness marker in the
        # README the first time the API token went bad.
        return desc
    desc = strip_freshness_decorations(desc)
    if not desc:
        return desc
    if flags.get("archived"):
        desc += " [已归档]"
    elif flags.get("stale"):
        desc += " [长期未更新]"
    if flags.get("ok") and flags.get("last_update"):
        ym = _format_update_ym(flags["last_update"])
        if ym:
            desc += f" · 最后更新 {ym}"
    return desc


def dedupe_plugin_rows(text):
    seen = set()
    out = []
    for line in text.splitlines(keepends=True):
        cells = split_row(line)
        if cells and len(cells) >= 3:
            m = PLUGIN_ROW_CELL_RE.match(cells[0])
            if m:
                repo = m.group(2).rstrip("/").lower()
                if repo in seen:
                    continue
                seen.add(repo)
        out.append(line)
    return "".join(out)


def reorganize_sections(text):
    """Re-file rows that landed in '其他工具' into their keyword-matched
    section (curated map wins, then keyword scoring). Curated-section rows
    are left where they are. Empty non-catch-all sections are dropped; an
    empty catch-all renders a short 'no uncategorized entries' note."""
    start, end = plugin_section_bounds(text)
    if start is None:
        return text
    head = text[:start]
    body = text[start:end]
    after = text[end:]
    first = body.find("\n### ")
    if first == -1:
        return text
    preamble = body[:first]          # "## 原生中文插件" + the %% note
    sections_block = body[first + 1:]
    rows = parse_plugin_rows_full(text)
    for r in rows:
        if r["section"] == "其他工具":
            t = CURATED_SECTION.get(r["name"]) or classify_section(r["name"], r["desc"])
            if t and t != "其他工具":
                r["section"] = t
    headings = [ln[4:].strip() for ln in sections_block.splitlines() if ln.startswith("### ")]
    # A '### ' heading may be glued to the previous line in the source (no
    # trailing newline); the parser still extracts it as a section. Include any
    # such section so its rows are re-filed instead of silently dropped.
    for r in rows:
        if r["section"] and r["section"] not in headings:
            headings.append(r["section"])
    # The observation zone is fixed and renders after every theme section,
    # wherever its heading happens to sit in the file.
    if OBSERVE_SECTION_NAME in headings and not (text and text.lstrip().startswith(OBSERVE_DOC_HEADING)):
        headings.remove(OBSERVE_SECTION_NAME)
        headings.append(OBSERVE_SECTION_NAME)
    grouped = {h: [] for h in headings}
    for r in rows:
        grouped.setdefault(r["section"], []).append(r)
    out = []
    for h in headings:
        items = grouped.get(h, [])
        if h == OBSERVE_SECTION_NAME:
            # Fixed section: its rows are never re-filed into a theme section
            # and the section survives even when empty, so the zone stays in
            # the README (and TOC) as the standing "under observation" marker.
            # The table lives inside a collapsed <details> block: the zone is a
            # long tail of unproven entries and must not bury the curated
            # tables. The block is only opened when there is something to show.
            out.append(f"### {h}\n\n")
            out.append(OBSERVE_NOTE + "\n\n")
            if not items:
                out.append(OBSERVE_EMPTY_NOTE + "\n\n")
                continue
            out.append(observe_details_header(len(items)))
            out.append("| 插件 | 作者 | 核心功能 |\n")
            out.append("| --- | --- | --- |\n")
            for r in sorted(items, key=lambda x: (x["author"].casefold(), x["name"].casefold())):
                desc = r["desc"].replace("|", "\\|")
                out.append(
                    f'| [{r["name"]}](https://github.com/{r["repo"]}) | `{r["author"]}` | {desc} |\n'
                )
            out.append("\n")
            out.append(OBSERVE_DETAILS_CLOSE + "\n\n")
            continue
        if not items:
            if h == "其他工具":
                out.append(f"### {h}\n\n")
                out.append("_（暂无未分类条目）_\n\n")
            continue
        out.append(f"### {h}\n\n")
        out.append("| 插件 | 作者 | 核心功能 |\n")
        out.append("| --- | --- | --- |\n")
        for r in sorted(items, key=lambda x: (x["author"].casefold(), x["name"].casefold())):
            desc = r["desc"].replace("|", "\\|")
            out.append(
                f'| [{r["name"]}](https://github.com/{r["repo"]}) | `{r["author"]}` | {desc} |\n'
            )
        out.append("\n")
    # Guarantee a newline between the (un-rebuilt) preamble and the first
    # rebuilt '### ' heading; otherwise a line that ends without one (e.g. a
    # '%%' note) gets glued to the heading and the parse round-trips it back
    # into the bad state.
    if not preamble.endswith("\n"):
        preamble += "\n"
    return head + preamble + "".join(out) + after


def clean_all_descriptions(text):
    out = []
    for line in text.splitlines(keepends=True):
        cells = split_row(line)
        if cells and len(cells) >= 3:
            m = PLUGIN_ROW_CELL_RE.match(cells[0])
            cur = cells[2].strip()
            if m:
                name, repo = m.group(1), m.group(2)
                author = cells[1].strip().strip("`")
                curated = CURATED_DESC.get(name)
                if is_broken_desc(cur) or cur == "[描述待补充]":
                    desc = curated if curated is not None else "[描述待补充]"
                    out.append(
                        f'| [{name}](https://github.com/{repo}) | `{author}` | {desc} |\n'
                    )
                    continue
                # A curated description also overrides an upstream English one, so the
                # list stays Chinese even after a scan re-renders the row.
                if curated is not None:
                    base = strip_freshness_decorations(cur)
                    if base != curated:
                        suffix = cur[len(base):] if cur.startswith(base) else ""
                        out.append(
                            f'| [{name}](https://github.com/{repo}) | `{author}` | {curated}{suffix} |\n'
                        )
                        continue
        out.append(line)
    return "".join(out)


def make_anchor(heading):
    a = heading.strip().lower()
    a = re.sub(r"[^\w一-鿿\- ]", "", a)
    return a.replace(" ", "-")


def generate_toc(text):
    lines = []
    for line in text.splitlines():
        if line.startswith("## ") and not line.startswith("### "):
            h = line[3:].strip()
            if h == "目录":
                continue
            lines.append(f"- [{h}](#{make_anchor(h)})")
        elif line.startswith("### "):
            h = line[4:].strip()
            lines.append(f"  - [{h}](#{make_anchor(h)})")
    return "## 目录\n\n" + "\n".join(lines) + "\n"


def apply_toc(text):
    toc = generate_toc(text)
    block = "<!-- TOC:START -->\n" + toc + "<!-- TOC:END -->"
    if "<!-- TOC:START -->" in text:
        s = text.index("<!-- TOC:START -->")
        e = text.index("<!-- TOC:END -->") + len("<!-- TOC:END -->")
        after = text[e:].lstrip("\n")
        return text[:s] + block + "\n\n" + after
    idx = text.find("## 简介")
    if idx == -1:
        return block + "\n\n" + text.lstrip("\n")
    before = text[:idx].rstrip("\n")
    after = text[idx:].lstrip("\n")
    return before + "\n\n" + block + "\n\n" + after


def find_unmanaged_rows(readme_text):
    """Plugin rows whose first cell is not a github.com plugin link.

    Every pipeline stage (cleanup, sort, freshness, stale removal) keys off
    PLUGIN_ROW_RE, so such a row is invisible to all of them and is silently
    deleted by the next cleanup pass. A row can only reach the README through
    a hand-written PR, so catching it in --validate is the last gate before a
    merged entry evaporates within 48 hours.
    """
    start, end = plugin_section_bounds(readme_text)
    if start is None:
        return []
    section = readme_text[start:end]
    offenders = []
    for raw in section.splitlines():
        for line in re.split(r"(?=### )", raw):
            cells = split_row(line)
            if not cells or len(cells) < 3:
                continue
            first = cells[0].strip()
            # Skip the header/separator rows of each table.
            if not first.startswith("["):
                continue
            if PLUGIN_ROW_CELL_RE.match(first):
                continue
            name = first.strip("[]").split("](")[0].strip()
            offenders.append(name or first)
    return offenders


def find_unmanaged_observe_rows(text):
    if not text or not text.lstrip().startswith(OBSERVE_DOC_HEADING):
        return []
    offenders = []
    for line in normalize_observe_doc(text).splitlines():
        cells = split_row(line)
        if not cells or len(cells) < 3:
            continue
        first = cells[0].strip()
        if not first.startswith("["):
            continue
        if PLUGIN_ROW_CELL_RE.match(first):
            continue
        name = first.strip("[]").split("](")[0].strip()
        offenders.append(name or first)
    return offenders


def validate_observe(text):
    issues = []
    if not text:
        return issues
    rows = observe_document_rows(text)
    seen = {}
    for r in rows:
        repo = r["repo"].lower()
        seen[repo] = seen.get(repo, 0) + 1
    dups = [repo for repo, c in seen.items() if c > 1]
    if dups:
        issues.append("duplicate observe repos: " + ", ".join(dups))
    for r in rows:
        problem = description_problem(r["desc"])
        if problem == "placeholder" or is_broken_desc(r["desc"]):
            issues.append(f"broken/placeholder observe description: {r['name']} ({r['repo']})")
        elif problem:
            issues.append(
                f"observe description {problem}: {r['name']} ({r['repo']}) "
                f"({strip_freshness_decorations(r['desc'])[:30]})"
            )
    unmanaged = find_unmanaged_observe_rows(text)
    if unmanaged:
        issues.append(
            "observe rows not matching the github.com/user/repo format: "
            + ", ".join(unmanaged)
        )
    return issues


def validate_documents(readme_text, observe_text=None):
    issues = validate_readme(readme_text)
    if observe_text is None:
        observe_text = read_observe_text()
    issues.extend(validate_observe(observe_text))
    if observe_text:
        readme_repos = {r["repo"].lower() for r in parse_plugin_rows_full(readme_text)}
        observe_repos = {r["repo"].lower() for r in observe_document_rows(observe_text)}
        cross = sorted(readme_repos & observe_repos)
        if cross:
            issues.append("repos duplicated across README.md and OBSERVE.md: " + ", ".join(cross))
    return issues


def ensure_observe_link(readme_text):
    """Replace a legacy embedded zone with a short link to OBSERVE.md."""
    start, end = observe_section_bounds(readme_text)
    if start != -1:
        before = readme_text[:start].rstrip("\n")
        after = readme_text[end:].lstrip("\n")
        readme_text = before + "\n\n" + OBSERVE_README_LINK + "\n\n" + after
    elif OBSERVE_README_LINK not in readme_text:
        ps, pe = plugin_section_bounds(readme_text)
        if ps != -1:
            readme_text = (
                readme_text[:pe].rstrip("\n") + "\n\n"
                + OBSERVE_README_LINK + "\n\n" + readme_text[pe:].lstrip("\n")
            )
    return readme_text


def clean_observe_document(text):
    text = dedupe_plugin_rows(text)
    text = clean_all_descriptions(text)
    wrapped = sort_plugin_tables_by_author(
        PLUGIN_SECTION_START + "\n\n" + normalize_observe_doc(text) + "\n" + PLUGIN_SECTION_END
    )
    start, end = plugin_section_bounds(wrapped)
    section = wrapped[start:end]
    # Drop the synthetic plugin-section wrapper used only for the shared sorter;
    # the standalone document must not gain a second H1 or a permanent H2.
    section = section[len(PLUGIN_SECTION_START):].lstrip("\n")
    return normalize_observe_doc(section.rstrip() + "\n")


def validate_readme(text):
    issues = []
    rows = parse_plugin_rows_full(text)
    seen = {}
    for r in rows:
        repo = r["repo"].lower()
        seen[repo] = seen.get(repo, 0) + 1
    dups = [repo for repo, c in seen.items() if c > 1]
    if dups:
        issues.append("duplicate plugin repos: " + ", ".join(dups))
    for r in rows:
        problem = description_problem(r["desc"])
        if problem == "placeholder" or is_broken_desc(r["desc"]):
            issues.append(f"broken/placeholder description: {r['name']} ({r['repo']})")
        elif problem:
            issues.append(
                f"description {problem}: {r['name']} ({r['repo']}) "
                f"({strip_freshness_decorations(r['desc'])[:30]})"
            )
    unmanaged = find_unmanaged_rows(text)
    if unmanaged:
        issues.append(
            "rows not matching the github.com/user/repo format (the cleanup "
            "pass would delete these): " + ", ".join(unmanaged)
        )
    return issues


def cleanup_readme():
    with open(README_PATH, encoding="utf-8") as f:
        text = f.read()
    text = dedupe_plugin_rows(text)
    text = reorganize_sections(text)
    text = clean_all_descriptions(text)
    text = apply_toc(text)
    text = ensure_observe_link(text)
    text = sort_plugin_tables_by_author(text)
    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(text)
    observe_text = read_observe_text()
    if observe_text is not None:
        write_observe_text(clean_observe_document(observe_text))


# --------------------------------------------------------------------------
# GitHub repo metadata (network)
# --------------------------------------------------------------------------

def has_locale_file(repo):
    """Check common locale dirs for a zh* file; 1-3 API calls."""
    root = gh_get(f"https://api.github.com/repos/{repo}/contents/")
    if not isinstance(root, list):
        return False
    dirs = {item["name"] for item in root if item["type"] == "dir"}
    candidates = {"lang", "locale", "i18n", "l10n", "translations", "src"} & dirs
    for d in sorted(candidates):
        sub = gh_get(f"https://api.github.com/repos/{repo}/contents/{d}")
        if not isinstance(sub, list):
            continue
        names = [item["name"].lower() for item in sub]
        if d == "src":
            for sd in {i["name"] for i in sub if i["type"] == "dir"} & {"lang", "locale", "i18n", "l10n", "translations"}:
                sub2 = gh_get(f"https://api.github.com/repos/{repo}/contents/src/{sd}")
                if isinstance(sub2, list):
                    names.extend(item["name"].lower() for item in sub2)
        if any(LOCALE_NAME_RE.match(n) for n in names):
            return True
    return False


def fetch_readme_text(repo):
    """Decoded README.md text for a repo, or None (no README / error)."""
    r = gh_get(f"https://api.github.com/repos/{repo}/contents/README.md")
    if isinstance(r, dict) and r.get("content"):
        try:
            return base64.b64decode(r["content"]).decode("utf-8", errors="ignore")
        except Exception:
            return None
    return None


def has_chinese_docs(repo):
    text = fetch_readme_text(repo)
    return bool(text and has_cn(text))


def repo_meta(repo):
    data = gh_get(f"https://api.github.com/repos/{repo}")
    if not data:
        return {}
    return {
        "topics": data.get("topics", []),
        "description": data.get("description", "") or "",
        "stars": data.get("stargazers_count", 0) or 0,
        "pushed_at": data.get("pushed_at", ""),
        "created_at": data.get("created_at", "") or "",
        "full_name": data.get("full_name", repo),
        "html_url": data.get("html_url", f"https://github.com/{repo}"),
    }

def repo_exists(repo):
    """True / False / None. False only when GitHub says the repo is gone.

    `repo_meta` collapses every failure into `{}`, so it cannot tell a deleted
    repository (HTTP 404/410) from a rate limit. This probe is only paid for
    rows whose metadata came back empty, and it reports 'unknown' (None) for
    anything but a definitive 200 or 404/410.
    """
    session = create_retry_session(timeout=HTTP_TIMEOUT)
    try:
        r = session.get(
            f"https://api.github.com/repos/{repo}", headers=API_HEADERS, timeout=HTTP_TIMEOUT
        )
    except requests.exceptions.RequestException:
        return None
    if r.status_code == 200:
        return True
    if r.status_code in (404, 410):
        return False
    return None



def author_location(author):
    data = gh_get(f"https://api.github.com/users/{author}")
    if not data:
        return ""
    return data.get("location", "") or ""


def repo_releases(repo):
    """Return (latest release published_at, total downloads)."""
    data = gh_get(f"https://api.github.com/repos/{repo}/releases?per_page=5")
    if not isinstance(data, list):
        return None, 0
    downloads = sum(a.get("download_count", 0) for r in data for a in r.get("assets", []))
    published = data[0].get("published_at") if data else None
    return published, downloads


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------

def compute_scores(signals, stars=0, downloads=0, release_age_days=None):
    """Return (cn_score, quality_score). cn_score = text signals, quality
    = stars/downloads/recency. High cn_score means clearly Chinese-related;
    high quality score means a real audience."""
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


def classify_tier(cn, q, first_run):
    """None = reject, 'auto' = high confidence, 'review' = needs a human."""
    if cn < MIN_CN_SCORE:
        return None
    if not first_run and (cn + q) >= AUTO_TOTAL_SCORE and q >= MIN_QUALITY_SCORE:
        return "auto"
    return "review"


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


# --------------------------------------------------------------------------
# Stale detection
# --------------------------------------------------------------------------

def decide_stale(repo_data, latest_release_published, cutoff):
    """Return stale record dict or None. A plugin is stale only if both its
    pushed_at and its latest release predate the cutoff (release activity
    rescues repos whose default branch just happens to be quiet)."""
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


def stale_plugin_row(row, cutoff):
    meta = repo_meta(row["repo"])
    if not meta:
        print(f"WARN: cannot read repo metadata for {row['repo']}", file=sys.stderr)
        return None
    decision = decide_stale(meta, None, cutoff)
    if decision is None:
        return None
    released, _ = repo_releases(row["repo"])
    decision = decide_stale(meta, released, cutoff)
    if decision is None:
        return None
    return {
        "name": row["name"],
        "repo": row["repo"],
        "full_name": meta["full_name"],
        "author": row["author"],
        "section": row["section"],
        "last_update": decision["last_update"],
        "html_url": meta["html_url"],
    }


def find_stale_plugins(readme_text):
    """Report dormant rows for visibility only.

    The result is passed through as scan output and printed in the run log; it
    is never applied to the README. Dormancy is surfaced by the `[长期未更新]`
    marker that --freshness-readme writes in place, which self-corrects when a
    dormant repository starts shipping again.
    """
    cutoff = utcnow() - timedelta(days=STALE_DAYS)
    rows = parse_plugin_rows(readme_text)
    if not rows:
        return []
    workers = max(1, min(STALE_CHECK_WORKERS, len(rows)))
    stale = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(stale_plugin_row, row, cutoff): row for row in rows}
        for future in as_completed(futures):
            try:
                stale_row = future.result()
            except Exception as e:
                print(f"WARN: stale check failed: {e}", file=sys.stderr)
                continue
            if stale_row:
                stale.append(stale_row)
    return stale


# --------------------------------------------------------------------------
# Observation zone (promote / keep / drop)
# --------------------------------------------------------------------------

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


def decide_observe_action(meta, downloads, cutoff):
    """Decide what happens to a row that already sits in the observation zone.

    Returns 'promote' (move it to the theme tables), 'drop' (delete the row) or
    'keep'. Pure on purpose -- no clock, no network -- so every boundary is
    unit-testable from fixed metadata, a download count and a cutoff.

    Incomplete metadata always degrades to 'keep': a rate-limited or failed
    API call must never delete a row from the README.
    """
    if not meta:
        return "keep"
    try:
        created = parse_github_time(meta.get("created_at") or "")
    except ValueError:
        created = None
    if not created:
        return "keep"
    age_days = (cutoff - created).days
    stars = int(meta.get("stars") or 0)
    downloads = int(downloads or 0)

    if age_days >= OBSERVE_MIN_AGE_DAYS and (
        stars >= OBSERVE_PROMOTE_STARS or downloads >= OBSERVE_PROMOTE_DOWNLOADS
    ):
        return "promote"

    if age_days >= OBSERVE_EXPIRE_DAYS:
        inactive = observe_last_activity_days(meta, cutoff)
        if (
            stars < OBSERVE_EXPIRE_MIN_STARS
            and downloads < OBSERVE_EXPIRE_MIN_DOWNLOADS
            and inactive is not None
            and inactive > OBSERVE_EXPIRE_INACTIVE_DAYS
        ):
            return "drop"
    return "keep"


def observe_repo_listed(repo, registry_repos):
    """True when the community registry still knows this repo or its owner.

    The owner check is deliberate: a plugin whose README link carries a typo or
    an old name (Thinkers-TomaToDo vs Thinker-TomaToDo) 404s while the plugin
    itself is alive in the registry, so the owner still publishing is enough
    reason never to delete the row automatically.
    """
    key = repo.casefold()
    if key in registry_repos:
        return True
    owner_prefix = key.split("/")[0] + "/"
    return any(r.startswith(owner_prefix) for r in registry_repos)


def decide_missing_repo_action(exists, listed):
    """Decide what happens to a row whose repository cannot be read.

    Deletion needs both halves of the evidence: GitHub says the repository is
    gone (exists is False) AND the community registry no longer lists the
    plugin or its owner. Unknown existence (None) or a listed plugin keeps the
    row -- a failed API call must never delete anything.
    """
    if exists is False and not listed:
        return "drop"
    return "keep"


def evaluate_observe_zone(rows, registry_repos=None):
    """Classify the rows already in the observation zone (network-bound).

    Returns (promote_rows, drop_repos). A row whose metadata cannot be read is
    left alone, and a promoted row's description is handed on undecorated so
    the freshness pass can re-decorate it in its new table.

    `registry_repos` is the set of casefolded `owner/name` strings from the
    official community list. Supplying it enables the only deletion path for a
    repository that GitHub no longer serves; callers that omit it delete
    nothing.
    """
    if not rows:
        return [], []
    cutoff = utcnow()
    promote_rows, drop_repos = [], []
    for row in rows:
        try:
            meta = repo_meta(row["repo"])
            if not meta:
                if registry_repos is not None and decide_missing_repo_action(
                    repo_exists(row["repo"]),
                    observe_repo_listed(row["repo"], registry_repos),
                ) == "drop":
                    print(
                        f"observe: dropping {row['repo']} -- repository is gone and the "
                        "community registry no longer lists it",
                        file=sys.stderr,
                    )
                    drop_repos.append(row["repo"])
                continue
            published, downloads = repo_releases(row["repo"])
            decision = decide_observe_action(
                {**meta, "latest_release": published}, downloads, cutoff
            )
        except Exception as e:
            print(f"WARN: observe check failed for {row['repo']}: {e}", file=sys.stderr)
            continue
        if decision == "promote":
            promote_rows.append({
                "name": row["name"],
                "repo": row["repo"],
                "author": row["author"],
                "desc": strip_freshness_decorations(row["desc"]),
                "tier": "auto",
                "promoted": True,
            })
        elif decision == "drop":
            drop_repos.append(row["repo"])
    return promote_rows, drop_repos


def load_freshness_cache():
    try:
        with open(FRESHNESS_CACHE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_freshness_cache(cache):
    try:
        with open(FRESHNESS_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
    except OSError as e:
        print(f"WARN: cannot write freshness cache: {e}", file=sys.stderr)


def follow_repo_rename(repo, full_name):
    """Canonical 'owner/name' when GitHub reports that the repository moved.

    `repo_meta` follows GitHub's 301, so a row whose URL still carries the old
    owner is detectable. Returns `repo` unchanged when the answer is missing or
    identical. A case-only difference IS a difference: GitHub keeps serving the
    lowercase URL today, but the canonical spelling is what the owner actually
    uses, and a URL that differs from it by case alone is one more thing to
    repair by hand when the owner later renames the account."""
    if not full_name or not isinstance(full_name, str) or "/" not in full_name:
        return repo
    if full_name == (repo or ""):
        return repo
    return full_name


def get_repo_freshness(repo, cutoff=None):
    """Return {'archived': bool, 'stale': bool, 'last_update': str, 'ok': bool}.

    Cached for FRESHNESS_CACHE_DAYS. Network / rate-limit failures degrade to
    neutral flags (no marker) so a scan or cleanup never crashes the CI.
    Successful results are persisted under a lock so concurrent checks cannot
    clobber each other; failed checks are NOT cached so they are retried on the
    next run instead of being frozen as "neutral" for a week."""
    repo = repo.rstrip("/")
    if cutoff is None:
        cutoff = utcnow() - timedelta(days=STALE_DAYS)
    with _FRESH_LOCK:
        cache = load_freshness_cache()
        cached = cache.get(repo)
        # Entries written before `full_name` was cached cannot reveal a rename,
        # so they count as a miss: one refetch fills the field in.
        if cached and cached.get("checked_at") and "full_name" in cached:
            try:
                age = (utcnow() - parse_github_time(cached["checked_at"])).days
            except Exception:
                age = 999
            if age <= FRESHNESS_CACHE_DAYS:
                return {k: cached.get(k, False)
                        for k in ("archived", "stale", "last_update", "ok", "full_name")}
    meta = repo_meta(repo)
    if not meta:
        flags = {"archived": False, "stale": False, "last_update": "", "ok": False,
                 "full_name": ""}
    else:
        published, _ = repo_releases(repo)
        flags = {
            "archived": bool(meta.get("archived")),
            "stale": bool(decide_stale(meta, published, cutoff)),
            "last_update": published or meta.get("pushed_at", ""),
            "ok": True,
            # GitHub follows the 301 of a renamed/transferred repo, so this is
            # the only place the canonical name shows up.
            "full_name": meta.get("full_name", repo),
        }
    flags["checked_at"] = utcnow().isoformat()
    if flags["ok"]:
        with _FRESH_LOCK:
            cache = load_freshness_cache()
            cache[repo] = flags
            save_freshness_cache(cache)
    return flags


def freshness_readme():
    """One-off pass over plugin rows: append [已归档] / [长期未更新] markers
    from live repo metadata. Idempotent and self-correcting. Theme rows live
    outside the plugin section and are left untouched."""
    with open(README_PATH, encoding="utf-8") as f:
        text = f.read()
    observe_text = read_observe_text()
    if observe_text is None:
        observe_text = ""
    rows = parse_plugin_rows_full(text) + observe_document_rows(observe_text)
    if not rows:
        return
    verify_api_auth("freshness")
    cutoff = utcnow() - timedelta(days=STALE_DAYS)
    repos = {r["repo"] for r in rows}
    # Canonical names already present in the table. A rename that lands on one
    # of these would duplicate a row, and validate_readme rejects that, so such
    # a row is reported and left as it is.
    seen = {r["repo"].rstrip("/").casefold() for r in rows}
    flags_by_repo = {}
    workers = max(1, min(STALE_CHECK_WORKERS, len(repos)))
    with ThreadPoolExecutor(max_workers=workers) as executor:
        fut = {executor.submit(get_repo_freshness, repo, cutoff): repo for repo in repos}
        for future in as_completed(fut):
            repo = fut[future]
            try:
                flags_by_repo[repo] = future.result()
            except Exception as e:
                print(f"WARN: freshness check failed for {repo}: {e}", file=sys.stderr)
                flags_by_repo[repo] = {"archived": False, "stale": False, "last_update": "", "ok": False}
    ok_count = sum(1 for f in flags_by_repo.values() if f.get("ok"))
    if flags_by_repo and ok_count == 0:
        print(
            f"ERROR: freshness check completed with 0 successful GitHub API "
            f"calls for {len(flags_by_repo)} repos. Refusing to rewrite the "
            "README from a total metadata failure — see the auth errors above.",
            file=sys.stderr,
        )
        sys.exit(1)
    start, end = plugin_section_bounds(text)
    head = text[:start]
    body = text[start:end]
    after = text[end:]
    out = []
    for line in body.splitlines(keepends=True):
        cells = split_row(line)
        if cells and len(cells) >= 3:
            m = PLUGIN_ROW_CELL_RE.match(cells[0])
            if m and m.group(2).rstrip("/") in flags_by_repo:
                repo = m.group(2).rstrip("/")
                name = m.group(1).strip()
                author = cells[1].strip()
                flags = flags_by_repo[repo]
                moved = follow_repo_rename(repo, flags.get("full_name"))
                if moved != repo:
                    target = moved.rstrip("/").casefold()
                    if target != repo.casefold() and target in seen:
                        print(
                            f"rename conflict: {repo} -> {moved} (row already "
                            "present, left as is)",
                            file=sys.stderr,
                        )
                    else:
                        # GitHub still 301s the old URL, but the row then points
                        # at an owner that may be deleted, and a 404 row is
                        # dropped by the observation sweep. Follow the move.
                        print(f"followed rename: {repo} -> {moved}", file=sys.stderr)
                        repo = moved
                        author = f"`{moved.split('/')[0]}`"
                        seen.add(target)
                desc = decorate_row_freshness(cells[2].strip(), flags).replace("|", "\\|")
                line = f'| [{name}](https://github.com/{repo}) | {author} | {desc} |\n'
        out.append(line)
    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(head + "".join(out) + after)
    if observe_text:
        wrapped = (PLUGIN_SECTION_START + "\n\n" + normalize_observe_doc(observe_text)
                   + "\n" + PLUGIN_SECTION_END)
        ws, we = plugin_section_bounds(wrapped)
        observe_section = wrapped[ws:we][len(PLUGIN_SECTION_START):].lstrip("\n")
        observe_out = []
        for line in observe_section.splitlines(keepends=True):
            cells = split_row(line)
            if cells and len(cells) >= 3:
                m = PLUGIN_ROW_CELL_RE.match(cells[0])
                if m and m.group(2).rstrip("/") in flags_by_repo:
                    repo = m.group(2).rstrip("/")
                    name = m.group(1).strip()
                    author = cells[1].strip()
                    flags = flags_by_repo[repo]
                    moved = follow_repo_rename(repo, flags.get("full_name"))
                    if moved != repo:
                        target = moved.rstrip("/").casefold()
                        if target != repo.casefold() and target in seen:
                            print(
                                f"observe rename conflict: {repo} -> {moved} "
                                "(row already present, left as is)",
                                file=sys.stderr,
                            )
                        else:
                            print(f"observe followed rename: {repo} -> {moved}", file=sys.stderr)
                            repo = moved
                            author = f"`{moved.split('/')[0]}`"
                            seen.add(target)
                    desc = decorate_row_freshness(cells[2].strip(), flags).replace("|", "\\|")
                    line = f'| [{name}](https://github.com/{repo}) | {author} | {desc} |\n'
            observe_out.append(line)
        # The synthetic wrapper adds one newline on top of the document's own;
        # keep the file in the shape clean_observe_document() produces, or the
        # daily recheck reports OBSERVE cleanup drift forever.
        observe_text = normalize_observe_doc("".join(observe_out).rstrip() + "\n")
        write_observe_text(observe_text)


# --------------------------------------------------------------------------
# Cache and denylist
# --------------------------------------------------------------------------

def load_checked():
    try:
        with open(CACHE_FILE, encoding="utf-8") as f:
            return set(json.load(f))
    except (OSError, ValueError):
        return set()


def save_checked(ids):
    os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(ids), f, ensure_ascii=False)


def load_denylist():
    try:
        with open(DENY_FILE, encoding="utf-8") as f:
            return {r.strip().lower() for r in json.load(f) if isinstance(r, str)}
    except (OSError, ValueError):
        return set()


# --------------------------------------------------------------------------
# Outputs
# --------------------------------------------------------------------------

def write_needs_desc_report(needs_desc):
    # Candidates whose upstream description cannot be rewritten into a
    # qualifying Chinese one-liner are parked instead of admitted, so they never
    # reach the README. The run summary page lists them, but that page is
    # ephemeral; persist the same list in a tracked file so the backlog stays
    # visible between scans and can be worked through a few rows at a time.
    lines = [
        "# 待人工描述的新插件",
        "",
        "机器人每两天扫一遍 Obsidian 官方插件市场。中文相关性达标、但上游描述无法自动",
        "改写为合格中文简介（不超过 80 字、纯中文、不含安装说明等残渣）的插件会停在",
        "这里：它们不进入 README，直到有人补一句描述。",
        "",
        "补法：在 `.github/scripts/curated.json` 的 `descriptions` 里加一行",
        '`"<插件名>": "<一句话中文描述>",`，合入后下一轮扫描会自动把它放进',
        "「新插件观察区」。",
        "",
        f"最后更新：{utcnow().strftime('%Y-%m-%d %H:%M UTC')} · 积压 {len(needs_desc)} 条",
        "",
    ]
    if needs_desc:
        lines += [
            "| # | 插件 | 仓库 | 作者 | 自动清洗结果 | 上游描述片段 |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for i, r in enumerate(needs_desc, 1):
            # Rows come from the scan, but keep the writer tolerant so partial
            # dicts (tests, future callers) cannot break the report.
            repo = r.get("repo") or ""
            raw_desc = (r.get("raw") or "").replace("|", "\\|").replace("\n", " ")
            cell = f"[{repo}](https://github.com/{repo})" if repo else ""
            lines.append(
                f"| {i} | {r.get('name', '')} | {cell} "
                f"| {r.get('author', '')} | {r.get('problem', '')} | {raw_desc} |"
            )
    else:
        lines.append("当前没有积压。")
    lines.append("")
    needs_desc_path = NEEDS_DESC_FILE
    readme_dir = os.path.dirname(os.path.abspath(README_PATH))
    if not os.path.isabs(needs_desc_path) and readme_dir != os.getcwd():
        needs_desc_path = os.path.join(readme_dir, ".github", "needs-desc.md")
    os.makedirs(os.path.dirname(os.path.abspath(needs_desc_path)), exist_ok=True)
    with open(needs_desc_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def write_scan_output(add_rows, dormant_rows, cache_changed, first_run, has_review,
                      observe_rows=None, promote_rows=None, drop_repos=None,
                      needs_desc=None, near_miss=None):
    # Dormant plugins no longer count as a content change: they are marked in
    # place by --freshness-readme and stay in the README, so there is nothing
    # for --apply-readme to commit.
    observe_rows = observe_rows or []
    promote_rows = promote_rows or []
    drop_repos = drop_repos or []
    needs_desc = needs_desc or []
    near_miss = near_miss or []
    # "review needed" now means "rows entered the observation zone". Nothing
    # gates the commit on it any more, but the key is still consumed, so it has
    # to report the zone honestly instead of the old review-tier flag.
    has_review = bool(has_review or observe_rows)
    # Every one of the four row classes changes the README, so each has to wake
    # the apply step -- the workflow commits on content_changed alone.
    content_changed = bool(add_rows or observe_rows or promote_rows or drop_repos)
    # Reported only; nothing gates the commit on it any more (no human review
    # step exists). Kept because consumers may still read the key.
    auto_merge_ready = content_changed and not first_run and not has_review
    # Candidates the scan refused or nearly missed are reported on the run's
    # summary page: they need a hand-written Chinese description or a manual
    # decision, and nothing else surfaces them.
    write_needs_desc_report(needs_desc)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary and (needs_desc or near_miss):
        with open(summary, "a", encoding="utf-8") as f:
            if needs_desc:
                f.write("### 待人工写简介的候选\n\n")
                f.write("| 插件 | 仓库 | 问题 | 上游描述 |\n| --- | --- | --- | --- |\n")
                for r in needs_desc:
                    f.write(
                        f"| {r['name']} | {r['repo']} | {r['problem']} | {r.get('raw', '')} |\n"
                    )
                f.write("\n")
            if near_miss:
                f.write("### 有中文但评分不够的候选\n\n")
                f.write("| 插件 | 仓库 | cn | q | stars |\n| --- | --- | --- | --- | --- |\n")
                for r in near_miss:
                    f.write(
                        f"| {r['name']} | {r['repo']} | {r['cn']} | {r['q']} | {r['stars']} |\n"
                    )
                f.write("\n")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"add_rows={json.dumps(add_rows, ensure_ascii=False)}\n")
            f.write(f"observe_rows={json.dumps(observe_rows, ensure_ascii=False)}\n")
            f.write(f"promote_rows={json.dumps(promote_rows, ensure_ascii=False)}\n")
            f.write(f"drop_repos={json.dumps(drop_repos, ensure_ascii=False)}\n")
            f.write(f"stale_rows={json.dumps(dormant_rows, ensure_ascii=False)}\n")
            f.write(f"needs_desc={json.dumps(needs_desc, ensure_ascii=False)}\n")
            f.write(f"near_miss={json.dumps(near_miss, ensure_ascii=False)}\n")
            f.write(f"content_changed={str(content_changed).lower()}\n")
            f.write(f"cache_changed={str(cache_changed).lower()}\n")
            f.write(f"first_run={str(first_run).lower()}\n")
            f.write(f"has_review={str(has_review).lower()}\n")
            f.write(f"auto_merge_ready={str(auto_merge_ready).lower()}\n")
        return
    print(json.dumps({
        "add": add_rows,
        "observe": observe_rows,
        "promote": promote_rows,
        "drop": drop_repos,
        "stale": dormant_rows,
        "needs_desc": needs_desc,
        "near_miss": near_miss,
        "content_changed": content_changed,
        "cache_changed": cache_changed,
        "first_run": first_run,
        "has_review": has_review,
        "auto_merge_ready": auto_merge_ready,
    }, ensure_ascii=False, indent=2))

# --------------------------------------------------------------------------
# Scan flow
# --------------------------------------------------------------------------

def run_scan(skip_stale=False):
    API_FAILURES.clear()
    verify_api_auth("scan")
    session = create_retry_session(timeout=HTTP_TIMEOUT)
    try:
        all_plugins = session.get(COMMUNITY_URL, timeout=HTTP_TIMEOUT).json()
    except requests.exceptions.RequestException as e:
        print(f"ERROR: cannot fetch community plugins list: {e}", file=sys.stderr)
        sys.exit(1)
    if not isinstance(all_plugins, list):
        print("ERROR: unexpected community plugins payload", file=sys.stderr)
        sys.exit(1)

    with open(README_PATH, encoding="utf-8") as f:
        # Kept apart from the per-candidate `readme_text` below: the scan loop
        # overwrites that name with each candidate's own README, and the
        # observation/stale passes below must read the repository README.
        main_readme = f.read()
    existing = parse_current_plugins(main_readme)
    denied = load_denylist()
    cutoff = utcnow() - timedelta(days=STALE_DAYS)

    checked = load_checked()
    all_ids = {p["id"] for p in all_plugins}
    checked &= all_ids  # prune ids removed from the official list
    first_run = len(checked) == 0
    new_ids = all_ids - checked if not first_run else all_ids

    new_plugins = [p for p in all_plugins if p["id"] in new_ids]
    print(f"known={len(checked)} new={len(new_plugins)}" + (" (full scan on first run)" if first_run else ""), file=sys.stderr)

    candidates = []
    needs_desc = []
    near_miss = []
    # Candidates parked for a hand-written description must not be recorded
    # as known: otherwise the CURATED_DESC entry written afterwards could
    # never take effect, because the plugin is treated as already scanned
    # and never looked at again.
    parked_ids = set()
    scanned = 0
    for p in new_plugins:
        repo = p.get("repo", "")
        if not repo or "/" not in repo or repo.lower() in existing or repo.lower() in denied:
            continue
        name, author, desc = p.get("name", ""), p.get("author", ""), p.get("description", "")
        readme_text = None
        if not (has_cn(name) or has_cn(author) or has_cn(desc)):
            # Metadata is entirely English, but the README may still be
            # Chinese-authored (issue 36). Only pay for the README fetch here
            # when the metadata gate fails; otherwise it is fetched below.
            readme_text = fetch_readme_text(repo)
            if not readme_zh_evidence(readme_text):
                continue
        scanned += 1
        meta = repo_meta(repo)
        if not meta:
            continue
        if readme_text is None:
            readme_text = fetch_readme_text(repo)
        # location signal must query the owner login, not the display name:
        # Chinese display names 404 on /users/ and silently kill the signal
        owner_id = meta["full_name"].split("/")[0]
        zh_rule = readme_zh_evidence(readme_text)
        signals = collect_signals(
            p, meta,
            author_location(owner_id),
            has_locale_file(repo),
            bool(readme_text and has_cn(readme_text)),
            bool(zh_rule),
        )
        cn, q = compute_scores(signals, meta["stars"], 0, None)
        if cn < MIN_CN_SCORE:
            if zh_rule:
                # Chinese README, English metadata: the score cannot carry it,
                # but dropping it silently is what cost us issues 36 and 37.
                near_miss.append({
                    "name": name, "repo": repo,
                    "cn": cn, "q": q, "stars": meta["stars"],
                })
            continue
        published, downloads = repo_releases(repo)
        release_age = None
        if published:
            released = parse_github_time(published)
            if released:
                release_age = (utcnow() - released).days
        cn, q = compute_scores(signals, meta["stars"], downloads, release_age)
        if downloads < MIN_ADMIT_DOWNLOADS:
            continue
        tier = classify_tier(cn, q, first_run)
        if not tier:
            continue
        # Author column must be the repo owner's GitHub ID (canonical case),
        # never the display name from the official list (often a Chinese
        # name/team name). The display name still feeds scoring signals.
        author_id = meta["full_name"].split("/")[0]
        base_desc = clean_desc_for_readme(desc, readme_text, name=name)
        problem = description_problem(base_desc)
        if problem:
            ai_desc = generate_chinese_desc(name, desc, readme_text)
            if ai_desc and not description_problem(ai_desc):
                base_desc = ai_desc
                problem = None
        if problem:
            # An English or truncated cell is what made the list read like a
            # translation dump; park it and report it for a hand-written
            # description instead of admitting it.
            needs_desc.append({
                "name": name, "repo": repo, "author": author_id,
                "problem": problem, "raw": (desc or "").strip()[:60],
            })
            parked_ids.add(p["id"])
            continue
        candidates.append({
            "name": name, "repo": repo, "author": author_id,
            "desc": append_freshness_marker(
                base_desc,
                {
                    "archived": bool(meta.get("archived")),
                    "stale": bool(decide_stale(meta, published, cutoff)),
                    "last_update": published or meta.get("pushed_at", ""),
                    "ok": True,
                },
            ),
            "cn": cn, "q": q, "tier": tier, "signals": sorted(signals),
        })

    candidates.sort(key=lambda c: (-c["cn"] - c["q"], c["repo"].casefold()))
    # A candidate whose description could not be salvaged ships as
    # '[描述待补充]', which validate_readme rejects: apply drops the row and
    # content_changed ends up pointing at a commit with nothing in it, which
    # crashes the workflow. Skip them here; the cache backfill below still
    # records their ids so the next scan does not rediscover them.
    unshippable = [c for c in candidates if "[描述待补充]" in c["desc"]]
    if unshippable:
        print(
            f"skipped {len(unshippable)} candidate(s) with no usable description: "
            + ", ".join(c["repo"] for c in unshippable),
            file=sys.stderr,
        )
    candidates = [c for c in candidates if "[描述待补充]" not in c["desc"]]
    # auto rows go straight to a theme table; review rows land in the fixed
    # observation zone and are promoted or dropped by later scans.
    add_rows = [{
        "name": c["name"], "repo": c["repo"], "author": c["author"],
        "desc": c["desc"], "tier": c["tier"], "score": c["cn"] + c["q"],
    } for c in candidates if c["tier"] == "auto"]
    observe_rows = [{
        "name": c["name"], "repo": c["repo"], "author": c["author"],
        "desc": c["desc"], "tier": "review", "score": c["cn"] + c["q"],
    } for c in candidates if c["tier"] == "review"]
    # Re-check the rows already under observation. A failed API call leaves the
    # row alone (decide_observe_action degrades to keep), so neither a rate
    # limit nor a network blip can delete anything.
    registry_repos = {p["repo"].casefold() for p in all_plugins if p.get("repo")}
    observe_text = read_observe_text()
    if observe_text is None:
        observe_text = main_readme
    promote_rows, drop_repos = evaluate_observe_zone(
        parse_observe_rows(observe_text), registry_repos
    )
    has_review = bool(observe_rows)

    dormant = find_stale_plugins(main_readme) if not skip_stale else []
    dormant_rows = [{
        "name": s["name"], "repo": s["repo"], "full_name": s["full_name"],
        "author": s["author"], "section": s["section"],
        "last_update": s["last_update"], "html_url": s["html_url"],
    } for s in dormant]

    if API_FAILURES:
        print(
            f"ERROR: {len(API_FAILURES)} GitHub API call(s) failed during this scan.",
            file=sys.stderr,
        )
        print(
            "Persisting it would cache those plugins as checked without having read",
            file=sys.stderr,
        )
        print(
            "them, and would drop their backlog rows. Aborting before any change; retry",
            file=sys.stderr,
        )
        print("when the API budget has reset.", file=sys.stderr)
        sys.exit(1)

    persisted = all_ids - parked_ids
    cache_changed = persisted != checked
    if cache_changed:
        save_checked(persisted)

    print(
        f"known={len(all_ids)} scanned={scanned} auto={len(add_rows)} "
        f"observe={len(observe_rows)} promote={len(promote_rows)} "
        f"drop={len(drop_repos)} dormant={len(dormant)} (reported, not removed) "
        f"needs_desc={len(needs_desc)} near_miss={len(near_miss)}",
        file=sys.stderr,
    )
    write_scan_output(
        add_rows, dormant_rows, cache_changed, first_run, has_review,
        observe_rows=observe_rows, promote_rows=promote_rows, drop_repos=drop_repos,
        needs_desc=needs_desc, near_miss=near_miss,
    )


# --------------------------------------------------------------------------
# Apply flow
# --------------------------------------------------------------------------

def update_title(add_count, date):
    if add_count:
        return f"Add Chinese-relevant plugins ({date})"
    return f"No new Chinese-relevant plugins ({date})"

def build_pr_body(rows):
    title_rows = [r for r in rows if r["tier"] == "auto"]
    review_rows = [r for r in rows if r["tier"] == "review"]
    parts = []
    if title_rows:
        parts.append("### Auto-merge candidates (high confidence)\n")
        parts.append("| Plugin | Author | Description | Score |\n| --- | --- | --- | --- |\n")
        for r in sorted(title_rows, key=lambda r: r["author"].casefold()):
            desc = r["desc"].replace("|", "\\|")
            parts.append(f'| [{r["name"]}](https://github.com/{r["repo"]}) | `{r["author"]}` | {desc} | {r["score"]} |\n')
        parts.append("\\n")
    if review_rows:
        parts.append("### Review candidates (medium confidence)\n")
        parts.append("These match the Chinese-relevance criteria but lack strong quality signals; please verify before merging.\\n\\n")
        parts.append("| Plugin | Author | Description | Score |\n| --- | --- | --- | --- |\n")
        for r in sorted(review_rows, key=lambda r: r["author"].casefold()):
            desc = r["desc"].replace("|", "\\|")
            parts.append(f'| [{r["name"]}](https://github.com/{r["repo"]}) | `{r["author"]}` | {desc} | {r["score"]} |\n')
        parts.append("\\n")
    if review_rows:
        parts.append("_This PR has review-tier entries, so auto-merge was skipped._\n")
    parts.append("\\n_This PR was generated by the weekly plugin scan._")
    return "".join(parts)

def emit_output(name, value):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"{name}={value}\n")
    else:
        print(f"{name}={value}")


def do_apply_readme():
    # Dormant plugins are marked `[长期未更新]` in place by --freshness-readme;
    # they are never deleted here. A year without a commit is weak evidence that
    # a plugin is unwanted -- plenty of finished utilities stop shipping while
    # remaining the best tool for their job. REMOVE_ROWS is deliberately ignored
    # so a stale emit from an older scan cannot delete anything either.
    #
    # Observation-zone pipeline; the order is load-bearing:
    #   1. remove dropped rows AND promoted rows from the zone. Promoted rows
    #      must leave first: append_rows_to_other_tools skips any repo already
    #      present anywhere in the README, so a row still in the zone could
    #      never be promoted.
    #   2. append auto + promoted rows to the catch-all table (re-filed into
    #      their theme section by reorganize_sections below).
    #   3. append review rows to the observation zone.
    #   4. dedupe keeps the first occurrence, which is why every removal has to
    #      happen before every append.
    add_rows = json.loads(os.environ.get("ADD_ROWS", "[]"))
    observe_rows = json.loads(os.environ.get("OBSERVE_ROWS", "[]"))
    promote_rows = json.loads(os.environ.get("PROMOTE_ROWS", "[]"))
    drop_repos = json.loads(os.environ.get("DROP_REPOS", "[]"))
    promote_repos = [r.get("repo", "") for r in promote_rows if r.get("repo")]
    with open(README_PATH, encoding="utf-8") as f:
        text = f.read()

    observe_text = read_observe_text()
    if observe_text is None:
        # Legacy mode: the README still owns the embedded zone.
        text = remove_rows_by_repo(text, list(drop_repos) + promote_repos)
        text = append_rows_to_other_tools(text, add_rows + promote_rows)
        text = append_rows_to_observe(text, observe_rows)
        text = dedupe_plugin_rows(text)
        text = reorganize_sections(text)
        text = clean_all_descriptions(text)
        text = apply_toc(text)
        text = sort_plugin_tables_by_author(text)
    else:
        text = append_rows_to_other_tools(text, add_rows + promote_rows)
        text = dedupe_plugin_rows(text)
        text = reorganize_sections(text)
        text = ensure_observe_link(text)
        text = clean_all_descriptions(text)
        text = apply_toc(text)
        text = sort_plugin_tables_by_author(text)
        observe_text = remove_rows_by_repo(observe_text, list(drop_repos) + promote_repos)
        observe_text = append_rows_to_observe(observe_text, observe_rows)
        observe_text = clean_observe_document(observe_text)
    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(text)
    if observe_text is not None:
        write_observe_text(observe_text)

    added = len(add_rows) + len(promote_rows) + len(observe_rows)
    title = update_title(added, utcnow().strftime("%Y%m%d"))
    body = build_pr_body(add_rows)
    os.makedirs(os.path.dirname(PR_BODY_FILE), exist_ok=True)
    with open(PR_BODY_FILE, "w", encoding="utf-8") as f:
        f.write(body)
    emit_output("pr_title", title)

# --------------------------------------------------------------------------
# Machine-readable index (plugins.json)
# --------------------------------------------------------------------------
# Agents cannot scrape a 39 KB README table cheaply, and the "is this plugin
# Chinese-friendly?" signal only exists as prose in the intro. This export
# turns the same README + curated data + freshness cache into one JSON file the
# skill under skills/awesome-obsidian-plugins/ reads. It is derived data: never
# hand-edit it, and never let it disagree with README.md.
PLUGINS_JSON = "plugins.json"
ZH_CACHE_FILE = ".github/scripts/zh_cache.json"
ZH_CACHE_DAYS = int(os.environ.get("ZH_CACHE_DAYS", "30"))
# ui      = ships a zh locale file (界面可切中文)
# docs    = README is Chinese (文档中文，界面未核验)
# listed  = only curated here (收录，未核验)
# unknown = the repo could not be read (rate limit / gone)
ZH_TIERS = ("ui", "docs", "listed", "unknown")
ZH_KNOWN_TIERS = ("ui", "docs", "listed")
ZH_README_RE = re.compile(
    r"^(docs/)?readme[._-]?(zh([_-]?(cn|tw|hans|hant|hk))?|cn)\.md$",
    re.IGNORECASE,
)
OBSERVE_SECTION_LABEL = "新插件观察区"


def _load_json_file(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _write_json_file(path, data):
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    # newline="\n" matters: on Windows text mode would write CRLF and every CI
    # run would see a whole-file diff, turning the index into commit noise.
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def _cache_age_days(checked_at):
    try:
        then = datetime.fromisoformat(checked_at.replace("Z", "+00:00"))
        return (utcnow() - then).total_seconds() / 86400
    except Exception:
        return 1e9


def _scan_repo_tree_for_zh(repo):
    """Return (locale_path, zh_readme_path, tree_ok) from one Git Trees call."""
    tree = gh_get(f"https://api.github.com/repos/{repo}/git/trees/HEAD?recursive=1")
    if not isinstance(tree, dict):
        return "", "", False
    blob_paths = sorted(
        item.get("path", "")
        for item in tree.get("tree", [])
        if item.get("type") == "blob" and item.get("path")
    )
    locale_path = ""
    zh_readmes = []
    for path in blob_paths:
        if ZH_README_RE.match(path):
            zh_readmes.append(path)
        if locale_path:
            continue
        base = path.rsplit("/", 1)[-1].lower()
        if not LOCALE_NAME_RE.match(base):
            continue
        parent = path.rsplit("/", 1)[0].lower() if "/" in path else ""
        segments = set(parent.split("/")) if parent else set()
        # A CLI/website locale is not the Obsidian UI: only count paths that
        # live in a plugin-side locale dir.
        if segments & {
            "cli", "docs", "doc", "website", "site", "scripts", "test", "tests",
            "node_modules", "dist", "build", "vendor", ".obsidian",
        }:
            continue
        if re.search(r"(^|/)(lang|langs|locale|locales|i18n|l10n|translations)(/|$)", parent):
            locale_path = path
    zh_readme_path = ""
    if zh_readmes:
        zh_readmes.sort(key=lambda p: ("/" in p, p.lower()))
        zh_readme_path = zh_readmes[0]
    return locale_path, zh_readme_path, True


def find_zh_locale(repo):
    """First zh locale path in the repo tree, or ""."""
    return _scan_repo_tree_for_zh(repo)[0]


def _fetch_raw_file(repo, path):
    """Fetch raw file text from HEAD via raw.githubusercontent.com, or ""."""
    try:
        r = requests.get(
            f"https://raw.githubusercontent.com/{repo}/HEAD/{path}",
            timeout=HTTP_TIMEOUT,
        )
    except requests.exceptions.RequestException:
        return ""
    if r.status_code == 200 and r.text.strip():
        return r.text
    return ""


def _fetch_raw_readme(repo):
    """README text via raw.githubusercontent.com (no API quota), or ""."""
    for name in ("README.md", "readme.md", "Readme.md", "README.MD"):
        text = _fetch_raw_file(repo, name)
        if text:
            return text
    return ""


def _count_cjk_body(text):
    body = INLINE_CODE_RE.sub(" ", CODE_FENCE_RE.sub(" ", text))
    return len(re.findall(r"[\u4e00-\u9fff]", body))


def detect_zh_support(repo):
    """(tier, evidence, cjk_chars) for one repo. Never raises.

    A stray "中文" in a language list must not promote a plugin: 'docs' needs
    README_CJK_BODY_MIN Han characters of real prose, not a marker alone.
    """
    try:
        locale_path, zh_readme_path, tree_ok = _scan_repo_tree_for_zh(repo)
        if locale_path:
            return "ui", locale_path, 0
        if zh_readme_path:
            zh_text = _fetch_raw_file(repo, zh_readme_path)
            if zh_text:
                zh_cjk = _count_cjk_body(zh_text)
                if zh_cjk >= README_CJK_BODY_MIN:
                    return "docs", zh_readme_path, zh_cjk
        text = _fetch_raw_readme(repo)
        if not text:
            return ("listed", "", 0) if tree_ok else ("unknown", "", 0)
        cjk = _count_cjk_body(text)
        if cjk >= README_CJK_BODY_MIN:
            return "docs", "README 中文", cjk
        return "listed", "", cjk
    except Exception:
        return "unknown", "", 0


def _zh_worker(repo, cache_entry, force=False):
    """Refresh one repo's zh/stars evidence, reusing a fresh known cache entry."""
    entry = dict(cache_entry or {})
    if (
        not force
        and entry.get("zh") in ZH_KNOWN_TIERS
        and _cache_age_days(entry.get("checked_at", "")) < ZH_CACHE_DAYS
    ):
        return repo, entry
    zh, evidence, cjk = detect_zh_support(repo)
    meta = repo_meta(repo) or {}
    entry.update(
        {
            "zh": zh,
            "zh_evidence": evidence,
            "zh_cjk": cjk,
            "stars": meta.get("stars", 0) or 0,
            "checked_at": utcnow().isoformat(),
        }
    )
    return repo, entry


def _refresh_zh_cache(repos, cache, force=False):
    """Fill the zh cache for every repo; unknown entries always retry next run."""
    repo_set = set(repos)
    if repo_set:
        cache = {k: v for k, v in cache.items() if k in repo_set}
    else:
        cache = dict(cache)
    stale = [
        r
        for r in repos
        if force
        or cache.get(r, {}).get("zh") not in ZH_KNOWN_TIERS
        or _cache_age_days(cache.get(r, {}).get("checked_at", "")) >= ZH_CACHE_DAYS
    ]
    if stale:
        print(f"zh-cache: refreshing {len(stale)}/{len(repos)} repos", file=sys.stderr)
        workers = min(8, max(1, len(stale)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {
                pool.submit(_zh_worker, repo, cache.get(repo, {}), force): repo
                for repo in stale
            }
            for fut in as_completed(futures):
                repo = futures[fut]
                try:
                    _, entry = fut.result()
                except Exception as exc:
                    print(f"zh-cache: {repo} failed: {exc}", file=sys.stderr)
                    entry = {"zh": "unknown", "zh_evidence": "", "stars": 0, "checked_at": utcnow().isoformat()}
                cache[repo] = entry
    return dict(sorted(cache.items(), key=lambda kv: kv[0].lower()))


# --- capability tags -------------------------------------------------------
# Coarse "what does it do" tags derived from the curated description. They let
# an agent go from a scenario ("手机上也想看笔记") to three candidates without
# scanning 400 rows; the tags are exported to plugins.json, not rendered in the
# README.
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
    "dev": "开发调试",
    "automation": "自动化流程",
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
        ("写作", "长篇", "小说", "章节", "字数", "稿件", "正文", "草稿", "专注写作"),
        ("writing", "novel", "draft", "prose", "longform", "wordcount"),
    ),
    "knowledge": (
        ("知识", "双链", "图谱", "卡片", "反向链接", "索引", "大纲", "关系图", "别名", "译名", "笔记历史", "目录"),
        ("graph", "backlink", "zettel", "dataview", "outline", "index"),
    ),
    "tasks": (
        ("任务", "待办", "日程", "日历", "提醒", "番茄", "甘特", "看板", "习惯", "倒数日", "纪念日", "日记"),
        ("task", "todo", "calendar", "gantt", "kanban", "habit", "project"),
    ),
    "reading": (
        ("阅读", "划线", "摘录", "书签", "高亮", "标注", "文献", "豆瓣", "微信读书", "读完", "诗歌", "朗读"),
        ("reader", "highlight", "annotation", "epub", "kindle", "weread", "book"),
    ),
    "media": (
        ("图片", "附件", "图床", "压缩", "视频", "音频", "相册", "截图", "素材", "录音"),
        ("image", "attachment", "upload", "media", "gallery", "photo", "video"),
    ),
    "ai": (
        ("大模型", "问答", "提示词", "对话", "向量", "AI 助手", "智能体", "代理"),
        ("ai", "llm", "gpt", "copilot", "ollama", "openai", "embedding", "chat", "agent"),
    ),
    "ui": (
        ("界面", "主题", "图标", "外观", "侧边栏", "侧栏", "标签页", "面板", "布局", "字体", "动画", "美化", "视图", "浏览", "工具栏", "光标", "托盘", "窗口", "导航", "浮窗", "文件列表"),
        ("theme", "icon", "sidebar", "panel", "layout", "css", "style", "tab", "view", "browser", "toolbar", "cursor", "tray", "window", "navigator"),
    ),
    "editing": (
        ("排版", "缩进", "快捷键", "代码块", "公式", "拼写", "格式化", "行内编辑", "查找", "替换", "粘贴", "剪贴板", "加粗", "斜体", "标点"),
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
    "dev": (
        ("开发", "调试", "测试", "热重载", "开发者", "插件模板", "版本控制", "提交"),
        ("api", "debug", "sdk", "typescript", "brat", "dev", "git", "commit", "version"),
    ),
    "automation": (
        ("自动化", "模板", "脚本", "定时", "命令", "工作流", "批量", "批处理"),
        ("template", "script", "automation", "workflow", "macro", "command"),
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


def _row_description(line):
    cells = markdown_cells(line)
    if len(cells) < 3:
        return ""
    desc = strip_freshness_decorations(cells[2]).strip()
    return BRAT_MARK_RE.sub("", desc).strip()


def _observe_rows(observe_text):
    """Rows from OBSERVE.md (same table shape, no section headings)."""
    rows = []
    for line in (observe_text or "").splitlines():
        m = PLUGIN_ROW_RE.match(line)
        if not m or m.group(1).strip() in ("插件", "Plugin"):
            continue
        rows.append(
            {
                "section": OBSERVE_SECTION_LABEL,
                "name": m.group(1).strip(),
                "repo": m.group(2).rstrip("/"),
                "author": m.group(3).strip(),
                "line": line,
            }
        )
    return rows


def _stabilize_generated_at(payload):
    """Reuse the previous generated_at when nothing else changed.

    The workflow commits only when files differ. A fresh timestamp on every
    scan would otherwise produce an empty index commit every two days.
    """
    old = _load_json_file(PLUGINS_JSON, None)
    body = {k: v for k, v in payload.items() if k != "generated_at"}
    if isinstance(old, dict):
        old_at = old.pop("generated_at", "")
        if old_at and old == body:
            payload["generated_at"] = old_at
            return
    payload["generated_at"] = utcnow().replace(microsecond=0).isoformat()


def export_plugins_json(refresh_zh=False):
    """Write plugins.json from README/OBSERVE + curated + freshness + zh cache."""
    with open(README_PATH, encoding="utf-8") as f:
        readme_text = f.read()
    rows = parse_plugin_rows(readme_text)
    rows += _observe_rows(read_observe_text())

    freshness = _load_json_file(FRESHNESS_CACHE_FILE, {})
    zh_cache = _load_json_file(ZH_CACHE_FILE, {})
    repos = [r["repo"] for r in rows]
    zh_cache = _refresh_zh_cache(repos, zh_cache, force=refresh_zh)

    old_payload = _load_json_file(PLUGINS_JSON, None)
    old_by_repo = {}
    if isinstance(old_payload, dict):
        for p in old_payload.get("plugins", []):
            if isinstance(p, dict) and p.get("repo"):
                old_by_repo[p["repo"].lower()] = p

    registry = []
    registry_ok = False
    try:
        resp = requests.get(COMMUNITY_URL, timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
        parsed = resp.json()
        if isinstance(parsed, list) and parsed:
            registry = parsed
            registry_ok = True
        else:
            print("export: registry payload empty or invalid", file=sys.stderr)
    except Exception as exc:
        print(f"export: registry fetch failed: {exc}", file=sys.stderr)
    if not registry_ok:
        if old_by_repo:
            print(
                "export: preserving prior in_registry/plugin_id values",
                file=sys.stderr,
            )
        else:
            raise RuntimeError("registry fetch failed and no prior plugins.json available")
    by_repo = {}
    for p in registry:
        if p.get("repo"):
            by_repo[f"https://github.com/{p['repo']}".lower()] = p

    categories = []
    plugins = []
    for row in rows:
        key = f"https://github.com/{row['repo']}".lower()
        if registry_ok:
            reg = by_repo.get(key, {})
            in_registry = bool(reg)
            plugin_id = reg.get("id", "")
        else:
            prev = old_by_repo.get(row["repo"].lower(), {})
            in_registry = bool(prev.get("in_registry"))
            plugin_id = prev.get("plugin_id", "")
        fresh = freshness.get(row["repo"], {}) or {}
        zh = zh_cache.get(row["repo"], {}) or {}
        last_update = fresh.get("last_update", "")
        ym = _format_update_ym(last_update) if last_update else ""
        if not ym:
            m = FRESHNESS_DATE_RE.search(row["line"])
            ym = m.group(1) if m else ""
        category = row["section"] or "未分类"
        if category != OBSERVE_SECTION_LABEL and category not in categories:
            categories.append(category)
        description = _row_description(row["line"])
        plugins.append(
            {
                "name": row["name"],
                "repo": row["repo"],
                "author": row["author"],
                "category": category,
                "tier": "observe" if category == OBSERVE_SECTION_LABEL else "listed",
                "description": description,
                "capabilities": derive_capabilities(row["name"], description),
                "updated": ym,
                "archived": bool(fresh.get("archived")),
                "stale": bool(fresh.get("stale")),
                "stars": int(zh.get("stars", 0) or 0),
                "zh": zh.get("zh", "unknown"),
                "zh_evidence": zh.get("zh_evidence", ""),
                "in_registry": in_registry,
                "plugin_id": plugin_id,
            }
        )

    counts = {"plugins": len(plugins), "categories": len(categories)}
    for tier in ZH_TIERS:
        counts[f"zh_{tier}"] = sum(1 for p in plugins if p["zh"] == tier)
    counts["in_registry"] = sum(1 for p in plugins if p["in_registry"])
    capability_counts = {
        cap: sum(1 for p in plugins if cap in p["capabilities"])
        for cap in CAPABILITY_LABELS
    }
    # Exported so recommend.py can map a need to tags without duplicating the
    # rules; the exporter stays the single source of truth.
    capability_keywords = {
        cap: {"cjk": list(cjk), "ascii": list(ascii_terms)}
        for cap, (cjk, ascii_terms) in CAPABILITY_KEYWORDS.items()
    }

    payload = {
        "schema_version": 1,
        "generated_at": "",
        "source": "https://github.com/PKM-er/awesome-obsidian-zh",
        "readme": "README.md",
        "note": (
            "Derived from README.md, OBSERVE.md, and the freshness/zh caches. "
            "Do not hand-edit. zh tiers: ui = ships a zh locale file, docs = Chinese README, "
            "listed = curated here but UI language unverified, unknown = repo unreadable. "
            "capabilities are coarse scenario tags derived from the curated description."
        ),
        "counts": counts,
        "capability_labels": CAPABILITY_LABELS,
        "capability_counts": capability_counts,
        "capability_keywords": capability_keywords,
        "categories": categories,
        "plugins": plugins,
    }
    _stabilize_generated_at(payload)
    _write_json_file(PLUGINS_JSON, payload)
    _write_json_file(ZH_CACHE_FILE, zh_cache)
    print(
        f"exported {len(plugins)} plugins -> {PLUGINS_JSON} "
        f"(zh ui={counts['zh_ui']} docs={counts['zh_docs']} listed={counts['zh_listed']} "
        f"unknown={counts['zh_unknown']}, registry={counts['in_registry']})"
    )
    return payload


def main():
    args = sys.argv[1:]
    if "--export" in args:
        export_plugins_json(refresh_zh="--refresh-zh" in args)
    elif "--apply-readme" in args:
        do_apply_readme()
    elif "--cleanup-readme" in args:
        cleanup_readme()
    elif "--freshness-readme" in args:
        freshness_readme()
    elif "--validate" in args:
        with open(README_PATH, encoding="utf-8") as f:
            text = f.read()
        observe_text = read_observe_text()
        issues = validate_documents(text, observe_text)
        if issues:
            print("README validation FAILED:")
            for i in issues:
                print(" - " + i)
            sys.exit(1)
        print("README validation passed.")
    else:
        run_scan(skip_stale="--skip-stale" in args)


if __name__ == "__main__":
    main()
