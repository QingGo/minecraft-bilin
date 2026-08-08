"""Phase 0：从 Mojang 官方获取语言数据。

26.2 起语言文件分裂分发：
- en_us（默认语言）内置在 client.jar
- 其余语言（含 zh_cn）通过 version.json 的 assetIndex 指向的资源 CDN
  （sha1 校验）

用法：
    python src/fetch_jar.py                # 最新稳定版
    python src/fetch_jar.py --version 26.2
    python src/fetch_jar.py --dry-run      # 只打印版本与 URL，不下载

产出 _export/：
    en_us.json  zh_cn.json  manifest.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

VERSION_MANIFEST_URL = (
    "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
)

ROOT = Path(__file__).resolve().parent.parent
EXPORT_DIR = ROOT / "_export"

LANG_PREFIX = "minecraft/lang/"
TARGET_LANGS = ("en_us", "zh_cn")


def _fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_latest_release() -> str:
    """读取 version_manifest_v2.json → latest.release。"""
    manifest = _fetch_json(VERSION_MANIFEST_URL)
    return manifest["latest"]["release"]


def get_version_info(version: str) -> dict:
    manifest = _fetch_json(VERSION_MANIFEST_URL)
    for entry in manifest["versions"]:
        if entry["id"] == version:
            return _fetch_json(entry["url"])
    sys.exit("版本 %s 不在官方版本清单中" % version)


def get_asset_index(version: str) -> dict:
    info = get_version_info(version)
    return _fetch_json(info["assetIndex"]["url"])


def lang_download_url(index: dict, lang: str) -> str | None:
    obj = index["objects"].get(LANG_PREFIX + lang + ".json")
    if obj is None:
        return None
    h = obj["hash"]
    return "https://resources.download.minecraft.net/%s/%s" % (h[:2], h)


def write_manifest(version: str, lang_sha1s: dict[str, str], index_url: str) -> Path:
    manifest = {
        "mcVersion": version,
        "downloadedAt": datetime.now(timezone.utc).isoformat(),
        "assetIndexUrl": index_url,
        "langSha1s": lang_sha1s,
    }
    manifest_file = EXPORT_DIR / "manifest.json"
    manifest_file.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest_file


def download_and_extract_langs(
    version: str, target_langs: tuple[str, ...] = TARGET_LANGS
) -> None:
    """下载语言文件：优先资产索引（资源 CDN），缺失的从 client.jar 解包。"""
    info = get_version_info(version)
    index_url = info["assetIndex"]["url"]
    index = _fetch_json(index_url)

    cdn_urls = {lang: lang_download_url(index, lang) for lang in target_langs}
    jar_langs = [lang for lang, url in cdn_urls.items() if url is None]

    jar_path = None
    if jar_langs:
        jar_url = info["downloads"]["client"]["url"]
        jar_path = ROOT / "client.jar"
        print("downloading client.jar (%s) ..." % jar_url)
        urllib.request.urlretrieve(jar_url, jar_path)

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    lang_sha1s = {}
    for lang in target_langs:
        if cdn_urls[lang] is None:
            with zipfile.ZipFile(jar_path) as jar:
                data = jar.read("assets/minecraft/lang/%s.json" % lang)
        else:
            print("downloading %s ..." % cdn_urls[lang])
            data = urllib.request.urlopen(cdn_urls[lang], timeout=120).read()
            expected = index["objects"][LANG_PREFIX + lang + ".json"]["hash"]
            if hashlib.sha1(data).hexdigest() != expected:
                sys.exit("sha1 校验失败: %s" % lang)
        lang_sha1s[lang] = hashlib.sha1(data).hexdigest()
        (EXPORT_DIR / (lang + ".json")).write_bytes(data)
        print("extracted %s.json (%d bytes)" % (lang, len(data)))

    write_manifest(version, lang_sha1s, index_url)
    print("manifest written -> _export/manifest.json")


def main() -> None:
    parser = argparse.ArgumentParser(description="从 Mojang 官方获取语言数据")
    parser.add_argument("--version", default=None, help="MC 版本（默认最新稳定版）")
    parser.add_argument("--dry-run", action="store_true", help="只打印版本与 URL")
    args = parser.parse_args()

    version = args.version or get_latest_release()
    index = get_asset_index(version)
    print("version: %s" % version)
    for lang in TARGET_LANGS:
        print("%s: %s" % (lang, lang_download_url(index, lang)))

    if args.dry_run:
        return
    download_and_extract_langs(version)


if __name__ == "__main__":
    main()
