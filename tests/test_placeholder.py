"""placeholder.py 单测（docs/VERIFY.md 1.1）。"""

from placeholder import PlaceholderInfo, is_balanced, parse_placeholders, rewrite_indexed


class TestParse:
    def test_sequential(self):
        info = parse_placeholders("Hello %s")
        assert info == PlaceholderInfo(count=1, kinds=["s"])

    def test_explicit_indexed(self):
        info = parse_placeholders("%1$s x%2$d")
        assert info == PlaceholderInfo(count=2, kinds=["s", "d"])

    def test_mixed(self):
        assert parse_placeholders("A %s B %1$s C %d").count == 3

    def test_literal_percent(self):
        info = parse_placeholders("100%% sure")
        assert info.count == 0

    def test_consecutive(self):
        assert parse_placeholders("%s%s").count == 2

    def test_float_and_width(self):
        info = parse_placeholders("%.2f and %10s")
        assert info == PlaceholderInfo(count=2, kinds=["f", "s"])

    def test_lone_percent_not_placeholder(self):
        assert parse_placeholders("50%").count == 0


class TestRewrite:
    def test_sequential_to_indexed(self):
        assert rewrite_indexed("Hello %s") == "Hello %1$s"

    def test_multiple_args(self):
        assert rewrite_indexed("%s x%d") == "%1$s x%2$d"

    def test_already_explicit_kept(self):
        assert rewrite_indexed("%2$s") == "%2$s"

    def test_literal_percent_kept(self):
        assert rewrite_indexed("100%% %s") == "100%% %1$s"

    def test_explicit_kept_with_implicit(self):
        assert rewrite_indexed("%2$s then %s") == "%2$s then %1$s"

    def test_flags_width_precision_kept(self):
        assert rewrite_indexed("%-10s %.2f") == "%1$-10s %2$.2f"

    def test_time_conversion(self):
        assert rewrite_indexed("%1$tF") == "%1$tF"


class TestBalanced:
    def test_equal_counts(self):
        assert is_balanced("A %s", "B %s") is True

    def test_unbalanced_2_vs_1(self):
        assert is_balanced("A %s %s", "B %s") is False

    def test_unbalanced_1_vs_2(self):
        assert is_balanced("A %s", "B %s %s") is False

    def test_kind_mismatch(self):
        assert is_balanced("A %s", "B %d") is False

    def test_literal_percent_ignored(self):
        assert is_balanced("100%% %s", "100%% %s") is True

    def test_no_placeholders(self):
        assert is_balanced("plain", "纯文本") is True
