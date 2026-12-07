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

    def test_ignores_excluded_cli_docs_and_vendor_locale_dirs(self):
        tree = _tree_payload([
            "docs/locales/zh-CN.json",
            "cli/i18n/zh.json",
            "node_modules/moment/dist/locale/zh-cn.js",
            "dist/i18n/zh.json",
            "vendor/locales/zh-CN.json",
            "README.md",
        ])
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
            # Beta has no freshness cache entry; fallback must extract bare YYYY-MM.
            self.assertEqual(p1["plugins"][1]["updated"], "2026-12")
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

    def test_json_with_registry_fallback_on_miss(self):
        buf = io.StringIO()
        fake_registry = [
            {"id": "rare-tool", "name": "Rare Tool", "author": "x", "repo": "x/rare-tool", "description": "special xyz widget"}
        ]
        with (
            mock.patch.object(find_mod, "load_index", return_value=self.SAMPLE_INDEX),
            mock.patch.object(find_mod, "fetch", return_value=fake_registry),
            redirect_stdout(buf),
        ):
            rc = find_mod.main(["xyz", "--registry", "--json"])
        self.assertEqual(rc, 0)
        out = json.loads(buf.getvalue())
        self.assertEqual(out["count"], 0)
        self.assertEqual(len(out["fallback_registry"]), 1)
        self.assertEqual(out["fallback_registry"][0]["id"], "rare-tool")
        self.assertTrue(out["fallback_registry"][0]["unvetted"])

    def test_exact_name_docs_outranks_synonym_desc_ui(self):
        docs_exact = {
            "name": "PDF Viewer", "repo": "u/pdf-viewer", "author": "u",
            "tier": "listed", "description": "阅读器", "updated": "2026-12",
            "archived": False, "stars": 10, "zh": "docs",
        }
        ui_syn_desc = {
            "name": "Misc Helper", "repo": "u/misc-helper", "author": "u",
            "tier": "listed", "description": "支持批注功能", "updated": "2026-12",
            "archived": False, "stars": 10, "zh": "ui",
        }
        groups = find_mod.token_groups("pdf")
        self.assertGreater(find_mod.score(docs_exact, groups), find_mod.score(ui_syn_desc, groups))

    def test_description_problem_catches_truncated_br_but_allows_closed_br(self):
        self.assertEqual(cp.description_problem("一站式写作套件。<br /"), "html-residue")
        self.assertIsNone(cp.description_problem("支持首行缩进（含 <br> 自动拆分）"))

    def test_build_pr_body_includes_all_rows(self):
        rows = [
            {"name": "A", "repo": "u/a", "author": "u1", "desc": "一", "tier": "auto", "score": 100},
            {"name": "B", "repo": "u/b", "author": "u2", "desc": "二", "tier": "auto", "score": 110},
        ]
        body = cp.build_pr_body(rows)
        self.assertIn("[A](https://github.com/u/a)", body)
        self.assertIn("[B](https://github.com/u/b)", body)


RECOMMEND_PATH = os.path.join(
    REPO_ROOT, "skills", "awesome-obsidian-plugins", "scripts", "recommend.py"
)
_REC_SPEC = importlib.util.spec_from_file_location("awesome_recommend", RECOMMEND_PATH)
rec = importlib.util.module_from_spec(_REC_SPEC)
assert _REC_SPEC and _REC_SPEC.loader
_REC_SPEC.loader.exec_module(rec)

RECOMMEND_INDEX = {
    "capability_labels": {"sync": "同步备份", "writing": "写作辅助"},
    "capability_keywords": {
        "sync": {"cjk": ["同步", "备份", "网盘"], "ascii": ["sync", "backup", "webdav"]},
        "writing": {"cjk": ["写作", "长篇", "章节"], "ascii": ["writing", "novel"]},
    },
    "plugins": [
        {
            "name": "LiveSync",
            "repo": "v/livesync",
            "author": "v",
            "category": "数据同步与集成",
            "tier": "listed",
            "description": "利用自托管服务实现多设备实时同步。",
            "capabilities": ["sync"],
            "updated": "2026-11",
            "archived": False,
            "stale": False,
            "stars": 13000,
            "zh": "docs",
            "zh_evidence": "README_cn.md",
            "in_registry": True,
            "plugin_id": "obsidian-livesync",
        },
        {
            "name": "Nutstore Sync",
            "repo": "nutstore/sync",
            "author": "nutstore",
            "category": "数据同步与集成",
            "tier": "listed",
            "description": "通过 WebDAV 与坚果云双向同步，支持增量同步。",
            "capabilities": ["sync"],
            "updated": "2026-11",
            "archived": False,
            "stale": False,
            "stars": 600,
            "zh": "ui",
            "zh_evidence": "src/i18n/locales/zh.json",
            "in_registry": False,
            "plugin_id": "",
        },
        {
            "name": "Novel Studio",
            "repo": "n/novel",
            "author": "n",
            "category": "学术与写作",
            "tier": "listed",
            "description": "长篇小说写作，章节与字数统计。",
            "capabilities": ["writing"],
            "updated": "2026-10",
            "archived": False,
            "stale": False,
            "stars": 900,
            "zh": "ui",
            "zh_evidence": "langs/zh-CN.json",
            "in_registry": True,
            "plugin_id": "novel-studio",
        },
        {
            "name": "LAN Sync",
            "repo": "s/lan-sync",
            "author": "s",
            "category": "数据同步与集成",
            "tier": "listed",
            "description": "局域网内两台设备直接同步，无需云盘。",
            "capabilities": ["sync"],
            "updated": "2026-09",
            "archived": False,
            "stale": False,
            "stars": 40,
            "zh": "listed",
            "zh_evidence": "",
            "in_registry": True,
            "plugin_id": "lan-sync",
        },
        {
            "name": "Old Sync",
            "repo": "o/old-sync",
            "author": "o",
            "category": "数据同步与集成",
            "tier": "listed",
            "description": "同步到旧网盘，已停止维护。",
            "capabilities": ["sync"],
            "updated": "2023-01",
            "archived": True,
            "stale": True,
            "stars": 5000,
            "zh": "listed",
            "zh_evidence": "",
            "in_registry": True,
            "plugin_id": "old-sync",
        },
    ],
}


class TestCapabilities(unittest.TestCase):
    def test_tags_sync_and_writing_rows(self):
        self.assertEqual(cp.derive_capabilities("X", "同步到坚果云，支持备份。"), ["sync"])
        self.assertIn("writing", cp.derive_capabilities("Y", "长篇小说写作与章节管理。"))

    def test_ascii_tags_match_on_word_boundaries(self):
        self.assertEqual(cp.derive_capabilities("Plain", "纯文本编辑"), [])
        self.assertEqual(cp.derive_capabilities("Main", "main branch helper"), [])
        self.assertIn("ai", cp.derive_capabilities("Chat", "AI 对话与提示词"))

    def test_export_writes_capabilities_and_counts(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            ok_resp = mock.Mock()
            ok_resp.json.return_value = [{"repo": "u/alpha", "id": "alpha-id"}]
            ok_resp.raise_for_status.return_value = None
            readme_p = os.path.join(tmpdir, "README.md")
            observe_p = os.path.join(tmpdir, "OBSERVE.md")
            with open(readme_p, "w", encoding="utf-8") as f:
                f.write(TestExportPluginsJson.README_SAMPLE)
            with open(observe_p, "w", encoding="utf-8") as f:
                f.write(TestExportPluginsJson.OBSERVE_SAMPLE)
            recent = datetime.now(timezone.utc).isoformat()
            fresh_p = os.path.join(tmpdir, "freshness_cache.json")
            zh_p = os.path.join(tmpdir, "zh_cache.json")
            with open(fresh_p, "w", encoding="utf-8") as f:
                json.dump({}, f)
            with open(zh_p, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "u/alpha": {"zh": "ui", "zh_evidence": "zh.ts", "stars": 1, "checked_at": recent},
                        "u/beta": {"zh": "listed", "zh_evidence": "", "stars": 1, "checked_at": recent},
                    },
                    f,
                )
            with (
                mock.patch.object(cp, "README_PATH", readme_p),
                mock.patch.object(cp, "PLUGINS_JSON", os.path.join(tmpdir, "plugins.json")),
                mock.patch.object(cp, "FRESHNESS_CACHE_FILE", fresh_p),
                mock.patch.object(cp, "ZH_CACHE_FILE", zh_p),
                mock.patch.object(cp, "read_observe_text", return_value=TestExportPluginsJson.OBSERVE_SAMPLE),
                mock.patch.object(cp.requests, "get", return_value=ok_resp),
            ):
                payload = cp.export_plugins_json()
            self.assertIn("capabilities", payload["plugins"][0])
            self.assertIsInstance(payload["plugins"][0]["capabilities"], list)
            self.assertEqual(set(payload["capability_counts"]), set(cp.CAPABILITY_LABELS))
            self.assertIn("dev", payload["plugins"][0]["capabilities"])
            self.assertEqual(payload["capability_labels"]["dev"], "开发调试")
            self.assertIn("cjk", payload["capability_keywords"]["dev"])


class TestRecommendScript(unittest.TestCase):
    def _run(self, argv):
        buf = io.StringIO()
        with (
            mock.patch.object(rec.find, "load_index", return_value=RECOMMEND_INDEX),
            redirect_stdout(buf),
        ):
            rc = rec.main(argv)
        return rc, buf.getvalue()

    def test_ask_prints_the_two_questions(self):
        rc, out = self._run(["--ask"])
        self.assertEqual(rc, 0)
        self.assertIn("先回答两个问题", out)
        self.assertIn("具体场景", out)
        self.assertIn("中文界面", out)

    def test_short_need_falls_back_to_questions(self):
        rc, out = self._run(["--need", "板"])
        self.assertEqual(rc, 0)
        self.assertIn("先回答两个问题", out)

    def test_need_returns_three_candidates_with_install_and_reason(self):
        rc, out = self._run(["--need", "手机上同步笔记"])
        self.assertEqual(rc, 0)
        self.assertIn("### 1.", out)
        self.assertIn("### 2.", out)
        self.assertIn("### 3.", out)
        self.assertIn("为什么", out)
        self.assertIn("安装", out)
        self.assertNotIn("Old Sync", out)  # archived entries never recommended

    def test_alternatives_skip_archived_entries(self):
        result = rec.recommend("手机上同步笔记", None, 3)
        names = [p["name"] for p in result["results"] + result["alternatives"]]
        self.assertNotIn("Old Sync", names)

    def test_prefer_zh_puts_chinese_ui_first(self):
        with mock.patch.object(rec.find, "load_index", return_value=RECOMMEND_INDEX):
            result = rec.recommend("手机上同步笔记", "zh", 3)
        names = [p["name"] for p in result["results"]]
        self.assertEqual(names[0], "Nutstore Sync")
        self.assertNotIn("Old Sync", names)

    def test_recommend_json_payload(self):
        rc, out = self._run(["--need", "长篇写作", "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertEqual(data["need"], "长篇写作")
        self.assertTrue(data["results"])
        self.assertEqual(data["labels"]["writing"], "写作辅助")
        self.assertNotIn("groups", data)

    def test_validate_plugins_json_catches_bad_updated_and_vendor_evidence(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            good_p = os.path.join(tmpdir, "good.json")
            with open("plugins.json", encoding="utf-8") as f:
                payload = json.load(f)
            with open(good_p, "w", encoding="utf-8") as f:
                json.dump(payload, f)
            self.assertEqual(cp.validate_plugins_json(good_p), [])

            bad_p = os.path.join(tmpdir, "bad.json")
            payload["plugins"][0]["updated"] = "最后更新 2026-12"
            payload["plugins"][0]["zh_evidence"] = "node_modules/moment/zh.js"
            with open(bad_p, "w", encoding="utf-8") as f:
                json.dump(payload, f)
            issues = cp.validate_plugins_json(bad_p)
            self.assertEqual(len(issues), 2)

    def test_recommend_excludes_installed_by_flag_and_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            installed_p = os.path.join(tmpdir, "community-plugins.json")
            with open(installed_p, "w", encoding="utf-8") as f:
                json.dump(["obsidian-livesync"], f)
            rc, out = self._run([
                "--need", "手机上同步笔记",
                "--exclude", "Nutstore Sync",
                "--installed-file", installed_p,
                "--json",
            ])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        names = [p["name"] for p in data["results"] + data["alternatives"]]
        self.assertNotIn("LiveSync", names)
        self.assertNotIn("Nutstore Sync", names)
        self.assertEqual(data["excluded_count"], 2)

    def test_curated_zh_overrides_applied_in_export(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            ok_resp = mock.Mock()
            ok_resp.json.return_value = [{"repo": "u/alpha", "id": "alpha-id"}]
            ok_resp.raise_for_status.return_value = None
            readme_p = os.path.join(tmpdir, "README.md")
            with open(readme_p, "w", encoding="utf-8") as f:
                f.write(TestExportPluginsJson.README_SAMPLE)
            recent = datetime.now(timezone.utc).isoformat()
            fresh_p = os.path.join(tmpdir, "freshness_cache.json")
            zh_p = os.path.join(tmpdir, "zh_cache.json")
            with open(fresh_p, "w", encoding="utf-8") as f:
                json.dump({}, f)
            with open(zh_p, "w", encoding="utf-8") as f:
                json.dump({"u/alpha": {"zh": "listed", "zh_evidence": "", "stars": 5, "checked_at": recent}}, f)
            with (
                mock.patch.object(cp, "README_PATH", readme_p),
                mock.patch.object(cp, "PLUGINS_JSON", os.path.join(tmpdir, "plugins.json")),
                mock.patch.object(cp, "FRESHNESS_CACHE_FILE", fresh_p),
                mock.patch.object(cp, "ZH_CACHE_FILE", zh_p),
                mock.patch.object(cp, "read_observe_text", return_value=""),
                mock.patch.object(cp, "CURATED_ZH", {"u/alpha": {"zh": "ui", "zh_evidence": "curated: 原生中文界面"}}),
                mock.patch.object(cp.requests, "get", return_value=ok_resp),
            ):
                payload = cp.export_plugins_json()
            self.assertEqual(payload["plugins"][0]["zh"], "ui")
            self.assertEqual(payload["plugins"][0]["zh_evidence"], "curated: 原生中文界面")

    def test_mobile_filters_and_audit_report(self):
        audit_path = os.path.join(
            REPO_ROOT, "skills", "awesome-obsidian-plugins", "scripts", "audit.py"
        )
        audit_spec = importlib.util.spec_from_file_location("awesome_audit", audit_path)
        audit_mod = importlib.util.module_from_spec(audit_spec)
        assert audit_spec and audit_spec.loader
        audit_spec.loader.exec_module(audit_mod)

        index_with_platform = {
            "capability_labels": {"sync": "同步备份", "writing": "写作辅助"},
            "capability_keywords": RECOMMEND_INDEX["capability_keywords"],
            "plugins": [
                {**RECOMMEND_INDEX["plugins"][0], "desktop_only": False},
                {**RECOMMEND_INDEX["plugins"][1], "desktop_only": True},
                {**RECOMMEND_INDEX["plugins"][2], "desktop_only": False},
                {**RECOMMEND_INDEX["plugins"][3], "desktop_only": False},
                {**RECOMMEND_INDEX["plugins"][4], "desktop_only": False},
            ],
        }

        buf = io.StringIO()
        with (
            mock.patch.object(find_mod, "load_index", return_value=index_with_platform),
            redirect_stdout(buf),
        ):
            rc = find_mod.main(["同步", "--mobile", "--json"])
        self.assertEqual(rc, 0)
        find_names = [p["name"] for p in json.loads(buf.getvalue())["plugins"]]
        self.assertNotIn("Nutstore Sync", find_names)
        self.assertIn("LiveSync", find_names)

        buf2 = io.StringIO()
        with (
            mock.patch.object(rec.find, "load_index", return_value=index_with_platform),
            redirect_stdout(buf2),
        ):
            rc2 = rec.main(["--need", "手机上同步笔记", "--json"])
        self.assertEqual(rc2, 0)
        rec_names = [p["name"] for p in json.loads(buf2.getvalue())["results"]]
        self.assertNotIn("Nutstore Sync", rec_names)

        report = audit_mod.audit(
            ["obsidian-livesync", "lan-sync", "old-sync", "templater-obsidian"],
            data=index_with_platform,
        )
        self.assertEqual(report["summary"]["total_installed"], 4)
        self.assertEqual(report["summary"]["matched_curated"], 3)
        self.assertEqual(report["summary"]["unlisted_count"], 1)
        self.assertEqual(report["summary"]["risk_count"], 1)
        self.assertEqual(report["summary"]["overlap_count"], 1)
        self.assertEqual(report["unlisted"], ["templater-obsidian"])

    def test_refresh_zh_cache_backfills_desktop_only_without_rechecking_zh(self):
        recent = datetime.now(timezone.utc).isoformat()
        cache = {
            "a/fresh-missing-platform": {
                "zh": "ui", "zh_evidence": "src/zh.ts", "stars": 5, "checked_at": recent,
            },
        }
        with (
            mock.patch.object(cp, "detect_zh_support", side_effect=AssertionError("should not re-detect zh")),
            mock.patch.object(cp, "repo_meta", side_effect=AssertionError("should not call repo_meta")),
            mock.patch.object(cp, "_fetch_manifest_desktop_only", return_value=False) as m_manifest,
        ):
            updated = cp._refresh_zh_cache(["a/fresh-missing-platform"], cache)
        m_manifest.assert_called_once_with("a/fresh-missing-platform")
        self.assertIs(updated["a/fresh-missing-platform"]["desktop_only"], False)


if __name__ == "__main__":
    unittest.main()
