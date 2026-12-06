#!/usr/bin/env python3
"""校验 THLRedLook 远程数据源清单与脚本（仅使用 Python 标准库）。

用法见 docs/INDEPENDENT_API_GUIDE.md。退出码：0 全部通过，1 存在失败项。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

MAX_SCRIPT_BYTES = 4 * 1024 * 1024
REQUIRED_FIELDS = ("schemaVersion", "id", "name", "version", "url", "sha256", "updatedAt")
ID_RE = re.compile(r"^[a-z0-9_]{1,64}$")
VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
# 与 Flutter 端导入时一致的正则：取源码中第一处字面量
META_ID_RE = re.compile(r"""id:\s*["']([^"']+)["']""")
META_NAME_RE = re.compile(r"""name:\s*["']([^"']+)["']""")
META_VERSION_RE = re.compile(r"""version:\s*["']([^"']+)["']""")
META_FEATURES_RE = re.compile(r"""features:\s*\[([^\]]*)\]""")


@dataclass
class Check:
    name: str
    ok: bool
    detail: str

    def line(self) -> str:
        mark = "PASS" if self.ok else "FAIL"
        return f"[{mark}] {self.name}: {self.detail}"


def load_manifest(path: str | Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError("清单根节点必须是 JSON 对象")
    return data


def parse_version(value: str) -> tuple:
    """返回可比较的版本元组；遵循 SemVer：正式版高于同版本 prerelease。"""
    match = VERSION_RE.match(value or "")
    if not match:
        raise ValueError(f"非法版本号: {value!r}")
    major, minor, patch, pre = match.groups()
    # 第 4 位：正式版=1，预发布=0，保证 1.1.0 > 1.1.0-dev.23
    return (int(major), int(minor), int(patch), 0 if pre else 1, pre or "")


def is_version_newer(a: str, b: str) -> bool:
    """a 是否严格新于 b。"""
    return parse_version(a) > parse_version(b)


def script_filename_from_url(url: str) -> str | None:
    """校验 URL 并返回脚本文件名；非法返回 None。"""
    try:
        parsed = urllib.parse.urlsplit(url)
    except ValueError:
        return None
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    if parsed.username or parsed.password:
        return None
    path = urllib.parse.unquote(parsed.path)
    name = path.rsplit("/", 1)[-1]
    if not name.lower().endswith(".js"):
        return None
    if any(ch in name for ch in '<>:"/\\|?*'):
        return None
    if len(name) > 180:
        return None
    return name


def extract_meta(source: str) -> dict[str, Any]:
    """模拟 Flutter 端导入时的正则元数据提取（取第一处命中）。"""
    result: dict[str, Any] = {}
    for key, pattern in (
        ("id", META_ID_RE),
        ("name", META_NAME_RE),
        ("version", META_VERSION_RE),
    ):
        match = pattern.search(source)
        if match:
            result[key] = match.group(1)
    feature_match = META_FEATURES_RE.search(source)
    if feature_match:
        result["features"] = [
            item.strip().strip("\"'")
            for item in feature_match.group(1).split(",")
            if item.strip()
        ]
    return result


def validate_manifest_shape(manifest: dict[str, Any]) -> list[Check]:
    checks: list[Check] = []
    for field in REQUIRED_FIELDS:
        checks.append(Check(
            f"字段 {field} 存在",
            field in manifest and manifest[field] not in (None, ""),
            f"值={manifest.get(field)!r}",
        ))

    if manifest.get("schemaVersion") != 1:
        checks.append(Check("schemaVersion == 1", False,
                            f"实际={manifest.get('schemaVersion')!r}"))
    else:
        checks.append(Check("schemaVersion == 1", True, "1"))

    source_id = manifest.get("id")
    checks.append(Check("id 合法", isinstance(source_id, str) and bool(ID_RE.match(source_id or "")),
                        f"id={source_id!r}"))

    for field in ("version", "minAppVersion"):
        value = manifest.get(field)
        if value is None:
            continue
        try:
            parse_version(value)
            checks.append(Check(f"{field} 语义化版本", True, value))
        except ValueError as exc:
            checks.append(Check(f"{field} 语义化版本", False, str(exc)))

    url = manifest.get("url")
    filename = script_filename_from_url(url) if isinstance(url, str) else None
    checks.append(Check("url 合法且以 .js 结尾", filename is not None, f"url={url!r}"))

    digest = manifest.get("sha256")
    checks.append(Check("sha256 格式", isinstance(digest, str) and bool(SHA256_RE.match(digest or "")),
                        f"sha256={digest!r}"))

    for field in ("features", "changelog"):
        value = manifest.get(field)
        if value is None:
            continue
        checks.append(Check(f"{field} 为字符串数组",
                            isinstance(value, list) and all(isinstance(x, str) for x in value),
                            f"条目数={len(value) if isinstance(value, list) else 'N/A'}"))
    return checks


def validate_script_bytes(
    data: bytes,
    manifest: dict[str, Any],
    *,
    expected_filename: str | None = None,
) -> list[Check]:
    checks: list[Check] = []

    checks.append(Check("脚本体积 ≤ 4MB", len(data) <= MAX_SCRIPT_BYTES,
                        f"实际 {len(data)} 字节"))

    try:
        source = data.decode("utf-8")
        checks.append(Check("脚本 UTF-8 可解码", True, f"{len(source)} 字符"))
    except UnicodeDecodeError as exc:
        checks.append(Check("脚本 UTF-8 可解码", False, str(exc)))
        return checks

    digest = hashlib.sha256(data).hexdigest()
    declared = manifest.get("sha256")
    checks.append(Check("sha256 与脚本一致", digest == declared,
                        f"实际={digest} 清单={declared}"))

    meta = extract_meta(source)
    for field in ("id", "name", "version"):
        checks.append(Check(f"meta.{field} 与清单一致",
                            meta.get(field) == manifest.get(field),
                            f"脚本={meta.get(field)!r} 清单={manifest.get(field)!r}"))

    declared_features = manifest.get("features")
    if declared_features is not None:
        checks.append(Check("meta.features 与清单一致",
                            meta.get("features") == declared_features,
                            f"脚本={meta.get('features')!r} 清单={declared_features!r}"))

    if expected_filename:
        expected = f"{meta.get('id')}.js"
        checks.append(Check("文件名 == meta.id + .js（tvOS 自动激活）",
                            expected_filename == expected,
                            f"URL 文件名={expected_filename!r} 期望={expected!r}"))
    return checks


def fetch_script(url: str, timeout: int = 20) -> tuple[bytes, str | None]:
    """返回 (字节, 错误说明)。"""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 THLRedLook-manifest-verifier/1.0"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        status = response.status
        if not 200 <= status < 300:
            raise ValueError(f"HTTP {status}")
        return response.read(), None


def create_skeleton(source_id: str, url: str, *, name: str | None = None,
                    version: str | None = None) -> dict[str, Any]:
    if not ID_RE.match(source_id):
        raise ValueError(f"非法 id: {source_id!r}")
    if not script_filename_from_url(url):
        raise ValueError(f"非法脚本 URL: {url!r}")
    return {
        "schemaVersion": 1,
        "id": source_id,
        "name": name or source_id,
        "version": version or "1.0.0",
        "url": url,
        "sha256": "0" * 64,
        "updatedAt": "2026-01-01T00:00:00Z",
        "features": [],
        "changelog": [],
    }


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", help="清单 JSON 路径")
    parser.add_argument("--script", help="本地脚本文件（离线校验）")
    parser.add_argument("--fetch", action="store_true", help="从清单 url 在线拉取脚本校验")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    parser.add_argument("--init", action="store_true", help="生成清单骨架")
    parser.add_argument("--id", help="--init 用：数据源 id")
    parser.add_argument("--url", help="--init 用：脚本 URL")
    parser.add_argument("--name", help="--init 用：展示名")
    parser.add_argument("--version", help="--init 用：版本号")
    parser.add_argument("--out", help="--init 用：输出路径")
    args = parser.parse_args(argv)

    if args.init:
        if not args.id or not args.url or not args.out:
            parser.error("--init 需要 --id / --url / --out")
        try:
            skeleton = create_skeleton(args.id, args.url, name=args.name, version=args.version)
            out = Path(args.out)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(skeleton, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except ValueError as exc:
            print(f"FAIL 生成骨架: {exc}", file=sys.stderr)
            return 1
        print(f"已生成 {out}（sha256 为占位值，请填入真实哈希）")
        return 0

    if not args.manifest:
        parser.error("需要 --manifest（或使用 --init）")

    try:
        manifest = load_manifest(args.manifest)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL 读取清单: {exc}", file=sys.stderr)
        return 1

    checks = validate_manifest_shape(manifest)

    if args.script or args.fetch:
        filename = script_filename_from_url(str(manifest.get("url", "")))
        try:
            if args.script:
                data = Path(args.script).read_bytes()
            else:
                data, _ = fetch_script(str(manifest["url"]))
            checks.extend(validate_script_bytes(data, manifest, expected_filename=filename))
        except Exception as exc:  # noqa: BLE001 - CLI 工具需汇总所有异常
            checks.append(Check("读取脚本", False, f"{type(exc).__name__}: {exc}"))

    failed = [c for c in checks if not c.ok]
    if args.json:
        print(json.dumps({"ok": not failed, "checks": [asdict(c) for c in checks]},
                         ensure_ascii=False, indent=2))
    else:
        for check in checks:
            print(check.line())
        print(f"\n结果：{len(checks) - len(failed)}/{len(checks)} 通过")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(run())
