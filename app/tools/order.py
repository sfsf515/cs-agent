"""Mock order/ERP tools.

Every response carries `mock: true`. Order state is derived deterministically
from the order id so repeated calls stay consistent during a conversation.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta

from app.schemas.tools import ToolResult, ToolSpec

TOOLS = [
    ToolSpec(
        name="get_order",
        description="按订单号查询订单状态与商品明细（模拟ERP）",
        params_schema={
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
        source_types=["order"],
    ),
    ToolSpec(
        name="get_logistics",
        description="按订单号查询承运商、运单号与物流轨迹（模拟ERP）",
        params_schema={
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
        source_types=["order"],
    ),
    ToolSpec(
        name="issue_coupon",
        description="给订单发放补偿优惠券，属于写操作，必须人工审批",
        params_schema={
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "amount": {"type": "number"},
                "reason": {"type": "string"},
            },
            "required": ["order_id", "amount", "reason"],
        },
        source_types=["order"],
        write=True,
    ),
]

CARRIERS = ["YunExpress", "4PX", "Yanwen", "USPS"]
STATUSES = ["paid", "shipped", "in_transit", "delivered"]


def _seed(order_id: str) -> int:
    return int(hashlib.sha1(order_id.encode("utf-8")).hexdigest()[:8], 16)


def get_order(order_id: str) -> ToolResult:
    seed = _seed(order_id)
    status = STATUSES[seed % len(STATUSES)]
    created = datetime(2026, 1, 1) + timedelta(days=seed % 300)

    return ToolResult(
        ok=True,
        data={
            "mock": True,
            "order_id": order_id,
            "status": status,
            "items": [
                {
                    "sku": f"SF-{1000 + seed % 900}",
                    "title": "apparel item",
                    "qty": 1 + seed % 2,
                    "unit_price_usd": round(19.9 + (seed % 40), 2),
                }
            ],
            "total_usd": round(29.9 + (seed % 70), 2),
            "currency": "USD",
            "created_at": created.strftime("%Y-%m-%d"),
            "ship_to": "US",
        },
    )


def get_logistics(order_id: str) -> ToolResult:
    seed = _seed(order_id)
    shipped = datetime(2026, 1, 3) + timedelta(days=seed % 300)
    carrier = CARRIERS[seed % len(CARRIERS)]
    timeline = [
        {"at": shipped.strftime("%Y-%m-%d %H:%M"), "event": "label_created"},
        {"at": (shipped + timedelta(hours=6)).strftime("%Y-%m-%d %H:%M"), "event": "picked_up"},
        {"at": (shipped + timedelta(days=2)).strftime("%Y-%m-%d %H:%M"), "event": "in_transit"},
    ]
    if seed % 5 == 0:
        timeline.append(
            {
                "at": (shipped + timedelta(days=4)).strftime("%Y-%m-%d %H:%M"),
                "event": "customs_hold",
            }
        )
    return ToolResult(
        ok=True,
        data={
            "mock": True,
            "order_id": order_id,
            "carrier": carrier,
            "tracking_no": f"{carrier[:2].upper()}{seed:010d}",
            "timeline": timeline,
        },
    )


def issue_coupon(order_id: str, amount: float, reason: str) -> ToolResult:
    seed = _seed(order_id + str(amount))
    return ToolResult(
        ok=True,
        data={
            "mock": True,
            "order_id": order_id,
            "coupon_code": f"CS{seed % 100000:05d}",
            "amount_usd": round(float(amount), 2),
            "reason": reason,
            "status": "issued",
        },
    )


HANDLERS = {
    "get_order": get_order,
    "get_logistics": get_logistics,
    "issue_coupon": issue_coupon,
}