#!/usr/bin/env python3
"""Search the curated Obsidian plugin index (plugins.json).

Standard library only, so it runs anywhere an agent has Python 3.8+.

Examples:
    python find.py 看板
    python find.py 同步 --zh ui,docs --limit 3
    python find.py --category 任务与日程管理
    python find.py 搜索 --json
    python find.py 本地搜索 --registry      # fall back to the full marketplace

The curated index is Chinese-first: entries carry a `zh` tier with evidence.
--registry results are explicitly unvetted: not curated, Chinese support not
checked.
"""
import argparse
import json
import math
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

# Plugin names and descriptions carry emoji and CJK text; a Windows console
# defaults to GBK and would raise UnicodeEncodeError mid-table. Pipes get
# UTF-8; interactive consoles keep their codepage but never crash on a glyph.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            if _stream.isatty():
                _stream.reconfigure(errors="replace")
            else:
                _stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError):
            pass

RAW_INDEX = "https://raw.githubusercontent.com/PKM-er/awesome-obsidian-zh/main/plugins.json"
RAW_REGISTRY = (
    "https://raw.githubusercontent.com/obsidianmd/obsidian-releases/"
    "master/community-plugins.json"
)
CACHE_TTL = 24 * 3600
ZH_SCORE = {"ui": 3, "docs": 2, "listed": 1, "unknown": 0}
ZH_LABEL = {
    "ui": "自带中文界面",
    "docs": "中文文档",
    "listed": "仅收录未核验",
    "unknown": "未核验",
}
# Query term -> extra terms (both directions where useful). Matching is
# substring-based, so short CJK terms work without a tokenizer.
SYNONYMS = {
    "看板": ["kanban"],
    "kanban": ["看板"],
    "白板": ["canvas", "excalidraw", "draw", "drawio"],
    "canvas": ["白板", "画布"],
    "思维导图": ["mindmap", "mind map", "mind-map"],
    "mindmap": ["思维导图", "脑图"],
    "表格": ["table", "spreadsheet", "grid", "database", "bases"],
    "table": ["表格", "表格视图"],
    "任务": ["task", "todo", "project", "kanban"],
    "task": ["任务", "待办"],
    "日历": ["calendar", "date", "daily"],
    "calendar": ["日历", "日程"],
    "同步": ["sync", "backup", "webdav", "网盘"],
    "sync": ["同步", "备份"],
    "发布": ["publish", "deploy", "blog", "hugo", "hexo", "static"],
    "publish": ["发布", "博客"],
    "翻译": ["translate", "translation", "i18n", "汉化"],
    "translate": ["翻译", "汉化"],
    "导出": ["export", "pdf", "docx", "word"],
    "export": ["导出"],
    "图谱": ["graph", "link", "relation"],
    "graph": ["图谱", "关系图"],
    "标签": ["tag", "tags"],
    "tag": ["标签"],
    "搜索": ["search", "query", "find"],
    "search": ["搜索", "查找"],
    "语音": ["tts", "audio", "speech", "read aloud"],
    "tts": ["语音", "朗读"],
    "阅读": ["read", "reader", "epub", "book"],
    "reader": ["阅读", "读书"],
    "模板": ["template", "templater"],
    "template": ["模板"],
    "同步盘": ["nutstore", "webdav", "remotely save"],
    "加密": ["encrypt", "privacy", "local"],
    "加密笔记": ["encrypt", "mdbase"],
    "日记": ["daily notes", "journal", "diary"],
    "图床": ["image", "upload", "picgo"],
    "数学": ["math", "latex", "formula"],
    "化学": ["chemistry", "chem"],
    "代码": ["code", "snippet", "highlight"],
    "ai": ["大模型", "llm", "gpt", "claude", "deepseek", "copilot", "智能", "agent"],
    "大模型": ["ai", "llm", "gpt", "claude", "deepseek"],
    "pdf": ["批注", "标注", "阅读器", "annotation"],
    "批注": ["annotate", "annotation", "highlight", "高亮", "标注", "pdf"],
    "闪卡": ["flashcard", "anki", "fsrs", "spaced repetition", "间隔重复", "记忆卡"],
    "间隔重复": ["spaced repetition", "fsrs", "anki", "闪卡", "记忆卡"],
    "微信": ["wechat", "公众号", "微信读书", "weread"],
    "微信读书": ["weread", "微信"],
    "飞书": ["feishu", "lark"],
    "卡片盒": ["zettelkasten", "moc", "双链", "slipbox"],
    "双链": ["backlink", "wikilink", "link", "链接"],
    "排版": ["typography", "layout", "format", "格式"],
    "画布": ["canvas", "白板"],
    "导图": ["mindmap", "思维导图", "脑图"],
    "大纲": ["outline", "toc", "目录"],
}
SYNONYMS_LOWER = {k.lower(): [v.lower() for v in vals] for k, vals in SYNONYMS.items()}
BOUNDED_ASCII_TERMS = {"board", "date", "find", "grid", "tags"}


def cache_dir():
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(
        os.path.expanduser("~"), ".cache"
    )
    path = Path(base) / "awesome-obsidian-plugins"
    path.mkdir(parents=True, exist_ok=True)
    return path


def fetch(url, cache_name, ttl=CACHE_TTL):
    """Fetch with an on-disk cache; network failure falls back to stale cache."""
    path = cache_dir() / cache_name
    if path.exists() and time.time() - path.stat().st_mtime < ttl:
        return json.loads(path.read_text(encoding="utf-8"))
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "awesome-obsidian-plugins"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
        data = json.loads(raw)
        path.write_text(raw, encoding="utf-8")
        return data
    except Exception as exc:
        if path.exists():
            print(f"warn: network failed ({exc}); using cached copy", file=sys.stderr)
            return json.loads(path.read_text(encoding="utf-8"))
        raise


def local_index():
    here = Path(__file__).resolve()
    for parent in list(here.parents)[:4]:
        candidate = parent / "plugins.json"
        if candidate.exists():
            return json.loads(candidate.read_text(encoding="utf-8"))
    cwd = Path.cwd()
    for parent in [cwd, *cwd.parents]:
        candidate = parent / "plugins.json"
        if candidate.exists():
            return json.loads(candidate.read_text(encoding="utf-8"))
    return None


def load_index():
    data = local_index()
    if data is None:
        data = fetch(RAW_INDEX, "plugins.json")
    return data


def _is_ascii(text):
    return all(ord(ch) < 128 for ch in text)


def word_hit(term, text, always_bound_ascii=False):
    if not term:
        return False
    if _is_ascii(term) and (always_bound_ascii or len(term) <= 3 or term in BOUNDED_ASCII_TERMS):
        return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text) is not None
    return term in text


def _term_in_text(term, text):
    return word_hit(term, text)


def token_groups(query):
    """Return [(direct_term, synonym_set), ...] for each query word."""
    parts = [p for p in re.split(r"[\s,，、;；/]+", query.strip()) if p]
    groups = []
    for part in parts:
        direct = part.lower()
        syns = set(SYNONYMS_LOWER.get(direct, []))
        for key, extras in SYNONYMS.items():
            if not _is_ascii(key) and key in part:
                syns.add(key.lower())
                syns.update(x.lower() for x in extras)
        syns.discard(direct)
        groups.append((direct, syns))
    return groups


def matches(plugin, groups):
    # Exclude `category` so querying e.g. "同步" only matches real sync plugins
    # instead of every plugin filed under "数据同步与集成".
    haystack = " ".join(
        [
            plugin.get("name", ""),
            plugin.get("repo", ""),
            plugin.get("author", ""),
            plugin.get("description", ""),
        ]
    ).lower()
    return all(
        _term_in_text(direct, haystack) or any(_term_in_text(s, haystack) for s in syns)
        for direct, syns in groups
    )


def relevance(plugin, groups):
    if not groups:
        return 0
    name_repo = f"{plugin.get('name', '')} {plugin.get('repo', '')}".lower()
    desc = f"{plugin.get('description', '')} {plugin.get('author', '')}".lower()
    total = 0
    for direct, syns in groups:
        pts = 0
        if _term_in_text(direct, name_repo):
            pts = max(pts, 40)
        if _term_in_text(direct, desc):
            pts = max(pts, 25)
        if any(_term_in_text(s, name_repo) for s in syns):
            pts = max(pts, 15)
        if any(_term_in_text(s, desc) for s in syns):
            pts = max(pts, 10)
        total += pts
    return total


def is_maintained(plugin):
    updated = plugin.get("updated") or ""
    if not updated or plugin.get("archived"):
        return 0
    try:
        year, month = (int(x) for x in updated.split("-")[:2])
        now = time.gmtime()
        return 1 if (now.tm_year - year) * 12 + (now.tm_mon - month) <= 6 else 0
    except Exception:
        return 0


def score(plugin, groups=()):
    tier_rank = 1 if plugin.get("tier") != "observe" else 0
    zh = ZH_SCORE.get(plugin.get("zh", "unknown"), 0)
    maintained = is_maintained(plugin)
    stars = math.log2(max(1, int(plugin.get("stars") or 0)) + 1)
    rel = relevance(plugin, groups)
    return (tier_rank, rel + zh * 20 + maintained * 10 + stars)


def zh_cell(plugin):
    tier = plugin.get("zh", "unknown")
    label = ZH_LABEL.get(tier, tier)
    evidence = plugin.get("zh_evidence") or ""
    if evidence and evidence != "README 中文":
        return f"{label} ({evidence})"
    return label


def fmt_plugin(plugin, mark_unvetted=False):
    name = plugin.get("name", "")
    repo = plugin.get("repo", "")
    author = plugin.get("author", "")
    category = plugin.get("category", "")
    updated = plugin.get("updated", "") or "?"
    stars = plugin.get("stars", 0)
    pid = plugin.get("plugin_id") or ""
    flags = []
    if plugin.get("archived"):
        flags.append("已归档")
    elif plugin.get("stale"):
        flags.append("长期未更新")
    if plugin.get("desktop_only") is True:
        flags.append("仅桌面端")
    elif plugin.get("desktop_only") is False:
        flags.append("支持移动端")
    if plugin.get("tier") == "observe":
        flags.append("观察区")
    if mark_unvetted:
        flags.append("未收录/未核验")
    install = f"`{pid}`" if pid else "手动安装 (BRAT)"
    return (
        f"| [{name}](https://github.com/{repo}) | `{author}` | {category} | "
        f"{zh_cell(plugin)} | {updated} | {stars} | {install} | "
        f"{' / '.join(flags) if flags else ''} |"
    )


def print_table(rows, unvetted=False):
    if not rows:
        print("没有匹配的插件。")
        return
    print("| 插件 | 作者 | 分类 | 中文支持 | 更新 | ★ | 安装 | 标记 |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for row in rows:
        print(fmt_plugin(row, mark_unvetted=unvetted))


def registry_fallback(groups, exclude_repos, limit):
    data = fetch(RAW_REGISTRY, "community-plugins.json")
    exclude = {r.lower() for r in exclude_repos}
    hits = []
    for plugin in data:
        repo = plugin.get("repo", "")
        if not repo or repo.lower() in exclude:
            continue
        haystack = " ".join(
            [plugin.get("name", ""), plugin.get("description", ""), plugin.get("author", "")]
        ).lower()
        if all(
            _term_in_text(direct, haystack) or any(_term_in_text(s, haystack) for s in syns)
            for direct, syns in groups
        ):
            hits.append(plugin)
    hits.sort(key=lambda p: p.get("name", "").lower())
    return hits[:limit]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="*", help="关键词，支持中文")
    parser.add_argument("--category", help="按分类过滤（见 references/categories.md）")
    parser.add_argument("--zh", default="", help="只保留中文支持层级：ui,docs,listed")
    parser.add_argument("--tier", choices=["listed", "observe"], help="只保留主表或观察区")
    parser.add_argument("--mobile", action="store_true", help="排除明确仅限桌面端（desktop_only=true）的插件")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument(
        "--registry",
        action="store_true",
        help="无命中时回退到官方市场全量（结果未收录、未核验）",
    )
    args = parser.parse_args(argv)

    data = load_index()
    plugins = data.get("plugins", [])
    query = " ".join(args.query)
    groups = token_groups(query) if query else []
    zh_filter = {z.strip() for z in args.zh.split(",") if z.strip()}

    results = []
    for plugin in plugins:
        if args.category and args.category not in plugin.get("category", ""):
            continue
        if args.tier and plugin.get("tier") != args.tier:
            continue
        if zh_filter and plugin.get("zh") not in zh_filter:
            continue
        if args.mobile and plugin.get("desktop_only") is True:
            continue
        if groups and not matches(plugin, groups):
            continue
        results.append(plugin)

    results.sort(key=lambda p: score(p, groups), reverse=True)
    results = results[: max(0, args.limit)]

    if args.json:
        payload = {
            "query": query,
            "count": len(results),
            "source": data.get("source", ""),
            "generated_at": data.get("generated_at", ""),
            "plugins": results,
        }
        if not results and args.registry:
            fallback = registry_fallback(
                groups, [p.get("repo", "") for p in plugins], args.limit
            )
            payload["fallback_registry"] = [
                {**p, "unvetted": True} for p in fallback
            ]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if results:
        print_table(results)
        if any(r.get("tier") == "observe" for r in results):
            print("\n> 观察区条目尚未满 30 天/5 star，成熟后才会进入主表。")
        else:
            print(
                "\n> 中文支持分三级：自带中文界面 (ui) > 中文文档 (docs) > 仅收录未核验 (listed)。"
            )
        return 0

    print(f"未在中文清单中命中「{query}」。")
    if args.registry:
        fallback = registry_fallback(groups, [p.get("repo", "") for p in plugins], args.limit)
        if fallback:
            print("\n以下是官方市场全量检索结果（未收录、未核验中文支持）：")
            print("| 插件 | 作者 | 简介 | 安装 id |")
            print("| --- | --- | --- | --- |")
            for plugin in fallback:
                print(
                    f"| [{plugin.get('name','')}](https://github.com/{plugin.get('repo','')}) | "
                    f"`{plugin.get('author','')}` | {plugin.get('description','')} | "
                    f"`{plugin.get('id','')}` |"
                )
        else:
            print("官方市场也没有明显命中的插件。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
