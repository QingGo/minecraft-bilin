"""bilingualizer.py 单测（docs/VERIFY.md 1.2）。"""

from bilingualizer import (
    BILINGUAL_SEP,
    LINE_SEP,
    bilingualize,
    bilingualize_safe,
    section_codes_ok,
)


class TestBilingualize:
    def test_short_text_inline(self):
        assert bilingualize("Hello", "你好") == "Hello / 你好"

    def test_long_text_newline(self):
        en = "A long description that exceeds the threshold"
        zh = "一条超过阈值的很长很长的描述文本"
        assert bilingualize(en, zh) == en + "\n" + zh

    def test_placeholder_bilingual(self):
        assert bilingualize("Hi %s", "你好 %s") == "Hi %1$s / 你好 %1$s"

    def test_section_codes_kept(self):
        assert bilingualize("§aGreen", "§a绿色") == "§aGreen / §a绿色"

    def test_newline_long_text_uses_line_sep(self):
        result = bilingualize("word" * 12, "长" * 30)
        assert LINE_SEP in result
        assert BILINGUAL_SEP not in result

    def test_separator_collision_uses_line_sep(self):
        # 官方数据含 " / "（如 "Bees: %s / %s"），拼接须改用换行保证可拆分
        assert bilingualize("Bees: %s / %s", "蜜蜂：%s/%s") == "Bees: %1$s / %2$s\n蜜蜂：%1$s/%2$s"

    def test_newline_in_source_uses_inline_sep(self):
        en = "Line1\nLine2 with a very long tail to be long enough"
        zh = "第一行\n第二行"
        result = bilingualize(en, zh)
        assert BILINGUAL_SEP in result
        assert LINE_SEP + BILINGUAL_SEP not in result and BILINGUAL_SEP + LINE_SEP not in result


class TestBilingualizeSafe:
    def test_unbalanced_degrades_to_en(self):
        assert bilingualize_safe("A %s B %s", "只有 %s") == "A %s B %s"

    def test_kind_mismatch_degrades(self):
        assert bilingualize_safe("Value %s", "值 %d") == "Value %s"

    def test_zh_missing(self):
        assert bilingualize_safe("Only EN", "") == "Only EN"

    def test_en_missing_returns_none(self):
        assert bilingualize_safe("", "只有中文") is None

    def test_broken_section_degrades(self):
        assert bilingualize_safe("Good", "坏§") == "Good"

    def test_balanced_ok(self):
        assert bilingualize_safe("Hi %s", "你好 %s") == "Hi %1$s / 你好 %1$s"


class TestSectionCodes:
    def test_valid(self):
        assert section_codes_ok("§aGreen §rWhite") is True

    def test_dangling_section(self):
        assert section_codes_ok("broken §") is False

    def test_invalid_code(self):
        assert section_codes_ok("§z not a color") is False

    def test_hex_color_full(self):
        assert section_codes_ok("§x§a§0§b§0§c§0text") is True

    def test_hex_color_truncated(self):
        assert section_codes_ok("§x§a§0§b§0§c") is False
