"""生成双语资源包（pack.mcmeta + assets/minecraft/lang/en_zh.json）。

用法：
    python src/build_pack.py                     # 读取 _export/，输出 output/
    python src/build_pack.py --minify            # 紧凑 JSON
    python src/build_pack.py --pair zh_en        # Phase 3：多语言对
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from bilingualizer import BILINGUAL_SEP, LINE_SEP, bilingualize_safe

ROOT = Path(__file__).resolve().parent.parent
EXPORT_DIR = ROOT / "_export"
OUTPUT_DIR = ROOT / "output"

DEFAULT_PAIR = "en_zh"
# Phase 3 多语言对（code1_code2 = 目标语言文件，源语言顺序）
DEFAULT_PAIRS = {
    "en_zh": ("en_us", "zh_cn"),
}

# pack 格式（26.2 实测，反编译 client.jar 确认）：
# - 游戏自身格式 RESOURCE_PACK_FORMAT_MAJOR = 88（见 SharedConstants）
# - 声明范围含旧格式（min <= 64）时须同时提供 supported_formats + pack_format
# - pack_format 必须在声明范围内且 >= 15
# 纯语言包对版本不敏感，声明 17-88 最大化兼容；可用 --min-format/--max-format 覆盖。
DEFAULT_MIN_FORMAT = 17
DEFAULT_MAX_FORMAT = 88

LANG_DIR_NAME = "lang"


def build_pack(
    en: dict,
    zh: dict,
    pair: str = DEFAULT_PAIR,
    min_format: int = DEFAULT_MIN_FORMAT,
    max_format: int = DEFAULT_MAX_FORMAT,
    minify: bool = False,
    out_dir: Path = OUTPUT_DIR,
    pack_description: str | None = None,
) -> dict:
    """生成双语资源包，返回生成的 lang 字典（便于测试）。"""
    bilingual = {}
    for key, en_text in en.items():
        zh_text = zh.get(key, "")
        value = bilingualize_safe(en_text, zh_text)
        if value is None:
            continue
        if BILINGUAL_SEP not in value and LINE_SEP not in value:
            # 占位符不平衡/ZH 缺失导致的降级单语：不写入，交给游戏默认回退
            continue
        bilingual[key] = value

    if pack_description is None:
        pack_description = "Bilingual pack: English / 中文 (%s)" % pair

    mcmeta = {
        "pack": {
            # 26.2 实测（反编译 PackFormat.validate）：范围含旧格式时四个字段都必须提供
            "min_format": min_format,
            "max_format": max_format,
            "pack_format": max_format,
            "supported_formats": [min_format, max_format],
            "description": pack_description,
        },
        "language": {
            pair: {
                "name": "English+中文" if pair == "en_zh" else pair,
                "region": "Bilingual",
                "bidirectional": False,
            }
        },
    }

    lang_dir = out_dir / "assets" / "minecraft" / LANG_DIR_NAME
    lang_dir.mkdir(parents=True, exist_ok=True)
    indent = None if minify else 2
    separators = (",", ":") if minify else None

    (out_dir / "pack.mcmeta").write_text(
        json.dumps(mcmeta, ensure_ascii=False, indent=indent, separators=separators),
        encoding="utf-8",
    )
    (lang_dir / ("%s.json" % pair)).write_text(
        json.dumps(bilingual, ensure_ascii=False, indent=indent, separators=separators),
        encoding="utf-8",
    )
    return bilingual


def _load_export(pair: str) -> tuple[dict, dict]:
    src_en, src_zh = DEFAULT_PAIRS[pair]
    en_file = EXPORT_DIR / ("%s.json" % src_en)
    zh_file = EXPORT_DIR / ("%s.json" % src_zh)
    if not (en_file.exists() and zh_file.exists()):
        sys.exit(
            "缺少导出数据：%s / %s（先运行 python src/fetch_jar.py）"
            % (en_file, zh_file)
        )
    return json.loads(en_file.read_text(encoding="utf-8")), json.loads(
        zh_file.read_text(encoding="utf-8")
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="生成双语资源包")
    parser.add_argument("--pair", default=DEFAULT_PAIR, choices=sorted(DEFAULT_PAIRS))
    parser.add_argument("--minify", action="store_true", help="紧凑 JSON 输出")
    parser.add_argument("--min-format", type=int, default=DEFAULT_MIN_FORMAT)
    parser.add_argument("--max-format", type=int, default=DEFAULT_MAX_FORMAT)
    parser.add_argument(
        "--out", type=Path, default=OUTPUT_DIR, help="输出目录（默认 output/）"
    )
    args = parser.parse_args()

    en, zh = _load_export(args.pair)
    bilingual = build_pack(
        en, zh, pair=args.pair, min_format=args.min_format,
        max_format=args.max_format, minify=args.minify, out_dir=args.out,
    )
    print("built %s keys -> %s" % (len(bilingual), args.out))


if __name__ == "__main__":
    main()
