#!/usr/bin/env python3
"""Recommend three plugins for a user need, from the curated index.

The flow this script supports is deliberately two-step: ask the user what they
are trying to do and what they value (Chinese UI / easy / stable / all-in),
then turn that answer into three candidates with a reason each.

Examples:
    python recommend.py --ask
    python recommend.py --need "手机上也想看笔记，最好有中文界面"
    python recommend.py --need "公众号文章存进来" --prefer stable
    python recommend.py --need "长篇写作" --limit 5 --json

Standard library only, same as find.py (which it imports for scoring).
"""
import argparse
import importlib.util
import json
import math
import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent


def _load_find():
    spec = importlib.util.spec_from_file_location("aop_find", _HERE / "find.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


find = _load_find()

QUESTIONS = """先回答两个问题，我再给 3 条：

1. 你要解决的具体场景是什么？（例如「手机上也想看笔记」「把公众号文章存进来」「写作时不被格式打断」）
2. 你更看重哪一点？中文界面 / 上手快 / 稳定省心 / 功能最全

也可以直接把这两点拼成一句话给我，例如：
`--need "手机上同步笔记，要中文界面"`
"""

PREFER_WEIGHTS = {
    "zh": {"zh": 6.0, "maintained": 5, "stars": 0.5},
    "easy": {"zh": 2.0, "maintained": 10, "stars": 1.5},
    "stable": {"zh": 2.0, "maintained": 30, "stars": 1.0},
    "rich": {"zh": 2.0, "maintained": 5, "stars": 2.0},
}


LANGUAGE_PREFERENCE_RE = re.compile(r"中文界面|简体中文|繁体中文|中文版|中文")


def need_capabilities(need, keywords):
    """Map a need sentence onto capability tags using the exported rules.

    Language preference (「中文界面」) is a matter of `--prefer zh`, not a plugin
    capability: strip it first so it does not pull in theme/UI plugins.
    """
    text = LANGUAGE_PREFERENCE_RE.sub(" ", need).lower()
    caps = []
    for cap, terms in (keywords or {}).items():
        if any(find.word_hit(t, text, always_bound_ascii=True) for t in terms.get("cjk", [])) or any(
            find.word_hit(t, text, always_bound_ascii=True) for t in terms.get("ascii", [])
        ):
            caps.append(cap)
    return caps


def human_stars(value):
    try:
        count = int(value or 0)
    except (TypeError, ValueError):
        return "?"
    if count >= 1000:
        return f"{count / 1000:.1f}k"
    return str(count)


def install_hint(plugin):
    pid = plugin.get("plugin_id") or ""
    if pid:
        return f"`{pid}`  ·  obsidian://show-plugin?id={pid}"
    return f"BRAT 或手动安装 `{plugin.get('repo', '')}`"


def explain(plugin):
    zh = plugin.get("zh", "unknown")
    label = find.ZH_LABEL.get(zh, zh)
    evidence = plugin.get("zh_evidence") or ""
    if evidence and evidence != "README 中文":
        label = f"{label}（{evidence}）"
    return label


MOBILE_INTENT_RE = re.compile(r"手机|移动端|ios|android|ipad|平板", re.IGNORECASE)


def caveats(plugin):
    flags = []
    if plugin.get("archived"):
        flags.append("仓库已归档，安装前确认还能用")
    elif plugin.get("stale"):
        flags.append("长期未更新")
    if plugin.get("desktop_only") is True:
        flags.append("仅限桌面端（不支持手机/平板）")
    elif plugin.get("desktop_only") is False:
        flags.append("支持桌面与移动端")
    if plugin.get("tier") == "observe":
        flags.append("观察区新插件，尚未列入主表")
    return flags


def score(plugin, groups, wanted, neighbor_caps, prefer):
    weights = PREFER_WEIGHTS.get(prefer or "", PREFER_WEIGHTS["stable"])
    caps = set(plugin.get("capabilities") or [])
    zh = find.ZH_SCORE.get(plugin.get("zh", "unknown"), 0)
    stars = math.log2(max(1, int(plugin.get("stars") or 0)) + 1)
    rel = find.relevance(plugin, groups)
    curated_bonus = 12 if plugin.get("tier") != "observe" else 0
    tag_points = 60 * len(caps & set(wanted)) + 25 * len(caps & set(neighbor_caps))
    return (
        rel
        + curated_bonus
        + tag_points
        + zh * weights["zh"]
        + find.is_maintained(plugin) * weights["maintained"]
        + stars * weights["stars"],
    )


def load_excluded(exclude_arg="", installed_file=None):
    """Collect plugin ids, names or repos to skip (case-insensitive)."""
    excluded = set()
    if exclude_arg:
        for item in exclude_arg.split(","):
            cleaned = item.strip().lower()
            if cleaned:
                excluded.add(cleaned)
    if installed_file:
        try:
            raw = json.loads(Path(installed_file).read_text(encoding="utf-8"))
            if isinstance(raw, list):
                for item in raw:
                    if isinstance(item, str) and item.strip():
                        excluded.add(item.strip().lower())
        except (OSError, ValueError) as exc:
            print(f"warning: could not read installed file {installed_file}: {exc}", file=sys.stderr)
    return excluded


def _is_excluded(plugin, excluded):
    if not excluded:
        return False
    keys = {
        (plugin.get("plugin_id") or "").strip().lower(),
        (plugin.get("name") or "").strip().lower(),
        (plugin.get("repo") or "").strip().lower(),
    }
    return bool(keys & excluded)


def recommend(need, prefer=None, limit=3, exclude=None, mobile=False):
    data = find.load_index()
    all_plugins = data.get("plugins", [])
    excluded_set = {x.strip().lower() for x in (exclude or ()) if isinstance(x, str) and x.strip()}
    require_mobile = bool(mobile or MOBILE_INTENT_RE.search(need or ""))
    plugins = [
        p for p in all_plugins
        if not _is_excluded(p, excluded_set)
        and not (require_mobile and p.get("desktop_only") is True)
    ]
    excluded_count = len(all_plugins) - len(plugins)
    labels = data.get("capability_labels", {})
    keywords = data.get("capability_keywords", {})
    groups = find.token_groups(need)
    # Chinese needs rarely contain spaces: also match two-character windows so
    # 「长篇写作」can hit a plugin described as 「长篇小说」.
    bigrams = []
    for direct, _syns in groups:
        if not direct.isascii() and len(direct) > 2:
            bigrams.extend((direct[i : i + 2], set()) for i in range(len(direct) - 1))
    seen = {direct for direct, _syns in groups}
    for term, _syns in bigrams:
        if term not in seen:
            seen.add(term)
            groups.append((term, set()))
    wanted = need_capabilities(need, keywords)
    wanted_set = set(wanted)

    candidates = [
        p
        for p in plugins
        if (set(p.get("capabilities") or []) & wanted_set) or find.matches(p, groups)
    ]
    if not candidates:
        # Relax to "any term hits": users describe scenes, not exact terms.
        candidates = [p for p in plugins if any(find.matches(p, [g]) for g in groups)]

    ranked = sorted(candidates, key=lambda p: find.relevance(p, groups), reverse=True)
    anchor = ranked[0] if ranked else None
    anchor_caps = set(anchor.get("capabilities") or []) if anchor else set()
    neighbor_caps = anchor_caps - wanted_set

    ordered = sorted(
        candidates,
        key=lambda p: score(p, groups, wanted, neighbor_caps, prefer),
        reverse=True,
    )
    live = [p for p in ordered if not p.get("archived")]
    top = live[: max(0, limit)]
    alternatives = [p for p in live if p not in top][:4]
    confidence = max(
        [find.relevance(p, groups) for p in candidates] or [0]
    ) if candidates else 0
    return {
        "need": need,
        "prefer": prefer or "",
        "groups": groups,
        "labels": labels,
        "wanted": wanted,
        "confidence": confidence,
        "excluded_count": excluded_count,
        "results": top,
        "alternatives": alternatives,
    }


def render(result):
    need = result["need"]
    labels = result["labels"]
    caps = "、".join(labels.get(c, c) for c in result["wanted"])
    print(f"## 需求：{need}")
    extra = f" · 已跳过 {result['excluded_count']} 个已装/排除插件" if result.get("excluded_count") else ""
    print(f"识别到的能力：{caps or '（未识别，按关键词匹配）'}{extra}\n")
    if not result["wanted"] and result["confidence"] < 10:
        print("（这段需求更像场景，补一句具体痛点或「是否必须中文界面」，排序会更准）\n")

    if not result["results"]:
        print("没有匹配的精选插件。可以放宽说法，或用 `find.py <关键词> --registry` 查官方市场。")
        return

    for index, plugin in enumerate(result["results"], 1):
        print(f"### {index}. [{plugin.get('name','')}](https://github.com/{plugin.get('repo','')})")
        print(f"- 为什么：{plugin.get('description','')}")
        print(f"- 中文支持：{explain(plugin)}")
        print(f"- 安装：{install_hint(plugin)}")
        print(
            f"- 状态：{plugin.get('updated','?')} 更新 · ★ {human_stars(plugin.get('stars'))}"
            f" · {plugin.get('category','')}"
        )
        caps = plugin.get("capabilities") or []
        if caps:
            print(f"- 能力：{'、'.join(labels.get(c, c) for c in caps)}")
        flags = caveats(plugin)
        if flags:
            print(f"- 注意：{'；'.join(flags)}")
        others = [
            p.get("name", "")
            for p in result["results"]
            if p is not plugin and set(p.get("capabilities") or []) & set(caps)
        ][:2]
        if others:
            print(f"- 同类：{'、'.join(others)}")
        print()

    if result["alternatives"]:
        print(
            "备选："
            + "、".join(
                f"[{p.get('name','')}](https://github.com/{p.get('repo','')})"
                for p in result["alternatives"]
            )
        )
    print("\n> 装之前确认插件是否仍在维护；中文支持分 ui（自带中文界面）> docs（中文文档）> listed（仅收录）。")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--need", default="", help="一句话需求，例如「手机上同步笔记」")
    parser.add_argument(
        "--prefer",
        choices=sorted(PREFER_WEIGHTS),
        help="偏好：zh 中文界面 / easy 上手 / stable 稳定 / rich 功能全",
    )
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--mobile", action="store_true", help="排除仅限桌面端（desktop_only=true）的插件")
    parser.add_argument("--exclude", default="", help="逗号分隔要跳过的插件 id、名称或 repo")
    parser.add_argument("--installed-file", default="", help="读取 .obsidian/community-plugins.json 自动跳过已装插件")
    parser.add_argument("--ask", action="store_true", help="只打印要问用户的两个问题")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if args.ask or not args.need.strip() or len(args.need.strip()) < 2:
        print(QUESTIONS)
        return 0

    excluded = load_excluded(args.exclude, args.installed_file or None)
    result = recommend(args.need.strip(), args.prefer, args.limit, exclude=excluded, mobile=args.mobile)
    if args.json:
        payload = {k: v for k, v in result.items() if k != "groups"}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        render(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())