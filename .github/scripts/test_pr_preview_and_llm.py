#!/usr/bin/env python3
"""Unit tests for curated.json, LLM description fallback, and PR preview."""

import json
import os
import sys
import unittest
from unittest import mock

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import check_plugins as cp  # noqa: E402
import pr_preview as pp  # noqa: E402


class TestCuratedJson(unittest.TestCase):
    def test_curated_json_loads_non_empty_maps(self):
        self.assertTrue(os.path.exists(cp.CURATED_FILE))
        with open(cp.CURATED_FILE, encoding="utf-8") as f:
            data = json.load(f)
        self.assertIsInstance(data.get("descriptions"), dict)
        self.assertIsInstance(data.get("sections"), dict)
        self.assertGreater(len(data["descriptions"]), 300)
        self.assertGreater(len(data["sections"]), 10)
        self.assertEqual(cp.CURATED_DESC, data["descriptions"])
        self.assertEqual(cp.CURATED_SECTION, data["sections"])


class TestGenerateChineseDesc(unittest.TestCase):
    def test_disabled_by_default(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("ENABLE_LLM_DESC", None)
            self.assertIsNone(cp.generate_chinese_desc("Foo", "English desc"))

    def test_accepts_valid_chinese_response(self):
        fake_resp = mock.Mock(status_code=200)
        fake_resp.json.return_value = {
            "choices": [{"message": {"content": "在侧边栏快速检索并预览库内笔记，支持按标签过滤。"}}]
        }
        with mock.patch.dict(os.environ, {"ENABLE_LLM_DESC": "1", "GITHUB_TOKEN": "tok"}), \
             mock.patch.object(cp.requests, "post", return_value=fake_resp):
            out = cp.generate_chinese_desc("Demo", "Search notes in sidebar", "README text")
        self.assertEqual(out, "在侧边栏快速检索并预览库内笔记，支持按标签过滤。")

    def test_rejects_english_or_remnant_response(self):
        fake_resp = mock.Mock(status_code=200)
        fake_resp.json.return_value = {
            "choices": [{"message": {"content": "Pure English description without Chinese."}}]
        }
        with mock.patch.dict(os.environ, {"ENABLE_LLM_DESC": "1", "GITHUB_TOKEN": "tok"}), \
             mock.patch.object(cp.requests, "post", return_value=fake_resp):
            self.assertIsNone(cp.generate_chinese_desc("Demo", "English desc"))

    def test_degrades_gracefully_on_http_error(self):
        fake_resp = mock.Mock(status_code=429)
        with mock.patch.dict(os.environ, {"ENABLE_LLM_DESC": "1", "GITHUB_TOKEN": "tok"}), \
             mock.patch.object(cp.requests, "post", return_value=fake_resp):
            self.assertIsNone(cp.generate_chinese_desc("Demo", "English desc"))


class TestPrPreview(unittest.TestCase):
    def test_parse_and_render_preview(self):
        diff = "\n".join([
            "+++ b/README.md",
            "+| [Demo Plugin](https://github.com/alice/demo-plugin) | alice | 在侧边栏快速检索并预览笔记。 |",
            "+| [Bad Plugin](https://github.com/bob/bad-plugin) | bob | Pure English only |",
        ])
        rows = pp.parse_added_rows_from_diff(diff)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["repo"], "alice/demo-plugin")

        md = pp.render_preview(
            rows,
            repo_counts={"alice/demo-plugin": 1, "bob/bad-plugin": 2},
            meta_map={"alice/demo-plugin": {"stars": 42, "pushed_at": "2026-11-28T00:00:00Z", "archived": False}},
        )
        self.assertIn(pp.MARKER, md)
        self.assertIn("Demo Plugin", md)
        self.assertIn("✅ 合格", md)
        self.assertIn("⭐ 42", md)
        self.assertIn("❌ `not-chinese`", md)
        self.assertIn("⚠️ 已出现 2 次", md)




class TestSlimmingAndHtmlGuard(unittest.TestCase):
    def test_html_residue_is_rejected(self):
        self.assertEqual(cp.description_problem("<p<b把 Obsidian 变成阅读器。</b"), "html-residue")
        self.assertEqual(cp.description_problem("<strong中文简介</strong"), "html-residue")
        self.assertIsNone(cp.description_problem("针对文本段落首行缩进（含 <br> 自动拆分）的插件。"))

    def test_min_admit_downloads_threshold_configured(self):
        self.assertGreaterEqual(cp.MIN_ADMIT_DOWNLOADS, 50)


if __name__ == "__main__":
    unittest.main()
