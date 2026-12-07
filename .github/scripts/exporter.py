"""JSON export utilities and schema validation for plugins.json."""
import json
import os
import re
from datetime import datetime, timezone

from readme_io import (
    BRAT_MARK_RE,
    PLUGIN_ROW_RE,
    markdown_cells,
    strip_freshness_decorations,
)
from scoring import CODE_FENCE_RE, INLINE_CODE_RE

PLUGINS_JSON = "plugins.json"
ZH_CACHE_FILE = ".github/scripts/zh_cache.json"
ZH_CACHE_DAYS = int(os.environ.get("ZH_CACHE_DAYS", "30"))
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
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def _cache_age_days(checked_at, now=None):
    try:
        then = datetime.fromisoformat(checked_at.replace("Z", "+00:00"))
        ref = now if now is not None else datetime.now(timezone.utc)
        return (ref - then).total_seconds() / 86400
    except Exception:
        return 1e9


def _count_cjk_body(text):
    body = INLINE_CODE_RE.sub(" ", CODE_FENCE_RE.sub(" ", text))
    return len(re.findall(r"[\u4e00-\u9fff]", body))


def _row_description(line):
    cells = markdown_cells(line)
    if len(cells) < 3:
        return ""
    desc = strip_freshness_decorations(cells[2]).strip()
    return BRAT_MARK_RE.sub("", desc).strip()


def _observe_rows(observe_text):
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


def validate_plugins_json(path=PLUGINS_JSON):
    """Validate plugins.json schema, date format, capabilities and zh_evidence."""
    issues = []
    if not os.path.exists(path):
        return [f"{path} does not exist"]
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:
        return [f"{path} invalid JSON: {exc}"]
    if data.get("schema_version") != 1:
        issues.append(f"{path}: bad schema_version: {data.get('schema_version')!r}")
    plugins = data.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        return issues + [f"{path}: plugins list empty"]
    if data.get("counts", {}).get("plugins") != len(plugins):
        issues.append(f"{path}: counts.plugins mismatch")
    required = {
        "name", "repo", "author", "category", "tier", "description",
        "capabilities", "updated", "archived", "stale", "stars",
        "zh", "zh_evidence", "in_registry", "plugin_id", "desktop_only",
    }
    bad_dirs = {"node_modules", "dist", "build", "vendor", ".obsidian"}
    for i, p in enumerate(plugins):
        missing = required - set(p)
        if missing:
            issues.append(f"{path} entry {i} missing {sorted(missing)}")
            continue
        if not isinstance(p["capabilities"], list):
            issues.append(f"{path} entry {i} capabilities not list")
        if p["desktop_only"] is not None and not isinstance(p["desktop_only"], bool):
            issues.append(f"{path} entry {i} bad desktop_only: {p['desktop_only']!r}")
        upd = p["updated"]
        if upd and not re.fullmatch(r"\d{4}-\d{2}", upd):
            issues.append(f"{path} entry {i} bad updated: {upd!r}")
        ev = p["zh_evidence"] or ""
        if set(ev.split("/")) & bad_dirs:
            issues.append(f"{path} entry {i} bad zh_evidence: {ev!r}")
    return issues
