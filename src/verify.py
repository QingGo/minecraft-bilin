"""全量验证（详见 docs/VERIFY.md）。

用法：
    python src/verify.py --pack                 # 验证 output/ 资源包
    python src/verify.py --export [--version X]# 验证 _export/ 数据

失败项 FAIL → 退出码 1；WARN 仅提示。
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

import build_pack
from bilingualizer import BILINGUAL_SEP, LINE_SEP, section_codes_ok
from placeholder import parse_placeholders

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "output"
EXPORT_DIR = ROOT / "_export"


class Reporter:
    def __init__(self) -> None:
        self.fails = 0
        self.warns = 0

    def fail(self, msg: str) -> None:
        self.fails += 1
        print("FAIL  %s" % msg)

    def warn(self, msg: str) -> None:
        self.warns += 1
        print("WARN  %s" % msg)

    def ok(self, msg: str) -> None:
        print("  OK  %s" % msg)


def _load_json(path: Path, reporter: Reporter) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        reporter.fail("%s 解析失败: %s" % (path, exc))
        return None


def split_bilingual(value: str) -> tuple[str, str] | None:
    """拆分双语值 → (en, zh)。

    拼接分隔符保证不出现于两侧源文本；但由于源文本可能含另一分隔符，
    需尝试两种候选：取第一个能使两侧占位符平衡的拆分。
    """
    for sep in (LINE_SEP, BILINGUAL_SEP):
        if sep in value:
            idx = value.index(sep)
            en_half, zh_half = value[:idx], value[idx + len(sep):]
            en_info = parse_placeholders(en_half)
            zh_info = parse_placeholders(zh_half)
            if en_info.count == zh_info.count and en_info.kinds == zh_info.kinds:
                return en_half, zh_half
    return None


def verify_export(version: str | None, reporter: Reporter) -> None:
    en_file = EXPORT_DIR / "en_us.json"
    zh_file = EXPORT_DIR / "zh_cn.json"
    manifest_file = EXPORT_DIR / "manifest.json"

    if not en_file.exists() or not zh_file.exists():
        reporter.fail("_export 缺少语言文件（先运行 python src/fetch_jar.py）")
        return
    if not manifest_file.exists():
        reporter.fail("_export 缺少 manifest.json")
    else:
        manifest = _load_json(manifest_file, reporter)
        if manifest and version and manifest.get("mcVersion") != version:
            reporter.warn(
                "manifest 版本 %s 与目标 %s 不一致" % (manifest["mcVersion"], version)
            )
        elif manifest:
            reporter.ok("manifest 版本 %s" % manifest["mcVersion"])

    en = _load_json(en_file, reporter)
    zh = _load_json(zh_file, reporter)
    if en is None or zh is None:
        return

    # Phase 0.3：占位符分布统计
    total = len(en)
    with_ph = sum(1 for v in en.values() if parse_placeholders(v).count > 0)
    imbalanced = 0
    for key, v in en.items():
        if key not in zh:
            continue
        if parse_placeholders(v).count != parse_placeholders(zh[key]).count:
            imbalanced += 1
    reporter.ok(
        "en_us %d keys, %d 含占位符; zh_cn %d keys, 占位符不平衡 %d (%.2f%%)"
        % (total, with_ph, len(zh), imbalanced, 100.0 * imbalanced / total)
    )
    missing_zh = [k for k in en if k not in zh]
    if missing_zh:
        reporter.warn("zh_cn 缺失 %d 个 key（例: %s）" % (len(missing_zh), missing_zh[:3]))


def verify_pack(pair: str, reporter: Reporter) -> None:
    mcmeta_file = OUTPUT_DIR / "pack.mcmeta"
    lang_file = OUTPUT_DIR / "assets" / "minecraft" / "lang" / ("%s.json" % pair)

    # 3. JSON 合法
    mcmeta = _load_json(mcmeta_file, reporter)
    lang = _load_json(lang_file, reporter)
    if mcmeta is None or lang is None:
        return

    # 语言注册
    if mcmeta.get("language", {}).get(pair) is None:
        reporter.fail("pack.mcmeta 未注册语言 %s" % pair)
    else:
        reporter.ok("pack.mcmeta 注册语言 %s" % pair)
    pack = mcmeta.get("pack", {})
    if not isinstance(pack.get("min_format"), int) or not isinstance(pack.get("max_format"), int):
        reporter.fail("pack.mcmeta 缺少 pack.min_format / pack.max_format")
    if not isinstance(pack.get("pack_format"), int):
        reporter.fail("pack.mcmeta 缺少 pack.pack_format")
    if not isinstance(pack.get("supported_formats"), list):
        reporter.fail("pack.mcmeta 缺少 pack.supported_formats（[min, max]）")
    if pack.get("max_format") not in (pack.get("pack_format"), None):
        reporter.fail("pack.pack_format 与 pack.max_format 不一致")

    # 1/8. 占位符平衡 + 分隔符一致性
    for key, value in lang.items():
        if BILINGUAL_SEP not in value and LINE_SEP not in value:
            reporter.fail("key %r 无分隔符（应包含 %r 或换行）" % (key, BILINGUAL_SEP))
        elif split_bilingual(value) is None:
            reporter.fail("key %r 占位符不平衡（无合法拆分）" % key)

    # 2. § 码完整性
    for key, value in lang.items():
        if not section_codes_ok(value):
            reporter.fail("key %r 含不完整 § 码" % key)

    # 5. 空值
    for key, value in lang.items():
        if not value or value.strip(" \n") == BILINGUAL_SEP:
            reporter.fail("key %r 为空双语值" % key)

    # 4/6/7. 覆盖率 / 新鲜度 / minify 一致性（依赖 _export）
    en_file = EXPORT_DIR / "en_us.json"
    if en_file.exists():
        en = _load_json(en_file, reporter)
        if en:
            missing = len(en) - len(lang)
            reporter.warn(
                "key 覆盖率: %d/%d (%.2f%%)，未覆盖 %d（正常回退）"
                % (len(lang), len(en), 100.0 * len(lang) / len(en), missing)
            )
    if (EXPORT_DIR / "manifest.json").exists():
        manifest = _load_json(EXPORT_DIR / "manifest.json", reporter)
        if manifest:
            reporter.ok("manifest: mcVersion %s" % manifest["mcVersion"])
    else:
        reporter.warn("缺少 _export/manifest.json（新鲜度未检查）")

    # 7. minify 一致性：内存重建（不写 output/），与磁盘产物比较
    if (EXPORT_DIR / "en_us.json").exists():
        en, zh = build_pack._load_export(pair)
        rebuilt = build_pack.build_pack(
            en, zh, pair=pair,
            min_format=mcmeta["pack"]["supported_formats"][0],
            max_format=mcmeta["pack"]["supported_formats"][1],
            minify=True,
            out_dir=Path(tempfile.mkdtemp(prefix="bilin-verify-")),
        )
        rebuilt_text = json.dumps(rebuilt, ensure_ascii=False, separators=(",", ":"))
        on_disk = lang_file.read_text(encoding="utf-8")
        if on_disk.strip() != rebuilt_text.strip():
            reporter.warn("--minify 产物与重建不一致（可重新 --minify 生成）")


def main() -> None:
    parser = argparse.ArgumentParser(description="验证导出数据与生成的资源包")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--pack", action="store_true", help="验证 output/ 资源包")
    group.add_argument("--export", action="store_true", help="验证 _export/ 数据")
    parser.add_argument("--pair", default=build_pack.DEFAULT_PAIR)
    parser.add_argument("--version", default=None, help="目标 MC 版本（新鲜度检查）")
    args = parser.parse_args()

    reporter = Reporter()
    if args.pack:
        verify_pack(args.pair, reporter)
    else:
        verify_export(args.version, reporter)

    print("---- FAIL: %d  WARN: %d ----" % (reporter.fails, reporter.warns))
    sys.exit(1 if reporter.fails else 0)


if __name__ == "__main__":
    main()
