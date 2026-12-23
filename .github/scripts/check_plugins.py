#!/usr/bin/env python3
"""Scan the official Obsidian plugin list for Chinese-relevant plugins.

Modularized CLI facade:
  - capabilities.py : capability taxonomy and tag derivation
  - scoring.py      : Chinese-signal scoring, classification and lifecycle rules
  - readme_io.py    : pure README/OBSERVE Markdown parsing, TOC and validation
  - exporter.py     : JSON helpers and plugins.json schema validation

Modes:
  (default)          fetch official list + cache diff, score candidates, write outputs
  --apply-readme     edit README.md / OBSERVE.md from scan env vars (no network)
  --cleanup-readme   dedupe, re-file 其他工具, scrub broken descriptions, regenerate TOC
  --freshness-readme append [已归档]/[长期未更新] and '最后更新 YYYY-MM' badges
  --validate         validate README.md, OBSERVE.md and plugins.json (CI gate)
  --export           write plugins.json from README/OBSERVE + curated + caches
  --skip-stale       skip dormancy report
"""
import base64
import json
import os
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from capabilities import (
    CAPABILITY_KEYWORDS,
    CAPABILITY_LABELS,
    _capability_hit,  # noqa: F401
    derive_capabilities,
)
from exporter import (
    OBSERVE_SECTION_LABEL,
    PLUGINS_JSON,
    ZH_CACHE_DAYS,
    ZH_CACHE_FILE,
    ZH_KNOWN_TIERS,
    ZH_README_RE,
    ZH_TIERS,
    _cache_age_days as _exporter_cache_age_days,
    _count_cjk_body,
    _load_json_file,
    _observe_rows,
    _row_description,
    _write_json_file,
    validate_plugins_json,
)
from readme_io import (
    BRAT_MARK_RE,  # noqa: F401
    DESC_MAX_CHARS,  # noqa: F401
    DESC_REMNANT_RE,  # noqa: F401
    FRESHNESS_DATE_RE,
    FRESHNESS_MARKER_RE,  # noqa: F401
    OBSERVE_DETAILS_CLOSE,
    OBSERVE_DETAILS_OPEN,  # noqa: F401
    OBSERVE_DOC_HEADING,
    OBSERVE_EMPTY_NOTE,
    OBSERVE_NOTE,
    OBSERVE_README_LINK,  # noqa: F401
    OBSERVE_SECTION,
    OBSERVE_SECTION_NAME,
    OBSERVE_SUMMARY_LABEL,  # noqa: F401
    OBSERVE_TABLE_SKELETON,
    OTHER_TOOLS_SECTION,
    PLUGIN_ROW_CELL_RE,
    PLUGIN_ROW_RE,  # noqa: F401
    PLUGIN_SECTION_END,
    PLUGIN_SECTION_START,
    _format_update_ym,
    append_freshness_marker,
    apply_toc,
    decorate_row_freshness,
    dedupe_plugin_rows,
    description_problem,
    ensure_observe_link,
    find_unmanaged_observe_rows,  # noqa: F401
    find_unmanaged_rows,  # noqa: F401
    generate_toc,  # noqa: F401
    is_broken_desc,
    is_table_separator,
    make_anchor,  # noqa: F401
    markdown_cells,  # noqa: F401
    normalize_observe_doc,
    observe_details_header,
    observe_doc_skeleton,  # noqa: F401
    observe_document_rows,
    observe_section_bounds,
    observe_summary,  # noqa: F401
    parse_current_plugins,
    parse_observe_rows,
    parse_plugin_rows,
    parse_plugin_rows_full,
    plugin_section_bounds,
    remove_rows_by_repo,
    sort_plugin_tables_by_author,
    split_row,
    strip_freshness_decorations,
    strip_freshness_marker,  # noqa: F401
    table_author_sort_key,  # noqa: F401
    validate_observe,
    validate_readme,
)
from scoring import (
    CH_TOPICS,  # noqa: F401
    CLASSIFY_PRIORITY,  # noqa: F401
    CN_CITIES,  # noqa: F401
    CN_MARK_RE,  # noqa: F401
    CN_SIGNAL_WEIGHTS,  # noqa: F401
    CODE_FENCE_RE,  # noqa: F401
    INLINE_CODE_RE,  # noqa: F401
    KANA_RE,  # noqa: F401
    README_CJK_BODY_MIN,
    REVIEWED_TAIL_RE,  # noqa: F401
    SECTION_KEYWORDS,  # noqa: F401
    clean_desc,
    classify_section,
    collect_signals,
    compute_scores,
    decide_missing_repo_action,
    decide_stale,
    extract_chinese_summary,  # noqa: F401
    follow_repo_rename,
    has_cn,
    observe_last_activity_days,
    observe_repo_listed,
    outside_code,  # noqa: F401
    parse_github_time,
    readme_zh_evidence,
    zhconv,  # noqa: F401
)

COMMUNITY_URL = "https://raw.githubusercontent.com/obsidianmd/obsidian-releases/master/community-plugins.json"
CACHE_FILE = ".github/scripts/checked_plugins.json"
DENY_FILE = ".github/scripts/denylist.json"
PR_BODY_FILE = ".github/pr-body.md"
NEEDS_DESC_FILE = ".github/needs-desc.md"
README_PATH = "README.md"
OBSERVE_PATH = "OBSERVE.md"
FRESHNESS_CACHE_FILE = ".github/scripts/freshness_cache.json"
FRESHNESS_CACHE_DAYS = int(os.environ.get("FRESHNESS_CACHE_DAYS", "7"))
_FRESH_LOCK = threading.Lock()

STALE_DAYS = int(os.environ.get("STALE_DAYS", "365"))
HTTP_TIMEOUT = int(os.environ.get("HTTP_TIMEOUT", "30"))
STALE_HTTP_TIMEOUT = int(os.environ.get("STALE_HTTP_TIMEOUT", "10"))
STALE_CHECK_WORKERS = int(os.environ.get("STALE_CHECK_WORKERS", "12"))
MIN_CN_SCORE = int(os.environ.get("MIN_CN_SCORE", "35"))
AUTO_TOTAL_SCORE = int(os.environ.get("AUTO_TOTAL_SCORE", "100"))
MIN_QUALITY_SCORE = int(os.environ.get("MIN_QUALITY_SCORE", "20"))

OBSERVE_PROMOTE_STARS = int(os.environ.get("OBSERVE_PROMOTE_STARS", "5"))
OBSERVE_PROMOTE_DOWNLOADS = int(os.environ.get("OBSERVE_PROMOTE_DOWNLOADS", "500"))
OBSERVE_MIN_AGE_DAYS = int(os.environ.get("OBSERVE_MIN_AGE_DAYS", "30"))
OBSERVE_EXPIRE_DAYS = int(os.environ.get("OBSERVE_EXPIRE_DAYS", "120"))
OBSERVE_EXPIRE_MIN_STARS = int(os.environ.get("OBSERVE_EXPIRE_MIN_STARS", "3"))
OBSERVE_EXPIRE_MIN_DOWNLOADS = int(os.environ.get("OBSERVE_EXPIRE_MIN_DOWNLOADS", "200"))
OBSERVE_EXPIRE_INACTIVE_DAYS = 180
MIN_ADMIT_DOWNLOADS = int(os.environ.get("MIN_ADMIT_DOWNLOADS", "50"))

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
API_HEADERS = {"Authorization": f"Bearer {GITHUB_TOKEN}"} if GITHUB_TOKEN else {}
LOCALE_NAME_RE = re.compile(r"^zh[\-]?(cn|tw|hant|hans|hk)?\.")

CURATED_FILE = os.path.join(_SCRIPT_DIR, "curated.json")
LLM_DEFAULT_URL = "https://models.github.ai/inference/chat/completions"
LLM_DEFAULT_MODEL = "openai/gpt-4o-mini"


def utcnow():
    return datetime.now(timezone.utc)


def _cache_age_days(checked_at):
    return _exporter_cache_age_days(checked_at, now=utcnow())


def _load_curated(path=CURATED_FILE):
    """Load curated Chinese descriptions, pinned sections and zh overrides."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        descs = data.get("descriptions") if isinstance(data, dict) else {}
        secs = data.get("sections") if isinstance(data, dict) else {}
        zh_ov = data.get("zh_overrides") if isinstance(data, dict) else {}
        return (
            descs if isinstance(descs, dict) else {},
            secs if isinstance(secs, dict) else {},
            zh_ov if isinstance(zh_ov, dict) else {},
        )
    except Exception as exc:
        print(f"warning: could not load {path}: {exc}", file=sys.stderr)
        return {}, {}, {}


CURATED_DESC, CURATED_SECTION, CURATED_ZH = _load_curated()


# --------------------------------------------------------------------------
# File I/O wrappers honoring README_PATH / OBSERVE_PATH globals
# --------------------------------------------------------------------------

def read_observe_text():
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
        status = getattr(getattr(e, "response", None), "status_code", None)
        auth = "GITHUB_TOKEN set" if GITHUB_TOKEN else "GITHUB_TOKEN absent (unauthenticated)"
        print(f"WARN: request failed for {url}: {e} [HTTP {status}, {auth}]", file=sys.stderr)
        API_FAILURES.append(url)
        return None


def verify_api_auth(context=""):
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
    print(f"GitHub API auth OK{where}: {remaining} core requests remaining", file=sys.stderr)
    if remaining is not None and remaining < 100:
        print(f"ERROR: only {remaining} GitHub API requests left{where}. A scan of", file=sys.stderr)
        print("the backlog needs several hundred; running now would mark plugins as", file=sys.stderr)
        print("checked without reading them. Wait for the hourly reset. Aborting", file=sys.stderr)
        print("before any README change.", file=sys.stderr)
        sys.exit(1)


# --------------------------------------------------------------------------
# Curated-aware README transformations
# --------------------------------------------------------------------------

def generate_chinese_desc(name, raw_desc, readme_text=None, max_len=60):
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
        content = body.get("choices", [{}])[0].get("message", {}).get("content", "")
    except Exception as exc:
        print(f"llm-desc: request failed for {name}: {exc}", file=sys.stderr)
        return None

    text_out = re.sub(r"\s+", " ", (content or "").strip())
    text_out = text_out.strip("\"\'「」『』` ").replace("|", "、")
    if len(text_out) > max_len:
        text_out = text_out[:max_len].rstrip("，,、；;：: ")
    if description_problem(text_out):
        return None
    return text_out


def clean_desc_for_readme(desc, readme_text=None, max_len=60, name=None):
    if name and name in CURATED_DESC:
        return CURATED_DESC[name].replace("|", "\\|")[:max_len]
    text = clean_desc(desc, readme_text, max_len=max_len)
    if is_broken_desc(text):
        return "[描述待补充]"
    return text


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

    lines = block.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if is_table_separator(line):
            insert_pos = section_start + sum(len(l) for l in lines[: i + 1])
            return text[:insert_pos] + new_rows + text[insert_pos:]

    skeleton = "| 插件 | 作者 | 核心功能 |\n| --- | --- | --- |\n"
    header_end = text.find("\n", section_start)
    if header_end == -1 or header_end + 1 > section_end:
        return text[:section_end] + "\n" + skeleton + new_rows + text[section_end:]
    insert_pos = header_end + 1
    return text[:insert_pos] + "\n" + skeleton + new_rows + text[insert_pos:]


def append_rows_to_observe(text, rows):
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

    lines = block.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if is_table_separator(line):
            insert_pos = section_start + sum(len(l) for l in lines[: i + 1])
            return text[:insert_pos] + new_rows + text[insert_pos:]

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


def reorganize_sections(text):
    start, end = plugin_section_bounds(text)
    if start is None:
        return text
    head, body, after = text[:start], text[start:end], text[end:]
    first = body.find("\n### ")
    if first == -1:
        return text
    preamble = body[:first]
    sections_block = body[first + 1:]
    rows = parse_plugin_rows_full(text)
    for r in rows:
        if r["section"] == "其他工具":
            t = CURATED_SECTION.get(r["name"]) or classify_section(r["name"], r["desc"])
            if t and t != "其他工具":
                r["section"] = t
    headings = [ln[4:].strip() for ln in sections_block.splitlines() if ln.startswith("### ")]
    for r in rows:
        if r["section"] and r["section"] not in headings:
            headings.append(r["section"])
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
                out.append(f'| [{r["name"]}](https://github.com/{r["repo"]}) | `{r["author"]}` | {desc} |\n')
            out.append("\n" + OBSERVE_DETAILS_CLOSE + "\n\n")
            continue
        if not items:
            if h == "其他工具":
                out.append(f"### {h}\n\n_（暂无未分类条目）_\n\n")
            continue
        out.append(f"### {h}\n\n")
        out.append("| 插件 | 作者 | 核心功能 |\n")
        out.append("| --- | --- | --- |\n")
        for r in sorted(items, key=lambda x: (x["author"].casefold(), x["name"].casefold())):
            desc = r["desc"].replace("|", "\\|")
            out.append(f'| [{r["name"]}](https://github.com/{r["repo"]}) | `{r["author"]}` | {desc} |\n')
        out.append("\n")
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
                    out.append(f'| [{name}](https://github.com/{repo}) | `{author}` | {desc} |\n')
                    continue
                if curated is not None:
                    base = strip_freshness_decorations(cur)
                    if base != curated:
                        suffix = cur[len(base):] if cur.startswith(base) else ""
                        out.append(f'| [{name}](https://github.com/{repo}) | `{author}` | {curated}{suffix} |\n')
                        continue
        out.append(line)
    return "".join(out)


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


def sort_observe_document(text):
    """Sort OBSERVE.md's author tables. The file has no section markers of
    its own, so it is wrapped in the README's for the sort and unwrapped."""
    wrapped = sort_plugin_tables_by_author(
        PLUGIN_SECTION_START + "\n\n" + normalize_observe_doc(text) + "\n" + PLUGIN_SECTION_END
    )
    start, end = plugin_section_bounds(wrapped)
    section = wrapped[start:end][len(PLUGIN_SECTION_START):].lstrip("\n")
    return normalize_observe_doc(section.rstrip() + "\n")


def clean_observe_document(text):
    text = dedupe_plugin_rows(text)
    text = clean_all_descriptions(text)
    return sort_observe_document(text)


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
# GitHub repo metadata & scoring wrappers
# --------------------------------------------------------------------------

def has_locale_file(repo):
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
    session = create_retry_session(timeout=HTTP_TIMEOUT)
    try:
        r = session.get(f"https://api.github.com/repos/{repo}", headers=API_HEADERS, timeout=HTTP_TIMEOUT)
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
    data = gh_get(f"https://api.github.com/repos/{repo}/releases?per_page=5")
    if not isinstance(data, list):
        return None, 0
    downloads = sum(a.get("download_count", 0) for r in data for a in r.get("assets", []))
    published = data[0].get("published_at") if data else None
    return published, downloads


def classify_tier(cn, q, first_run):
    if cn < MIN_CN_SCORE:
        return None
    if not first_run and (cn + q) >= AUTO_TOTAL_SCORE and q >= MIN_QUALITY_SCORE:
        return "auto"
    return "review"


def decide_observe_action(meta, downloads, cutoff):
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


def evaluate_observe_zone(rows, registry_repos=None):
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


# --------------------------------------------------------------------------
# Freshness & caches
# --------------------------------------------------------------------------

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


def get_repo_freshness(repo, cutoff=None):
    repo = repo.rstrip("/")
    if cutoff is None:
        cutoff = utcnow() - timedelta(days=STALE_DAYS)
    with _FRESH_LOCK:
        cache = load_freshness_cache()
        cached = cache.get(repo)
        if cached and cached.get("checked_at") and "full_name" in cached:
            try:
                age = (utcnow() - parse_github_time(cached["checked_at"])).days
            except Exception:
                age = 999
            if age <= FRESHNESS_CACHE_DAYS:
                return {k: cached.get(k, False) for k in ("archived", "stale", "last_update", "ok", "full_name")}
    meta = repo_meta(repo)
    if not meta:
        flags = {"archived": False, "stale": False, "last_update": "", "ok": False, "full_name": ""}
    else:
        published, _ = repo_releases(repo)
        flags = {
            "archived": bool(meta.get("archived")),
            "stale": bool(decide_stale(meta, published, cutoff)),
            "last_update": published or meta.get("pushed_at", ""),
            "ok": True,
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
    with open(README_PATH, encoding="utf-8") as f:
        text = f.read()
    observe_text = read_observe_text() or ""
    rows = parse_plugin_rows_full(text) + observe_document_rows(observe_text)
    if not rows:
        return
    verify_api_auth("freshness")
    cutoff = utcnow() - timedelta(days=STALE_DAYS)
    repos = {r["repo"] for r in rows}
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

    def _rewrite_lines(lines_iter, label_prefix=""):
        rewritten = []
        for line in lines_iter:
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
                            print(f"{label_prefix}rename conflict: {repo} -> {moved} (row already present, left as is)", file=sys.stderr)
                        else:
                            print(f"{label_prefix}followed rename: {repo} -> {moved}", file=sys.stderr)
                            repo = moved
                            author = f"`{moved.split('/')[0]}`"
                            seen.add(target)
                    desc = decorate_row_freshness(cells[2].strip(), flags).replace("|", "\\|")
                    line = f'| [{name}](https://github.com/{repo}) | {author} | {desc} |\n'
            rewritten.append(line)
        return "".join(rewritten)

    # A followed rename rewrites the author cell where the row stands, which
    # can leave the row out of author order. The recheck's cleanup sorts every
    # author table and reports each row it moves as drift (#56), so sort here
    # as well; tables that are already in order come out unchanged.
    start, end = plugin_section_bounds(text)
    readme_out = text[:start] + _rewrite_lines(text[start:end].splitlines(keepends=True)) + text[end:]
    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(sort_plugin_tables_by_author(readme_out))
    if observe_text:
        wrapped = PLUGIN_SECTION_START + "\n\n" + normalize_observe_doc(observe_text) + "\n" + PLUGIN_SECTION_END
        ws, we = plugin_section_bounds(wrapped)
        observe_section = wrapped[ws:we][len(PLUGIN_SECTION_START):].lstrip("\n")
        observe_out = _rewrite_lines(observe_section.splitlines(keepends=True), label_prefix="observe ")
        write_observe_text(sort_observe_document(observe_out.rstrip() + "\n"))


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
# Outputs, scan & apply flows
# --------------------------------------------------------------------------

def write_needs_desc_report(needs_desc):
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
    observe_rows = observe_rows or []
    promote_rows = promote_rows or []
    drop_repos = drop_repos or []
    needs_desc = needs_desc or []
    near_miss = near_miss or []
    has_review = bool(has_review or observe_rows)
    content_changed = bool(add_rows or observe_rows or promote_rows or drop_repos)
    auto_merge_ready = content_changed and not first_run and not has_review
    write_needs_desc_report(needs_desc)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary and (needs_desc or near_miss):
        with open(summary, "a", encoding="utf-8") as f:
            if needs_desc:
                f.write("### 待人工写简介的候选\n\n")
                f.write("| 插件 | 仓库 | 问题 | 上游描述 |\n| --- | --- | --- | --- |\n")
                for r in needs_desc:
                    f.write(f"| {r['name']} | {r['repo']} | {r['problem']} | {r.get('raw', '')} |\n")
                f.write("\n")
            if near_miss:
                f.write("### 有中文但评分不够的候选\n\n")
                f.write("| 插件 | 仓库 | cn | q | stars |\n| --- | --- | --- | --- | --- |\n")
                for r in near_miss:
                    f.write(f"| {r['name']} | {r['repo']} | {r['cn']} | {r['q']} | {r['stars']} |\n")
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
        "add": add_rows, "observe": observe_rows, "promote": promote_rows,
        "drop": drop_repos, "stale": dormant_rows, "needs_desc": needs_desc,
        "near_miss": near_miss, "content_changed": content_changed,
        "cache_changed": cache_changed, "first_run": first_run,
        "has_review": has_review, "auto_merge_ready": auto_merge_ready,
    }, ensure_ascii=False, indent=2))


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
        main_readme = f.read()
    existing = parse_current_plugins(main_readme)
    denied = load_denylist()
    cutoff = utcnow() - timedelta(days=STALE_DAYS)

    checked = load_checked()
    all_ids = {p["id"] for p in all_plugins}
    checked &= all_ids
    first_run = len(checked) == 0
    new_ids = all_ids - checked if not first_run else all_ids

    new_plugins = [p for p in all_plugins if p["id"] in new_ids]
    print(f"known={len(checked)} new={len(new_plugins)}" + (" (full scan on first run)" if first_run else ""), file=sys.stderr)

    candidates, needs_desc, near_miss = [], [], []
    parked_ids = set()
    scanned = 0
    for p in new_plugins:
        repo = p.get("repo", "")
        if not repo or "/" not in repo or repo.lower() in existing or repo.lower() in denied:
            continue
        name, author, desc = p.get("name", ""), p.get("author", ""), p.get("description", "")
        readme_text = None
        if not (has_cn(name) or has_cn(author) or has_cn(desc)):
            readme_text = fetch_readme_text(repo)
            if not readme_zh_evidence(readme_text):
                continue
        scanned += 1
        meta = repo_meta(repo)
        if not meta:
            continue
        if readme_text is None:
            readme_text = fetch_readme_text(repo)
        owner_id = meta["full_name"].split("/")[0]
        zh_rule = readme_zh_evidence(readme_text)
        signals = collect_signals(
            p, meta, author_location(owner_id), has_locale_file(repo),
            bool(readme_text and has_cn(readme_text)), bool(zh_rule),
        )
        cn, q = compute_scores(signals, meta["stars"], 0, None)
        if cn < MIN_CN_SCORE:
            if zh_rule:
                near_miss.append({"name": name, "repo": repo, "cn": cn, "q": q, "stars": meta["stars"]})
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
        author_id = meta["full_name"].split("/")[0]
        base_desc = clean_desc_for_readme(desc, readme_text, name=name)
        problem = description_problem(base_desc)
        if problem:
            ai_desc = generate_chinese_desc(name, desc, readme_text)
            if ai_desc and not description_problem(ai_desc):
                base_desc = ai_desc
                problem = None
        if problem:
            needs_desc.append({
                "name": name, "repo": repo, "author": author_id,
                "problem": problem, "raw": (desc or "").strip()[:60],
            })
            parked_ids.add(p["id"])
            continue
        candidates.append({
            "name": name, "repo": repo, "author": author_id,
            "desc": append_freshness_marker(base_desc, {
                "archived": bool(meta.get("archived")),
                "stale": bool(decide_stale(meta, published, cutoff)),
                "last_update": published or meta.get("pushed_at", ""),
                "ok": True,
            }),
            "cn": cn, "q": q, "tier": tier, "signals": sorted(signals),
        })

    candidates.sort(key=lambda c: (-c["cn"] - c["q"], c["repo"].casefold()))
    unshippable = [c for c in candidates if "[描述待补充]" in c["desc"]]
    if unshippable:
        print(f"skipped {len(unshippable)} candidate(s) with no usable description: " + ", ".join(c["repo"] for c in unshippable), file=sys.stderr)
    candidates = [c for c in candidates if "[描述待补充]" not in c["desc"]]
    add_rows = [{"name": c["name"], "repo": c["repo"], "author": c["author"], "desc": c["desc"], "tier": c["tier"], "score": c["cn"] + c["q"]} for c in candidates if c["tier"] == "auto"]
    observe_rows = [{"name": c["name"], "repo": c["repo"], "author": c["author"], "desc": c["desc"], "tier": "review", "score": c["cn"] + c["q"]} for c in candidates if c["tier"] == "review"]

    registry_repos = {p["repo"].casefold() for p in all_plugins if p.get("repo")}
    observe_text = read_observe_text()
    if observe_text is None:
        observe_text = main_readme
    promote_rows, drop_repos = evaluate_observe_zone(parse_observe_rows(observe_text), registry_repos)
    has_review = bool(observe_rows)

    dormant = find_stale_plugins(main_readme) if not skip_stale else []
    dormant_rows = [{
        "name": s["name"], "repo": s["repo"], "full_name": s["full_name"],
        "author": s["author"], "section": s["section"],
        "last_update": s["last_update"], "html_url": s["html_url"],
    } for s in dormant]

    if API_FAILURES:
        print(f"ERROR: {len(API_FAILURES)} GitHub API call(s) failed during this scan.", file=sys.stderr)
        print("Persisting it would cache those plugins as checked without having read", file=sys.stderr)
        print("them, and would drop their backlog rows. Aborting before any change; retry", file=sys.stderr)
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
    add_rows = json.loads(os.environ.get("ADD_ROWS", "[]"))
    observe_rows = json.loads(os.environ.get("OBSERVE_ROWS", "[]"))
    promote_rows = json.loads(os.environ.get("PROMOTE_ROWS", "[]"))
    drop_repos = json.loads(os.environ.get("DROP_REPOS", "[]"))
    promote_repos = [r.get("repo", "") for r in promote_rows if r.get("repo")]
    with open(README_PATH, encoding="utf-8") as f:
        text = f.read()

    observe_text = read_observe_text()
    if observe_text is None:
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
# Machine-readable index export (plugins.json)
# --------------------------------------------------------------------------

def _scan_repo_tree_for_zh(repo):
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
    return _scan_repo_tree_for_zh(repo)[0]


def _fetch_raw_file(repo, path):
    try:
        r = requests.get(f"https://raw.githubusercontent.com/{repo}/HEAD/{path}", timeout=HTTP_TIMEOUT)
    except Exception:
        return ""
    if r.status_code == 200 and r.text.strip():
        return r.text
    return ""


def _fetch_raw_readme(repo):
    for name in ("README.md", "readme.md", "Readme.md", "README.MD"):
        text = _fetch_raw_file(repo, name)
        if text:
            return text
    return ""


def _fetch_manifest_desktop_only(repo):
    """Read isDesktopOnly from raw manifest.json without spending API quota."""
    raw = _fetch_raw_file(repo, "manifest.json")
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except Exception:
        return None
    val = data.get("isDesktopOnly") if isinstance(data, dict) else None
    return val if isinstance(val, bool) else None


def detect_zh_support(repo):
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
    entry = dict(cache_entry or {})
    if (
        not force
        and entry.get("zh") in ZH_KNOWN_TIERS
        and _cache_age_days(entry.get("checked_at", "")) < ZH_CACHE_DAYS
    ):
        if "desktop_only" not in entry:
            entry["desktop_only"] = _fetch_manifest_desktop_only(repo)
        return repo, entry
    zh, evidence, cjk = detect_zh_support(repo)
    meta = repo_meta(repo) or {}
    desktop_only = _fetch_manifest_desktop_only(repo)
    if desktop_only is None and "desktop_only" in entry:
        desktop_only = entry["desktop_only"]
    entry.update({
        "zh": zh, "zh_evidence": evidence, "zh_cjk": cjk,
        "stars": meta.get("stars", 0) or 0,
        "desktop_only": desktop_only,
        "checked_at": utcnow().isoformat(),
    })
    return repo, entry


def _refresh_zh_cache(repos, cache, force=False):
    repo_set = set(repos)
    cache = {k: v for k, v in cache.items() if k in repo_set} if repo_set else dict(cache)
    stale = [
        r for r in repos
        if force
        or cache.get(r, {}).get("zh") not in ZH_KNOWN_TIERS
        or _cache_age_days(cache.get(r, {}).get("checked_at", "")) >= ZH_CACHE_DAYS
        or "desktop_only" not in cache.get(r, {})
    ]
    if stale:
        print(f"zh-cache: refreshing {len(stale)}/{len(repos)} repos", file=sys.stderr)
        workers = min(8, max(1, len(stale)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(_zh_worker, repo, cache.get(repo, {}), force): repo for repo in stale}
            for fut in as_completed(futures):
                repo = futures[fut]
                try:
                    _, entry = fut.result()
                except Exception as exc:
                    print(f"zh-cache: {repo} failed: {exc}", file=sys.stderr)
                    entry = {"zh": "unknown", "zh_evidence": "", "stars": 0, "checked_at": utcnow().isoformat()}
                cache[repo] = entry
    return dict(sorted(cache.items(), key=lambda kv: kv[0].lower()))


def _stabilize_generated_at(payload):
    old = _load_json_file(PLUGINS_JSON, None)
    body = {k: v for k, v in payload.items() if k != "generated_at"}
    if isinstance(old, dict):
        old_at = old.pop("generated_at", "")
        if old_at and old == body:
            payload["generated_at"] = old_at
            return
    payload["generated_at"] = utcnow().replace(microsecond=0).isoformat()


def export_plugins_json(refresh_zh=False):
    with open(README_PATH, encoding="utf-8") as f:
        readme_text = f.read()
    rows = parse_plugin_rows(readme_text) + _observe_rows(read_observe_text())

    freshness = _load_json_file(FRESHNESS_CACHE_FILE, {})
    zh_cache = _load_json_file(ZH_CACHE_FILE, {})
    zh_cache = _refresh_zh_cache([r["repo"] for r in rows], zh_cache, force=refresh_zh)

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
            print("export: preserving prior in_registry/plugin_id values", file=sys.stderr)
        else:
            raise RuntimeError("registry fetch failed and no prior plugins.json available")
    by_repo = {f"https://github.com/{p['repo']}".lower(): p for p in registry if p.get("repo")}
    zh_overrides_ci = {k.lower(): v for k, v in (CURATED_ZH or {}).items() if isinstance(v, dict)}

    categories = []
    plugins = []
    for row in rows:
        key = f"https://github.com/{row['repo']}".lower()
        if registry_ok:
            reg = by_repo.get(key, {})
            in_registry, plugin_id = bool(reg), reg.get("id", "")
        else:
            prev = old_by_repo.get(row["repo"].lower(), {})
            in_registry, plugin_id = bool(prev.get("in_registry")), prev.get("plugin_id", "")
        fresh = freshness.get(row["repo"], {}) or {}
        zh = zh_cache.get(row["repo"], {}) or {}
        zh_tier = zh.get("zh", "unknown")
        zh_evidence = zh.get("zh_evidence", "")
        override = zh_overrides_ci.get(row["repo"].lower())
        if override and override.get("zh") in ZH_KNOWN_TIERS:
            zh_tier = override["zh"]
            zh_evidence = override.get("zh_evidence", zh_evidence)

        last_update = fresh.get("last_update", "")
        ym = _format_update_ym(last_update) if last_update else ""
        if not ym:
            m = FRESHNESS_DATE_RE.search(row["line"])
            ym = m.group(1) if m else ""
        desktop_only = zh.get("desktop_only")
        if desktop_only is None:
            prev_desktop = old_by_repo.get(row["repo"].lower(), {}).get("desktop_only")
            if isinstance(prev_desktop, bool):
                desktop_only = prev_desktop
        category = row["section"] or "未分类"
        if category != OBSERVE_SECTION_LABEL and category not in categories:
            categories.append(category)
        description = _row_description(row["line"])
        plugins.append({
            "name": row["name"], "repo": row["repo"], "author": row["author"],
            "category": category,
            "tier": "observe" if category == OBSERVE_SECTION_LABEL else "listed",
            "description": description,
            "capabilities": derive_capabilities(row["name"], description),
            "updated": ym,
            "archived": bool(fresh.get("archived")),
            "stale": bool(fresh.get("stale")),
            "stars": int(zh.get("stars", 0) or 0),
            "zh": zh_tier,
            "zh_evidence": zh_evidence,
            "in_registry": in_registry,
            "plugin_id": plugin_id,
            "desktop_only": desktop_only,
        })

    counts = {"plugins": len(plugins), "categories": len(categories)}
    for tier in ZH_TIERS:
        counts[f"zh_{tier}"] = sum(1 for p in plugins if p["zh"] == tier)
    counts["in_registry"] = sum(1 for p in plugins if p["in_registry"])
    counts["mobile_ready"] = sum(1 for p in plugins if p["desktop_only"] is False)
    counts["desktop_only"] = sum(1 for p in plugins if p["desktop_only"] is True)
    capability_counts = {cap: sum(1 for p in plugins if cap in p["capabilities"]) for cap in CAPABILITY_LABELS}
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
        if os.path.exists(PLUGINS_JSON):
            issues.extend(validate_plugins_json(PLUGINS_JSON))
        if issues:
            print("README validation FAILED:")
            for i in issues:
                print(" - " + i)
            sys.exit(1)
        print("README and plugins.json validation passed.")
    else:
        run_scan(skip_stale="--skip-stale" in args)


if __name__ == "__main__":
    main()
