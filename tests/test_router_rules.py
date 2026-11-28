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