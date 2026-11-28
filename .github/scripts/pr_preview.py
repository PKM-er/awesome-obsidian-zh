#!/usr/bin/env python3
"""Generate a Markdown review preview for PRs that add rows to README.md or OBSERVE.md."""

import argparse
import os
import re
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import check_plugins as cp  # noqa: E402

MARKER = "<!-- awesome-obsidian-zh-pr-preview -->"
ROW_RE = re.compile(
    r"^\|\s*\[([^\]]+)\]\((https?://github\.com/([^/\s)]+/[^/\s)#?]+))[^)]*\)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|"
)


def parse_added_rows_from_diff(diff_text):
    """Extract newly added plugin table rows from a unified git diff."""
    rows = []
    seen = set()
    for line in (diff_text or "").splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue
        body = line[1:].strip()
        m = ROW_RE.match(body)
        if not m:
            continue
        name = m.group(1).strip()
        url = m.group(2).strip()
        repo = m.group(3).rstrip("/").removesuffix(".git")
        author = m.group(4).strip()
        desc = m.group(5).strip()
        key = repo.casefold()
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "name": name,
            "url": url,
            "repo": repo,
            "author": author,
            "desc": desc,
        })
    return rows


def count_repo_occurrences(readme_text, observe_text):
    """Count how many times each GitHub repo appears across README.md and OBSERVE.md."""
    counts = {}
    for text in (readme_text or "", observe_text or ""):
        for line in text.splitlines():
            m = ROW_RE.match(line.strip())
            if m:
                key = m.group(3).rstrip("/").removesuffix(".git").casefold()
                counts[key] = counts.get(key, 0) + 1
    return counts


def render_preview(rows, repo_counts=None, meta_map=None):
    """Render a compact Markdown summary table for PR review."""
    if not rows:
        return ""
    repo_counts = repo_counts or {}
    meta_map = meta_map or {}
    lines = [
        MARKER,
        f"### PR 插件条目自动预检（新增 {len(rows)} 条）",
        "",
        "| 插件 | 仓库 | 简介检查 | 重复检查 | 仓库状态 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        prob = cp.description_problem(r["desc"])
        clean_len = len(cp.strip_freshness_decorations(r["desc"]).strip())
        desc_status = f"✅ 合格（{clean_len} 字）" if not prob else f"❌ `{prob}`（{clean_len} 字）"

        occ = repo_counts.get(r["repo"].casefold(), 1)
        dup_status = "✅ 无重复" if occ <= 1 else f"⚠️ 已出现 {occ} 次"

        meta = meta_map.get(r["repo"].casefold())
        if meta:
            pushed = (meta.get("pushed_at") or "")[:10]
            arch = " · 已归档" if meta.get("archived") else ""
            meta_status = f"⭐ {meta.get('stars', 0)} · 更新 {pushed}{arch}"
        else:
            meta_status = "—"

        lines.append(
            f"| {r['name']} | [{r['repo']}]({r['url']}) | {desc_status} | {dup_status} | {meta_status} |"
        )
    lines.append("")
    return "\n".join(lines)


def get_pr_diff(base_ref):
    """Run git diff against origin/<base_ref> (falling back to HEAD~1)."""
    for target in (f"origin/{base_ref}...HEAD", f"{base_ref}...HEAD", "HEAD~1...HEAD"):
        proc = subprocess.run(
            ["git", "diff", "-U0", target, "--", "README.md", "OBSERVE.md"],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            return proc.stdout
    return ""


def main():
    parser = argparse.ArgumentParser(description="Preview newly added plugin rows in a PR.")
    parser.add_argument("--base", default="main", help="Base branch name for git diff.")
    parser.add_argument("--diff-file", help="Read unified diff from file instead of git.")
    parser.add_argument("--fetch-meta", action="store_true", help="Fetch live GitHub stars/push date.")
    args = parser.parse_args()

    if args.diff_file:
        with open(args.diff_file, encoding="utf-8") as f:
            diff_text = f.read()
    else:
        diff_text = get_pr_diff(args.base)

    rows = parse_added_rows_from_diff(diff_text)
    if not rows:
        return 0

    readme_text = open("README.md", encoding="utf-8").read() if os.path.exists("README.md") else ""
    observe_text = open("OBSERVE.md", encoding="utf-8").read() if os.path.exists("OBSERVE.md") else ""
    counts = count_repo_occurrences(readme_text, observe_text)

    meta_map = {}
    if args.fetch_meta:
        for r in rows:
            meta = cp.repo_meta(r["repo"])
            if meta:
                meta_map[r["repo"].casefold()] = meta

    print(render_preview(rows, repo_counts=counts, meta_map=meta_map))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
