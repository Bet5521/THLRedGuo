"""verify_source_manifest.py 单元测试（仅标准库）。"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from verify_source_manifest import (
    Check,
    create_skeleton,
    extract_meta,
    is_version_newer,
    load_manifest,
    parse_version,
    run,
    script_filename_from_url,
    validate_manifest_shape,
    validate_script_bytes,
)

SAMPLE_SCRIPT = '''const meta = {
  id: "demo",
  name: "演示源",
  version: "1.2.0",
  features: ["search", "categories"]
};
var spider = { meta: meta };
if (typeof module !== "undefined" && module.exports) module.exports = spider;
'''


def make_manifest(script: bytes = SAMPLE_SCRIPT.encode("utf-8")) -> dict:
    manifest = create_skeleton("demo", "https://example.com/src/demo.js", name="演示源", version="1.2.0")
    manifest["sha256"] = hashlib.sha256(script).hexdigest()
    manifest["features"] = ["search", "categories"]
    return manifest


class VersionTests(unittest.TestCase):
    def test_parse_version(self):
        self.assertEqual(parse_version("1.2.3"), (1, 2, 3, 1, ""))
        self.assertEqual(parse_version("1.1.0-dev.23"), (1, 1, 0, 0, "dev.23"))
        with self.assertRaises(ValueError):
            parse_version("v1.2.3")

    def test_newer_comparison(self):
        self.assertTrue(is_version_newer("1.1.0-dev.24", "1.1.0-dev.23"))
        self.assertTrue(is_version_newer("1.2.0", "1.1.9"))
        self.assertFalse(is_version_newer("1.1.0", "1.1.0"))
        self.assertFalse(is_version_newer("1.1.0-dev.22", "1.1.0-dev.23"))
        self.assertTrue(is_version_newer("1.1.0", "1.1.0-dev.23"))


class UrlTests(unittest.TestCase):
    def test_valid_url(self):
        self.assertEqual(script_filename_from_url("https://example.com/a/demo.js?v=2"), "demo.js")

    def test_invalid_urls(self):
        for url in (
            "https://example.com/a/demo.txt",
            "https://user:pass@example.com/demo.js",
            "ftp://example.com/demo.js",
            "//example.com/demo.js",
            "https://example.com/demo.js?x=1#f",
        ):
            # 带查询/片段的 URL 仍应返回 demo.js
            result = script_filename_from_url(url)
            if url.startswith("https://example.com/demo.js?"):
                self.assertEqual(result, "demo.js")
            else:
                self.assertIsNone(result, url)


class MetaTests(unittest.TestCase):
    def test_extract_meta_first_occurrence(self):
        source = 'const other = { id: "wrong", name: "wrong" };\n' + SAMPLE_SCRIPT
        meta = extract_meta(source)
        self.assertEqual(meta["id"], "wrong")  # 模拟 Flutter 正则取第一处
        self.assertEqual(meta["features"], ["search", "categories"])

    def test_extract_sample(self):
        meta = extract_meta(SAMPLE_SCRIPT)
        self.assertEqual(meta["id"], "demo")
        self.assertEqual(meta["name"], "演示源")
        self.assertEqual(meta["version"], "1.2.0")


class ManifestTests(unittest.TestCase):
    def test_valid_shape(self):
        checks = validate_manifest_shape(make_manifest())
        self.assertTrue(all(c.ok for c in checks), [c.line() for c in checks if not c.ok])

    def test_missing_required(self):
        manifest = make_manifest()
        manifest.pop("sha256")
        checks = validate_manifest_shape(manifest)
        self.assertFalse(next(c for c in checks if "sha256 存在" in c.name).ok)

    def test_bad_url(self):
        manifest = make_manifest()
        manifest["url"] = "https://example.com/a.txt"
        checks = validate_manifest_shape(manifest)
        self.assertFalse(next(c for c in checks if "url 合法" in c.name).ok)


class ScriptTests(unittest.TestCase):
    def test_valid_script(self):
        manifest = make_manifest()
        checks = validate_script_bytes(SAMPLE_SCRIPT.encode("utf-8"), manifest, expected_filename="demo.js")
        self.assertTrue(all(c.ok for c in checks), [c.line() for c in checks if not c.ok])

    def test_wrong_sha256(self):
        manifest = make_manifest()
        manifest["sha256"] = "0" * 64
        checks = validate_script_bytes(SAMPLE_SCRIPT.encode("utf-8"), manifest)
        self.assertFalse(next(c for c in checks if "sha256 与脚本一致" in c.name).ok)

    def test_filename_mismatch(self):
        manifest = make_manifest()
        checks = validate_script_bytes(SAMPLE_SCRIPT.encode("utf-8"), manifest, expected_filename="other.js")
        self.assertFalse(next(c for c in checks if "文件名 ==" in c.name).ok)

    def test_oversized(self):
        manifest = make_manifest()
        checks = validate_script_bytes(b"a" * (4 * 1024 * 1024 + 1), manifest)
        self.assertFalse(next(c for c in checks if "4MB" in c.name).ok)

    def test_invalid_utf8(self):
        manifest = make_manifest()
        checks = validate_script_bytes(b"\xff\xfe\x00", manifest)
        self.assertFalse(next(c for c in checks if "UTF-8" in c.name).ok)


class CliTests(unittest.TestCase):
    def test_init_and_offline_verify(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            script = root / "demo.js"
            script.write_text(SAMPLE_SCRIPT, encoding="utf-8")
            manifest_path = root / "manifest.json"
            self.assertEqual(run(["--init", "--id", "demo", "--url",
                                  "https://example.com/src/demo.js",
                                  "--name", "演示源", "--version", "1.2.0",
                                  "--out", str(manifest_path)]), 0)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["sha256"] = hashlib.sha256(script.read_bytes()).hexdigest()
            manifest["features"] = ["search", "categories"]
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(run(["--manifest", str(manifest_path), "--script", str(script)]), 0)


if __name__ == "__main__":
    unittest.main()
