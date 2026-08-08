"""build_pack.py 单测（docs/VERIFY.md 1.3）。"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from build_pack import build_pack  # noqa: E402

EN = {
    "menu.game": "Game Menu",
    "item.diamond": "Diamond",
    "chat.hello": "Hello %s, welcome!",
    "stat.blocks": "%d blocks mined",
    "broken.zh": "Has %s two %s",
    "desc.long": "A very long description line that should wrap to a new line for readability.",
    "key.en_only": "English only",
}
ZH = {
    "menu.game": "游戏菜单",
    "item.diamond": "钻石",
    "chat.hello": "你好 %s，欢迎！",
    "stat.blocks": "挖了 %d 个方块",
    "broken.zh": "只有 %s",
    "desc.long": "一段非常长的描述文本，应该换行显示，以便阅读。",
    "key.zh_only": "只有中文",
}


@pytest.fixture
def pack(tmp_path):
    return build_pack(EN, ZH, out_dir=tmp_path)


class TestMcmeta:
    def test_structure(self, pack, tmp_path):
        mcmeta = json.loads((tmp_path / "pack.mcmeta").read_text(encoding="utf-8"))
        assert mcmeta["pack"]["supported_formats"] == [17, 88]
        assert mcmeta["pack"]["pack_format"] == 88
        assert mcmeta["pack"]["min_format"] == 17
        assert mcmeta["pack"]["max_format"] == 88
        lang = mcmeta["language"]["en_zh"]
        assert lang["name"] == "English+中文"
        assert lang["bidirectional"] is False

    def test_custom_formats(self, tmp_path):
        build_pack(EN, ZH, out_dir=tmp_path, min_format=50, max_format=60)
        mcmeta = json.loads((tmp_path / "pack.mcmeta").read_text(encoding="utf-8"))
        assert mcmeta["pack"]["supported_formats"] == [50, 60]
        assert mcmeta["pack"]["pack_format"] == 60
        assert mcmeta["pack"]["min_format"] == 50


class TestLangFile:
    def test_path(self, tmp_path):
        build_pack(EN, ZH, out_dir=tmp_path)
        lang_file = tmp_path / "assets" / "minecraft" / "lang" / "en_zh.json"
        assert lang_file.exists()

    def test_only_bilingual_keys(self, pack):
        # 占位符不平衡 / 缺失 key 不写入（回退默认语言）
        assert "broken.zh" not in pack
        assert "key.en_only" not in pack
        assert "key.zh_only" not in pack

    def test_bilingual_values(self, pack):
        assert pack["menu.game"] == "Game Menu / 游戏菜单"
        assert pack["chat.hello"] == "Hello %1$s, welcome! / 你好 %1$s，欢迎！"
        assert pack["stat.blocks"] == "%1$d blocks mined / 挖了 %1$d 个方块"
        assert pack["desc.long"].count("\n") == 1

    def test_utf8_no_bom(self, pack, tmp_path):
        lang_file = tmp_path / "assets" / "minecraft" / "lang" / "en_zh.json"
        raw = lang_file.read_bytes()
        assert raw.startswith(b"{")
        json.loads(raw.decode("utf-8"))

    def test_minify(self, tmp_path):
        build_pack(EN, ZH, out_dir=tmp_path, minify=True)
        lang_file = tmp_path / "assets" / "minecraft" / "lang" / "en_zh.json"
        text = lang_file.read_text(encoding="utf-8")
        assert "\n" not in text.strip()
        json.loads(text)


class TestMultiPair:
    def test_two_pairs(self, tmp_path):
        build_pack(EN, ZH, pair="zh_en", out_dir=tmp_path)
        zh_en_file = tmp_path / "assets" / "minecraft" / "lang" / "zh_en.json"
        assert zh_en_file.exists()
        mcmeta = json.loads((tmp_path / "pack.mcmeta").read_text(encoding="utf-8"))
        assert "zh_en" in mcmeta["language"]
