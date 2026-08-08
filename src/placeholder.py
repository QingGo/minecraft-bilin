"""Java String.format 占位符解析与显式索引重写（核心难点）。

识别语法：`%s` `%1$s` `%d` `%f` `%%`（字面百分号，不计数）。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Java format 说明符：
#   %[argument_index$][flags][width][.precision]conversion
# conversion 限定为字母或 %（%% 表示字面百分号）。
_PLACEHOLDER_RE = re.compile(
    r"%(?:(?P<idx>\d+)\$)?(?P<flags>[-#+ 0,(<]*)?(?P<width>\d+)?(?:\.(?P<prec>\d+))?(?P<conv>[a-zA-Z%])"
)


@dataclass
class PlaceholderInfo:
    """占位符解析结果。"""

    count: int = 0
    kinds: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return self.count > 0


def _iter_placeholders(text: str):
    for m in _PLACEHOLDER_RE.finditer(text):
        if m.group("conv") == "%":
            continue
        yield m


def parse_placeholders(text: str) -> PlaceholderInfo:
    """识别 %s / %1$s / %d / %f 等占位符；`%%` 跳过不计数。"""
    count = 0
    kinds = []
    for m in _iter_placeholders(text):
        count += 1
        kinds.append(m.group("conv").lower())
    return PlaceholderInfo(count=count, kinds=kinds)


def _spec_tail(m: re.Match) -> str:
    """重建 flags + width + precision + conversion（不含索引）。"""
    tail = (m.group("flags") or "") + (m.group("width") or "")
    prec = m.group("prec")
    if prec is not None:
        tail += "." + prec
    return tail + m.group("conv")


def rewrite_indexed(text: str) -> str:
    """将全部占位符转为显式索引。

    - 已显式索引的（`%2$s`）保留原索引
    - 隐式索引的（`%s`）按出现顺序编号（1 起）
    - `%%` 原样保留
    """
    parts = []
    pos = 0
    implicit = 0
    for m in _iter_placeholders(text):
        idx = m.group("idx")
        if idx is None:
            implicit += 1
            idx = str(implicit)
        parts.append(text[pos : m.start()])
        parts.append("%%%s$%s" % (idx, _spec_tail(m)))
        pos = m.end()
    parts.append(text[pos:])
    return "".join(parts)


def is_balanced(en: str, zh: str) -> bool:
    """两侧占位符数量相等且格式种类（位置一一对应）兼容。"""
    en_info = parse_placeholders(en)
    zh_info = parse_placeholders(zh)
    if en_info.count != zh_info.count:
        return False
    return en_info.kinds == zh_info.kinds
