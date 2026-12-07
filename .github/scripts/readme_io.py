"""Pure Markdown parsing, formatting, sorting, TOC and validation helpers for README/OBSERVE."""
import os
import re

from scoring import has_cn, parse_github_time

OBSERVE_DOC_HEADING = "# 新插件观察区"
OBSERVE_README_LINK = "> 新收录的插件候选池已移出首页，见 [OBSERVE.md](OBSERVE.md)。"
PLUGIN_SECTION_START = "## 原生中文插件"
PLUGIN_SECTION_END = "## 精选中文主题"
OTHER_TOOLS_SECTION = "### 其他工具"

OBSERVE_SECTION = "### 新插件观察区"
OBSERVE_SECTION_NAME = "新插件观察区"
OBSERVE_NOTE = (
    "> 新收录的插件先在此观察；达到活跃标准后自动转入上方的主题表格，"
    "长期没有动静的自动移出。"
)
OBSERVE_EMPTY_NOTE = "_（暂无观察中的插件）_"
OBSERVE_TABLE_SKELETON = "| 插件 | 作者 | 核心功能 |\n| --- | --- | --- |\n"
OBSERVE_DETAILS_OPEN = "<details>"
OBSERVE_DETAILS_CLOSE = "</details>"
OBSERVE_SUMMARY_LABEL = "展开查看观察中的插件"

PLUGIN_ROW_RE = re.compile(
    r"^\| \[([^\]]+)\]\(https://github\.com/([^/|)]+/[^)|\s]+)\)\s*\|\s*`?([^`|]+)`?\s*\|",
    re.M,
)
PLUGIN_ROW_CELL_RE = re.compile(
    r"\[([^\]]+)\]\(https://github\.com/([^/|)]+/[^)|\s]+)\)"
)

FRESHNESS_MARKER_RE = re.compile(r"\s*\[(已归档|长期未更新)\]\s*$")
FRESHNESS_DATE_RE = re.compile(r"\s*·\s*最后更新\s*(\d{4}-\d{2})")
DESC_MAX_CHARS = int(os.environ.get("DESC_MAX_CHARS", "80"))
DESC_REMNANT_RE = re.compile(r"安装\s*[:：]|当前版本|第三方插件|设置\s*→|生成后替换")
BRAT_MARK_RE = re.compile(r"\s*\[BRAT\]\s*$")


def observe_summary(count):
    return f"<summary>{OBSERVE_SUMMARY_LABEL}（{count}）</summary>"


def observe_doc_skeleton():
    return OBSERVE_DOC_HEADING + "\n\n" + OBSERVE_NOTE + "\n\n" + OBSERVE_EMPTY_NOTE + "\n"


def normalize_observe_doc(text):
    if not text:
        return observe_doc_skeleton()
    if text.startswith(OBSERVE_DOC_HEADING):
        return text if text.endswith("\n") else text + "\n"
    if text.startswith(OBSERVE_SECTION):
        return OBSERVE_DOC_HEADING + text[len(OBSERVE_SECTION):]
    return OBSERVE_DOC_HEADING + "\n\n" + text.lstrip("\n")


def observe_details_header(count):
    return OBSERVE_DETAILS_OPEN + "\n" + observe_summary(count) + "\n\n"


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


def split_row(line):
    """Split a markdown table row into cells, honouring escaped '\\|'."""
    s = line.strip()
    if not (s.startswith("|") and s.endswith("|")):
        return None
    s = s[1:-1].replace("\\|", "\x00")
    return [p.replace("\x00", "|").strip() for p in s.split("|")]


def parse_plugin_rows(readme_text):
    start, end = plugin_section_bounds(readme_text)
    if start is None:
        return []
    section = readme_text[start:end]
    rows = []
    current_section = ""
    for raw in section.splitlines():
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


def parse_plugin_rows_full(readme_text):
    start, end = plugin_section_bounds(readme_text)
    if start is None:
        return []
    section = readme_text[start:end]
    rows = []
    current_section = ""
    for raw in section.splitlines():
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


def observe_document_rows(text):
    wrapped = PLUGIN_SECTION_START + "\n\n" + normalize_observe_doc(text) + "\n" + PLUGIN_SECTION_END
    rows = parse_plugin_rows_full(wrapped)
    for r in rows:
        r["section"] = OBSERVE_SECTION_NAME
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
    before, section, after = text[:start], text[start:end], text[end:]
    lines = section.splitlines(keepends=True)
    sorted_lines = []
    i = 0
    while i < len(lines):
        if i + 1 < len(lines) and markdown_cells(lines[i]) and is_table_separator(lines[i + 1]):
            header, separator = lines[i], lines[i + 1]
            rows = []
            i += 2
            while i < len(lines) and markdown_cells(lines[i]) and not is_table_separator(lines[i]):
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


def observe_section_bounds(text):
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
    if text and text.lstrip().startswith(OBSERVE_DOC_HEADING):
        return observe_document_rows(text)
    return [r for r in parse_plugin_rows_full(text) if r["section"] == OBSERVE_SECTION_NAME]


def remove_rows_by_repo(text, repos):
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
        if text.lstrip().startswith(OBSERVE_DOC_HEADING):
            return observe_doc_skeleton()
        rebuilt = OBSERVE_SECTION + "\n\n" + OBSERVE_NOTE + "\n\n" + OBSERVE_EMPTY_NOTE + "\n\n"
        tail = text[section_end:]
        return text[:section_start] + rebuilt + ("" if tail.startswith("\n") else "\n") + tail
    return text[:section_start] + kept_text + text[section_end:]


def is_broken_desc(desc):
    if not desc:
        return True
    d = desc.strip()
    if "未分类" in d or d.startswith("分类"):
        return True
    if re.search(r"install\s+--", d):
        return True
    if "pip install" in d or "npm install" in d or "npm i " in d:
        return True
    if d.endswith("…") or d.endswith("..."):
        return True
    return False


def strip_freshness_marker(desc):
    if not desc:
        return desc
    return FRESHNESS_MARKER_RE.sub("", desc).strip()


def _format_update_ym(last_update):
    if not last_update:
        return ""
    try:
        return parse_github_time(last_update).strftime("%Y-%m")
    except Exception:
        return ""


def strip_freshness_decorations(desc):
    if not desc:
        return desc
    desc = FRESHNESS_DATE_RE.sub("", desc)
    desc = FRESHNESS_MARKER_RE.sub("", desc)
    return desc.strip()


def description_problem(desc):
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
    desc = strip_freshness_marker(desc)
    if not desc:
        return desc
    if flags.get("archived"):
        return desc + " [已归档]"
    if flags.get("stale"):
        return desc + " [长期未更新]"
    return desc


def decorate_row_freshness(desc, flags):
    if not flags.get("ok"):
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


def ensure_observe_link(readme_text):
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
