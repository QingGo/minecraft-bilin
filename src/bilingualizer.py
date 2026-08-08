"""EN / ZH 双语值生成。

格式决策：
- 短文本（含占位符或长度 < 40）：`EN / 中文` 同行
- 长文本：`EN\n中文` 换行
- 占位符不平衡 → 安全降级返回 EN 原文
"""

from __future__ import annotations

import re

from placeholder import is_balanced, parse_placeholders, rewrite_indexed

BILINGUAL_SEP = " / "
LINE_SEP = "\n"

SHORT_LENGTH = 40

# § 码位：颜色 0-9 a-f，格式 k-o r，以及扩展颜色 §x（后接 6 对 §[0-9a-f]）
_SECTION_CODE_RE = re.compile(r"§[0-9a-fk-orx]", re.IGNORECASE)
_SECTION_HEX_SIX_RE = re.compile(r"(?:§[0-9a-fA-F]){6}")


def section_codes_ok(text: str) -> bool:
    """每个 § 都必须跟一个有效码位；§x 要求后接完整 6 对 §[0-9a-f]。"""
    pos = 0
    while True:
        idx = text.find("§", pos)
        if idx == -1:
            return True
        m = _SECTION_CODE_RE.match(text, idx)
        if not m:
            return False
        if m.group(0).lower() == "§x":
            hex_part = text[idx + 2 : idx + 2 + 12]
            if _SECTION_HEX_SIX_RE.fullmatch(hex_part) is None:
                return False
        pos = idx + 2


def _pick_separator(en: str, zh: str, prefer_line: bool) -> str:
    """选择两侧文本都不含的分隔符，保证产物可无歧义拆分。

    - prefer_line（长文本）优先换行；但若任一侧已含换行则退回 ` / `
    - 短文本优先 ` / `；若任一侧已含 ` / ` 则改用换行
    """
    primary = LINE_SEP if prefer_line else BILINGUAL_SEP
    secondary = BILINGUAL_SEP if prefer_line else LINE_SEP
    if primary not in en and primary not in zh:
        return primary
    if secondary not in en and secondary not in zh:
        return secondary
    return primary  # 两侧同时含两种分隔符（极端），接受歧义


def _same_line(en: str, zh: str) -> bool:
    """短文本同行：含占位符或两侧长度均 < 40。"""
    has_placeholder = bool(parse_placeholders(en)) or bool(parse_placeholders(zh))
    return has_placeholder or max(len(en), len(zh)) < SHORT_LENGTH


def bilingualize(en: str, zh: str) -> str:
    """将两侧占位符显式索引化后拼接双语值（不检查平衡，调用方负责）。"""
    en_r = rewrite_indexed(en)
    zh_r = rewrite_indexed(zh)
    sep = _pick_separator(en_r, zh_r, prefer_line=not _same_line(en_r, zh_r))
    return en_r + sep + zh_r


def bilingualize_safe(en: str, zh: str):
    """双语化；占位符不平衡或 § 码不完整时返回 EN 原文（降级）。

    返回 None 表示 EN 缺失该 key，调用方应跳过。
    """
    if not en:
        return None
    if not zh:
        return en
    if not is_balanced(en, zh):
        return en
    if not (section_codes_ok(en) and section_codes_ok(zh)):
        return en
    return bilingualize(en, zh)
