#!/usr/bin/env python3
"""Unit tests for check_plugins.py --export and skills/awesome-obsidian-plugins/scripts/find.py."""

import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from unittest import mock

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import check_plugins as cp  # noqa: E402

FIND_PATH = os.path.join(
    REPO_ROOT, "skills", "awesome-obsidian-plugins", "scripts", "find.py"
)
_SPEC = importlib.util.spec_from_file_location("awesome_find", FIND_PATH)
find_mod = importlib.util.module_from_spec(_SPEC)
assert _SPEC and _SPEC.loader
_SPEC.loader.exec_module(find_mod)


def _tree_payload(paths):
    return {"tree": [{"type": "blob", "path": p} for p in paths]}


class TestDetectZhSupport(unittest.TestCase):
    def test_detects_locale_files_including_langs_dir(self):
        for locale_path in ("src/locales/zh-CN.ts", "src/langs/zh.ts"):
            with self.subTest(locale_path=locale_path):
                with mock.patch.object(
                    cp, "gh_get", return_value=_tree_payload([locale_path, "README.md"])
                ):
                    tier, evidence, _ = cp.detect_zh_support("owner/repo")
                self.assertEqual(tier, "ui")
                self.assertEqual(evidence, locale_path)

    def test_ignores_excluded_cli_and_docs_locale_dirs(self):
        tree = _tree_payload(["docs/locales/zh-CN.json", "cli/i18n/zh.json", "README.md"])
        with (
            mock.patch.object(cp, "gh_get", return_value=tree),
            mock.patch.object(cp, "_fetch_raw_readme", return_value="English README only."),
        ):
            tier, evidence, _ = cp.detect_zh_support("owner/repo")
        self.assertEqual(tier, "listed")
        self.assertEqual(evidence, "")

    def test_detects_standalone_chinese_readme_on_english_repo(self):
        tree = _tree_payload(["README.md", "README.zh-CN.md", "src/main.ts"])
        zh_body = "这是一个专门用来测试独立中文说明文档识别的插件说明。" * 12

        def fake_raw(repo, path):
            if path == "README.zh-CN.md":
                return zh_body
            return "English README."

        with (
            mock.patch.object(cp, "gh_get", return_value=tree),
            mock.patch.object(cp, "_fetch_raw_file", side_effect=fake_raw),
        ):
            tier, evidence, cjk = cp.detect_zh_support("ouatis/obsidian-desklamp")
        self.assertEqual(tier, "docs")
        self.assertEqual(evidence, "README.zh-CN.md")
        self.assertGreaterEqual(cjk, cp.README_CJK_BODY_MIN)

    def test_detects_default_chinese_readme(self):
        tree = _tree_payload(["README.md", "src/main.ts"])
        zh_body = "中文主文档正文内容足够长用于通过最小字数阈值检查。" * 12
        with (
            mock.patch.object(cp, "gh_get", return_value=tree),
            mock.patch.object(cp, "_fetch_raw_readme", return_value=zh_body),
        ):
            tier, evidence, cjk = cp.detect_zh_support("owner/repo")
        self.assertEqual(tier, "docs")
        self.assertEqual(evidence, "README 中文")
        self.assertGreaterEqual(cjk, cp.README_CJK_BODY_MIN)

    def test_english_only_returns_listed(self):
        tree = _tree_payload(["README.md", "src/main.ts"])
        with (
            mock.patch.object(cp, "gh_get", return_value=tree),
            mock.patch.object(cp, "_fetch_raw_readme", return_value="English documentation."),
        ):
            tier, evidence, _ = cp.detect_zh_support("owner/repo")
        self.assertEqual(tier, "listed")
        self.assertEqual(evidence, "")

    def test_unreachable_tree_and_readme_returns_unknown(self):
        with (
            mock.patch.object(cp, "gh_get", return_value=None),
            mock.patch.object(cp, "_fetch_raw_readme", return_value=""),
        ):
            tier, evidence, _ = cp.detect_zh_support("owner/repo")
        self.assertEqual(tier, "unknown")
        self.assertEqual(evidence, "")


class TestRefreshZhCache(unittest.TestCase):
    def test_retries_unknown_reuses_fresh_and_prunes_removed(self):
        recent = datetime.now(timezone.utc).isoformat()
        expired = (datetime.now(timezone.utc) - timedelta(days=cp.ZH_CACHE_DAYS + 5)).isoformat()
        cache = {
            "a/fresh-ui": {"zh": "ui", "zh_evidence": "src/zh.ts", "stars": 3, "checked_at": recent},
            "b/recent-unknown": {"zh": "unknown", "zh_evidence": "", "stars": 0, "checked_at": recent},
            "c/expired": {"zh": "listed", "zh_evidence": "", "stars": 1, "checked_at": expired},
            "d/removed": {"zh": "listed", "zh_evidence": "", "stars": 5, "checked_at": recent},
        }
        calls = []

        def fake_detect(repo):
            calls.append(repo)
            return "docs", "README 中文", 300

        with (
            mock.patch.object(cp, "detect_zh_support", side_effect=fake_detect),
            mock.patch.object(cp, "repo_meta", return_value={"stars": 9}),
        ):
            updated = cp._refresh_zh_cache(
                ["a/fresh-ui", "b/recent-unknown", "c/expired"], cache
            )

        self.assertEqual(sorted(calls), ["b/recent-unknown", "c/expired"])
        self.assertNotIn("d/removed", updated)
        self.assertEqual(updated["a/fresh-ui"]["zh"], "ui")
        self.assertEqual(updated["b/recent-unknown"]["zh"], "docs")
        self.assertEqual(updated["b/recent-unknown"]["stars"], 9)


class TestExportPluginsJson(unittest.TestCase):
    README_SAMPLE = (
        "## 原生中文插件\n\n"
        "### 编辑与格式化\n\n"
        "| 插件 | 作者 | 核心功能 |\n"
        "| --- | --- | --- |\n"
        "| [Alpha](https://github.com/u/alpha) | `u` | 编辑测试插件 · 最后更新 2026-12 |\n\n"
        "## 精选中文主题\n"
    )
    OBSERVE_SAMPLE = (
        "| 插件 | 作者 | 核心功能 |\n"
        "| --- | --- | --- |\n"
        "| [Beta](https://github.com/u/beta) | `u` | 观察区插件 · 最后更新 2026-12 |\n"
    )

    def _run_export(self, tmpdir, registry_side_effect):
        readme_p = os.path.join(tmpdir, "README.md")
        observe_p = os.path.join(tmpdir, "OBSERVE.md")
        plugins_p = os.path.join(tmpdir, "plugins.json")
        fresh_p = os.path.join(tmpdir, "freshness_cache.json")
        zh_p = os.path.join(tmpdir, "zh_cache.json")
        with open(readme_p, "w", encoding="utf-8") as f:
            f.write(self.README_SAMPLE)
        with open(observe_p, "w", encoding="utf-8") as f:
            f.write(self.OBSERVE_SAMPLE)
        recent = datetime.now(timezone.utc).isoformat()
        with open(fresh_p, "w", encoding="utf-8") as f:
            json.dump({"u/alpha": {"last_update": "2026-12-01T00:00:00Z"}}, f)
        with open(zh_p, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "u/alpha": {"zh": "ui", "zh_evidence": "src/zh.ts", "stars": 10, "checked_at": recent},
                    "u/beta": {"zh": "listed", "zh_evidence": "", "stars": 1, "checked_at": recent},
                },
                f,
            )
        with (
            mock.patch.object(cp, "README_PATH", readme_p),
            mock.patch.object(cp, "PLUGINS_JSON", plugins_p),
            mock.patch.object(cp, "FRESHNESS_CACHE_FILE", fresh_p),
            mock.patch.object(cp, "ZH_CACHE_FILE", zh_p),
            mock.patch.object(cp, "read_observe_text", return_value=self.OBSERVE_SAMPLE),
            mock.patch.object(cp.requests, "get", side_effect=registry_side_effect),
        ):
            payload = cp.export_plugins_json()
        return payload, plugins_p

    def test_stabilizes_generated_at_writes_lf_and_preserves_registry_on_failure(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            ok_resp = mock.Mock()
            ok_resp.json.return_value = [{"repo": "u/alpha", "id": "alpha-id"}]
            ok_resp.raise_for_status.return_value = None

            p1, plugins_p = self._run_export(tmpdir, lambda *a, **kw: ok_resp)
            self.assertEqual(p1["counts"]["plugins"], 2)
            self.assertTrue(p1["plugins"][0]["in_registry"])
            self.assertEqual(p1["plugins"][0]["plugin_id"], "alpha-id")
            with open(plugins_p, "rb") as f:
                raw = f.read()
            self.assertNotIn(b"\r\n", raw)

            def fail_get(*a, **kw):
                raise cp.requests.exceptions.ConnectionError("network down")

            p2, _ = self._run_export(tmpdir, fail_get)
            self.assertEqual(p2["generated_at"], p1["generated_at"])
            self.assertTrue(p2["plugins"][0]["in_registry"])
            self.assertEqual(p2["plugins"][0]["plugin_id"], "alpha-id")

    def test_raises_when_registry_fails_without_prior_plugins_json(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            def fail_get(*a, **kw):
                raise cp.requests.exceptions.ConnectionError("network down")

            with self.assertRaises(RuntimeError):
                self._run_export(tmpdir, fail_get)


class TestFindScript(unittest.TestCase):
    SAMPLE_INDEX = {
        "source": "https://github.com/PKM-er/awesome-obsidian-zh",
        "generated_at": "2026-12-07T00:00:00+00:00",
        "plugins": [
            {
                "name": "Kanban Helper",
                "repo": "u/kanban-helper",
                "author": "u",
                "category": "任务与日程管理",
                "tier": "listed",
                "description": "使用 kanban 管理项目进度",
                "updated": "2026-11",
                "archived": False,
                "stale": False,
                "stars": 12,
                "zh": "listed",
                "zh_evidence": "",
                "in_registry": True,
                "plugin_id": "kanban-helper",
            },
            {
                "name": "Observe Kanban",
                "repo": "u/observe-kanban",
                "author": "u",
                "category": "新插件观察区",
                "tier": "observe",
                "description": "看板视图插件",
                "updated": "2026-12",
                "archived": False,
                "stale": False,
                "stars": 2,
                "zh": "ui",
                "zh_evidence": "src/zh.ts",
                "in_registry": False,
                "plugin_id": "",
            },
            {
                "name": "Skill Switchboard",
                "repo": "ouatis/obsidian-skill-switchboard",
                "author": "ouatis",
                "category": "AI 辅助",
                "tier": "listed",
                "description": "在 Obsidian 里维护技能，并分发到各 agent 运行时",
                "updated": "2026-12",
                "archived": False,
                "stale": False,
                "stars": 1,
                "zh": "ui",
                "zh_evidence": "src/locales/zh-CN.ts",
                "in_registry": True,
                "plugin_id": "skill-switchboard",
            },
            {
                "name": "Douban",
                "repo": "u/obsidian-douban",
                "author": "u",
                "category": "数据同步与集成",
                "tier": "listed",
                "description": "从豆瓣导入你的书影音数据",
                "updated": "2026-11",
                "archived": False,
                "stale": False,
                "stars": 282,
                "zh": "ui",
                "zh_evidence": "src/zh.ts",
                "in_registry": True,
                "plugin_id": "douban",
            },
            {
                "name": "Calendar Sync",
                "repo": "u/cal-sync",
                "author": "u",
                "category": "数据同步与集成",
                "tier": "listed",
                "description": "双向同步日程与日历事件",
                "updated": "2026-12",
                "archived": False,
                "stale": False,
                "stars": 50,
                "zh": "ui",
                "zh_evidence": "src/zh.ts",
                "in_registry": True,
                "plugin_id": "cal-sync",
            },
        ],
    }

    def test_listed_always_ranks_ahead_of_observe(self):
        groups = find_mod.token_groups("看板")
        hits = [p for p in self.SAMPLE_INDEX["plugins"] if find_mod.matches(p, groups)]
        hits.sort(key=lambda p: find_mod.score(p, groups), reverse=True)
        self.assertEqual([h["name"] for h in hits], ["Kanban Helper", "Observe Kanban"])

    def test_kanban_does_not_match_switchboard_and_sync_excludes_category_noise(self):
        kanban_groups = find_mod.token_groups("看板")
        kanban_names = [
            p["name"] for p in self.SAMPLE_INDEX["plugins"] if find_mod.matches(p, kanban_groups)
        ]
        self.assertNotIn("Skill Switchboard", kanban_names)

        sync_groups = find_mod.token_groups("同步")
        sync_names = [
            p["name"] for p in self.SAMPLE_INDEX["plugins"] if find_mod.matches(p, sync_groups)
        ]
        self.assertNotIn("Douban", sync_names)
        self.assertIn("Calendar Sync", sync_names)

    def test_multi_word_query_uses_and_across_groups(self):
        groups = find_mod.token_groups("日历 同步")
        hits = [p["name"] for p in self.SAMPLE_INDEX["plugins"] if find_mod.matches(p, groups)]
        self.assertEqual(hits, ["Calendar Sync"])

    def test_cli_filters_and_json_output(self):
        buf = io.StringIO()
        with (
            mock.patch.object(find_mod, "load_index", return_value=self.SAMPLE_INDEX),
            redirect_stdout(buf),
        ):
            rc = find_mod.main(["--category", "任务与日程管理", "--zh", "listed", "--tier", "listed", "--json"])
        self.assertEqual(rc, 0)
        out = json.loads(buf.getvalue())
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["plugins"][0]["name"], "Kanban Helper")


if __name__ == "__main__":
    unittest.main()
