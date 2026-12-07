#!/usr/bin/env python3
"""Audit installed Obsidian plugins against the curated Chinese index.

Reads `.obsidian/community-plugins.json` (or a comma-separated list of plugin
ids) and reports:
  1. Maintenance risks (archived / stale plugins)
  2. Capability overlaps (2+ installed plugins sharing the same capability)
  3. Chinese UI upgrade / localization opportunities
  4. Unlisted plugins (present in the vault, absent from plugins.json)

Standard library only, same as find.py and recommend.py.
"""
import argparse
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

_HERE = Path(__file__).resolve().parent


def _load_find():
    spec = importlib.util.spec_from_file_location("aop_find", _HERE / "find.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


find = _load_find()

# Only flag overlap for concrete vertical capabilities within the same category.
OVERLAP_CAPS = {"sync", "canvas", "tasks", "publish", "search", "security", "translation"}


def load_installed_ids(installed_file=None, ids_arg=""):
    """Load installed plugin ids preserving order and deduplicating."""
    seen = set()
    ordered = []

    def _add(val):
        if isinstance(val, str):
            cleaned = val.strip()
            key = cleaned.lower()
            if cleaned and key not in seen:
                seen.add(key)
                ordered.append(cleaned)

    if installed_file:
        raw = json.loads(Path(installed_file).read_text(encoding="utf-8"))
        if isinstance(raw, list):
            for item in raw:
                _add(item)
    if ids_arg:
        for item in ids_arg.split(","):
            _add(item)
    return ordered


def audit(installed_ids, data=None):
    if data is None:
        data = find.load_index()
    plugins = data.get("plugins", [])
    labels = data.get("capability_labels", {})

    by_id = {}
    by_name = {}
    for p in plugins:
        pid = (p.get("plugin_id") or "").strip().lower()
        name = (p.get("name") or "").strip().lower()
        if pid:
            by_id[pid] = p
        if name:
            by_name[name] = p

    matched = []
    unlisted = []
    for raw_id in installed_ids:
        key = raw_id.lower()
        hit = by_id.get(key) or by_name.get(key)
        if hit:
            matched.append(hit)
        else:
            unlisted.append(raw_id)

    risks = [
        p for p in matched
        if p.get("archived") or p.get("stale")
    ]

    cap_groups = defaultdict(list)
    for p in matched:
        cat = p.get("category") or ""
        for cap in p.get("capabilities") or []:
            if cap in OVERLAP_CAPS:
                cap_groups[(cat, cap)].append(p)
    overlaps = [
        {
            "category": cat,
            "capability": cap,
            "label": labels.get(cap, cap),
            "plugins": items,
        }
        for (cat, cap), items in sorted(
            cap_groups.items(),
            key=lambda kv: (-len(kv[1]), kv[0]),
        )
        if len(items) >= 2
    ]

    installed_repos = {(p.get("repo") or "").lower() for p in matched}
    ui_pool = [
        p for p in plugins
        if p.get("zh") == "ui"
        and not p.get("archived")
        and (p.get("repo") or "").lower() not in installed_repos
    ]

    zh_upgrades = []
    for p in matched:
        if p.get("zh") == "ui":
            continue
        p_caps = set(p.get("capabilities") or [])
        p_cat = p.get("category") or ""
        best_alt = None
        if p_caps and p_cat:
            candidates = [
                cand for cand in ui_pool
                if (cand.get("category") or "") == p_cat
                and (set(cand.get("capabilities") or []) & p_caps)
            ]
            if candidates:
                candidates.sort(
                    key=lambda c: (
                        len(set(c.get("capabilities") or []) & p_caps),
                        c.get("tier") != "observe",
                        find.is_maintained(c),
                        int(c.get("stars") or 0),
                    ),
                    reverse=True,
                )
                best_alt = candidates[0]
        zh_upgrades.append({
            "plugin": p,
            "ui_alternative": best_alt,
        })

    return {
        "summary": {
            "total_installed": len(installed_ids),
            "matched_curated": len(matched),
            "unlisted_count": len(unlisted),
            "zh_ui_count": sum(1 for p in matched if p.get("zh") == "ui"),
            "risk_count": len(risks),
            "overlap_count": len(overlaps),
        },
        "risks": risks,
        "overlaps": overlaps,
        "zh_upgrades": zh_upgrades,
        "unlisted": unlisted,
    }


def render(report):
    s = report["summary"]
    print("## Obsidian 已装插件体检报告")
    print(
        f"- 总计：{s['total_installed']} 个 · 命中中文精选：{s['matched_curated']} 个"
        f"（自带中文界面 {s['zh_ui_count']} 个）· 未收录英文/其他：{s['unlisted_count']} 个\n"
    )

    print("### 1. 维护风险（已归档 / 长期未更新）")
    if not report["risks"]:
        print("- 无明显维护风险。\n")
    else:
        for p in report["risks"]:
            tag = "已归档" if p.get("archived") else "长期未更新"
            print(
                f"- **{p.get('name')}**（`{p.get('plugin_id') or p.get('repo')}`）"
                f" — {tag} · 最后更新 {p.get('updated') or '?'}"
            )
        print()

    print("### 2. 同能力重叠（可考虑精简）")
    if not report["overlaps"]:
        print("- 未发现明显功能重叠。\n")
    else:
        for item in report["overlaps"]:
            names = "、".join(p.get("name", "") for p in item["plugins"])
            print(f"- **{item['label']}**（{len(item['plugins'])} 个）：{names}")
        print()

    print("### 3. 中文界面升级与汉化机会")
    if not report["zh_upgrades"]:
        print("- 命中的精选插件均已自带中文界面。\n")
    else:
        for entry in report["zh_upgrades"]:
            p = entry["plugin"]
            alt = entry["ui_alternative"]
            zh_label = find.ZH_LABEL.get(p.get("zh", "unknown"), p.get("zh", ""))
            line = f"- **{p.get('name')}**（当前：{zh_label}）"
            if alt:
                line += f" → 同类中文界面参考：[{alt.get('name')}](https://github.com/{alt.get('repo')})"
            else:
                line += " → 暂无同分类中文界面替代，可按 `I18N_GUIDE.md` 发起汉化 PR"
            print(line)
        print()

    if report["unlisted"]:
        print("### 4. 未在中文精选清单中的已装插件")
        print("以下插件不在 `plugins.json` 中（多为英文主流插件或小众工具），如需补全中文界面，可按 `I18N_GUIDE.md` 发起汉化 PR：")
        print("- " + "、".join(f"`{pid}`" for pid in report["unlisted"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--installed-file",
        default="",
        help="Obsidian 库的 .obsidian/community-plugins.json 路径",
    )
    parser.add_argument(
        "--ids",
        default="",
        help="逗号分隔的已装插件 id 或名称",
    )
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)

    if not args.installed_file and not args.ids.strip():
        parser.error("请提供 --installed-file 或 --ids")

    ids = load_installed_ids(args.installed_file or None, args.ids)
    report = audit(ids)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        render(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
