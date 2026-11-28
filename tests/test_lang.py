import pytest

from app.core.lang import detect, resolve


@pytest.mark.parametrize(
    "text,expected",
    [
        ("有运费补贴吗", "zh"),
        ("do you have free shipping", "en"),
        ("", "unknown"),
        ("123 !!!", "unknown"),
    ],
)
def test_detect(text, expected):
    assert detect(text) == expected


def test_mixed_resolves_to_zh_by_design():
    text = "这件T恤有XL码吗"
    assert detect(text) in {"zh", "mixed"}
    assert resolve(text) == "zh"


def test_forced_mode_overrides_detection():
    assert resolve("do you have it", "ZH") == "zh"
    assert resolve("有货吗", "EN") == "en"
    assert resolve("有货吗", "auto") == "zh"