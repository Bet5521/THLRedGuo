"""从上游官方 APK 中提取内置源签名配置，并写入 GitHub Actions 环境。

官方 APK 内的 hongguo.js 已经由上游用 HONGGUO_SIGNING_CONFIG 注入了
真实 id / material。本脚本从 APK 内提取该配置，输出为符合
prepare_official_source.py 要求的多行 GITHUB_ENV 片段。
"""
import base64
import json
import os
import re
import sys
import zipfile
from pathlib import Path

JS_PATH = 'assets/flutter_assets/assets/sources/hongguo.js'
PATTERN = re.compile(r'const builtInConfiguration=\{id:"([^"\r\n]+)",material:"([^"\r\n]+)"\};')


def decode_checked(value: str, expected: int) -> bytes:
    raw = base64.b64decode(value, validate=True)
    if len(raw) != expected or base64.b64encode(raw).decode() != value:
        raise ValueError(f'invalid base64 field (expected {expected} bytes): {value[:8]}...')
    return raw


def extract(apk_path: Path) -> dict:
    with zipfile.ZipFile(apk_path) as archive:
        names = archive.namelist()
        if JS_PATH not in names:
            raise SystemExit(f'APK 缺少 {JS_PATH}')
        javascript = archive.read(JS_PATH).decode('utf-8')
    match = PATTERN.search(javascript)
    if not match:
        raise SystemExit('未找到 builtInConfiguration 声明')
    identifier, material = match.group(1), match.group(2)
    decode_checked(identifier, 9)
    decode_checked(material, 32)
    return {'id': identifier, 'material': material}


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit('usage: extract_official_signing.py <official.apk>')
    configuration = extract(Path(sys.argv[1]))
    env_file = os.environ.get('GITHUB_ENV')
    if not env_file:
        raise SystemExit('此脚本仅用于 GitHub Actions（需要 GITHUB_ENV）')
    with Path(env_file).open('a', encoding='utf-8', newline='\n') as handle:
        handle.write('HONGGUO_SIGNING_CONFIG<<__THL_SIGNING_JSON__\n')
        handle.write(json.dumps(configuration, separators=(',', ':')) + '\n')
        handle.write('__THL_SIGNING_JSON__\n')
    print('已提取官方源签名配置并写入 GITHUB_ENV（值不输出）')


if __name__ == '__main__':
    main()
