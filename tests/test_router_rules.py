"""Offline routing rules. These run without DASHSCOPE_API_KEY."""

import pytest

from app.agent.nodes import _has_product_reference, _rule_route


@pytest.mark.parametrize(
    "text,intent",
    [
        ("有运费补贴吗", "shipping"),
        ("大概多久发货呀", "shipping"),
        ("这个多少钱", "price_link"),
        ("加绒吗", "material"),
        ("衣长多少", "size_fit"),
        ("马甲怎么搭", "styling"),
        ("蹲很久了，蓝色棉服有吗", "restock_availability"),
        ("喜欢", "banter_support"),
        ("我要退款", "refund_return"),
        ("包裹丢了", "logistics_issue"),
        ("我要投诉你们", "complaint"),
    ],
)
def test_rule_route(text, intent):
    assert _rule_route(text)[0] == intent


@pytest.mark.parametrize(
    "text,has_ref",
    [
        ("有羽绒服吗", True),
        ("马甲怎么搭", True),
        ("加绒吗", False),
        ("衣长", False),
        ("土豆妹", True),
        ("do you have the blue jacket", True),
    ],
)
def test_product_reference(text, has_ref):
    assert _has_product_reference(text) is has_ref


class _OfflineGateway:
    available = False


def _route(message: str, hint: str = ""):
    from app.agent import nodes

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(nodes, "get_gateway", lambda: _OfflineGateway())
    state = nodes.route_intent(
        {
            "message": message,
            "lang": "zh",
            "platform": "amazon",
            "market": "US",
            "product_hint": hint,
        }
    )
    monkeypatch.undo()
    return state


def test_preset_hint_suppresses_forced_clarify():
    """产品意图消息无商品词，但调用方带了product_hint（评测用例/上下文线索）时不得强制追问。"""
    state = _route("加绒吗", hint="羽绒服")
    assert state["intent"] == "material"
    assert state["need_clarification"] is False
    assert state["product_hint"] == "羽绒服"


def test_no_hint_still_clarifies():
    state = _route("加绒吗")
    assert state["intent"] == "material"
    assert state["need_clarification"] is True


def test_offline_ambiguous_with_hint_still_clarifies():
    """离线降级时品类词+预置hint也不许直接去搜，保留安全兜底。"""
    state = _route("打底", hint="打底")
    assert state["intent"] == "product_lookup_ambiguous"
    assert state["need_clarification"] is True