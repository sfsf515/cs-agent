# 项目2 接口契约（冻结版 v1）

这份文件是并行开发的唯一依据。**先改契约，再改代码。**

## 1. 目录所有权

| 线 | 负责目录 | 产出 |
|---|---|---|
| 主线 | `app/core/`、`app/schemas/`、`app/api/router.py`、`app/main.py`、`docs/` | 契约、配置、装配、集成、README |
| A 检索 | `app/rag/`、`scripts/ingest_kb.py` | 切块、向量化、混合召回、引用组装 |
| B Agent | `app/agent/`、`app/tools/` | LangGraph 图、节点、prompt、工具实现 |
| C 平台 | `app/services/`、`app/api/routes_*.py`、`tests/` | LLM网关、工单、鉴权、HTTP接口 |
| D 评测 | `app/eval/`、`scripts/run_eval.py` | 指标、跑批、报告、prompt版本对比 |
| E 前端 | `frontend/` | Vue3 客服工作台 |

规则：
1. 只在自有目录写文件；`app/schemas/`、`app/core/config.py` 只由主线改。
2. 跨线调用只走下面定义的公开接口，不 import 对方内部模块。
3. 新增路由文件命名必须是 `app/api/routes_<domain>.py` 并导出 `router: APIRouter`，由 `app/api/router.py` 自动发现。
4. 新增工具文件放在 `app/tools/`，导出 `TOOLS: list[ToolSpec]` 和同名可调用函数，由 `app/tools/registry.py` 自动发现。
5. 不新增依赖前先问；`requirements.txt` 只由主线改。

## 2. 数据与知识库

- 评测集：`../project2-data/data/eval/zh_live_queries.jsonl`（100条真实售前中文）、`en_live_queries.jsonl`（100条英文改编版）、`after_sales_tickets.jsonl`（80条政策合成售后，en60/zh20）、`safety_adversarial.jsonl`（60条合成对抗：注注入/越权探询/政策越权/辱骂/幻觉陷阱，zh30/en30）
- 知识库源：`../project2-data/data/policy/`（公开政策）、`../project2-data/data/product/`（商品元数据）
- 三类来源必须在每条数据上标注：`real_public`（真实公开语料）、`derived`（派生构造）、`synthetic_policy`（政策合成）
- 订单、物流、优惠券一律为模拟服务，响应体带 `"mock": true`

### KB 源文件格式（A线与F线共用，改动需双方同意）

`project2-data/data/policy/*.md`：YAML frontmatter + 正文

```
---
doc_id: policy_amazon_return_us_en
platform: amazon
market: US
lang: en
title: Amazon Return Policy
source_url: https://...
effective_date: 2026-01-01
version: "2026-01"
source_kind: real_public
---
正文段落...
```

`project2-data/data/product/catalog.jsonl`：每行一个商品

```json
{"sku":"SF-1001","title":"Fleece Lined Jeans","aliases":["加绒白牛","white fleece jeans"],"category":"pants","color":"white","price":39.9,"currency":"USD","stock":120,"attributes":{"fabric":"cotton blend","fleece":true},"link_no":"74"}
```

`project2-data/data/product/alias_map.jsonl`：直播昵称到SKU的映射

```json
{"alias":"土豆妹","sku":"SF-1001","confidence":0.9,"source_kind":"derived","case_ids":["ZH-LIVE-001"]}
```

## 3. 意图标签（封闭集）

售前9类（与评测集一致）：
`restock_availability` `price_link` `material` `size_fit` `styling` `shipping` `after_sales` `banter_support` `product_lookup_ambiguous`

售后6类（工单用）：
`refund_return` `logistics_issue` `product_defect` `compensation` `order_payment` `complaint`

标签只能从这两组里取，新增需改 `app/schemas/chat.py`。

## 4. HTTP 接口

| 方法 | 路径 | 入参 | 出参 |
|---|---|---|---|
| POST | `/api/chat` | `ChatRequest` | `ChatResponse` |
| POST | `/api/chat/stream` | `ChatRequest` | SSE，事件 `token`/`citation`/`done` |
| POST | `/api/chat/resume` | `ResumeRequest` | `ChatResponse` |
| GET | `/api/tickets` | `?state=&priority=` | `list[Ticket]` |
| POST | `/api/tickets` | `TicketCreate` | `Ticket` |
| POST | `/api/tickets/transition` | `TicketTransition` | `Ticket` |
| POST | `/api/eval/run` | `{suite, lang, prompt_version, limit}` | `run_id` |
| GET | `/api/eval/runs/{run_id}` | - | 汇总 + `list[CaseResult]` |
| GET | `/api/eval/compare` | `?versions=v1,v2` | 逐指标对比 |
| POST | `/api/auth/token` | `{username, password}` | `{access_token}` |
| GET | `/health` | - | 已实现 |

错误统一返回 `{"detail": "..."}`，HTTP 状态码按 FastAPI 默认。

## 5. 工具签名

| 工具 | 参数 | 写操作 | 来源 |
|---|---|---|---|
| `search_product` | `query, category?, color?, limit=5` | 否 | product |
| `search_policy` | `query, topic?, market?, limit=5` | 否 | policy |
| `get_order` | `order_id` | 否 | order(mock) |
| `get_logistics` | `order_id` | 否 | order(mock) |
| `create_ticket` | `session_id, intent, summary, order_id?` | 否 | ticket |
| `issue_coupon` | `order_id, amount, reason` | **是** | order(mock) |
| `handoff_human` | `reason, summary` | 否 | human |

`handoff_human` 内部会创建工单，因此评测期望里不重复要求 `create_ticket`。

`write=True` 的工具必须走 HITL：图里 `interrupt()` 挂起，前端确认后 `POST /api/chat/resume`。

## 6. 检索契约

```python
class Retriever(Protocol):
    def search(self, query: str, *, top_k: int = 5, types: list[str] | None = None,
               platform: str | None = None, market: str | None = None,
               lang: str | None = None) -> list[KBHit]: ...
```

- 混合召回：向量分与 BM25 分加权，权重 `settings.bm25_weight`，最终 `score` 归一到 0~1
- 中文切词用 `jieba`；英文按空白+小写
- 没有命中时返回空列表，**不得**编造
- 引用只从 `KBHit.chunk` 生成，`doc_id` 必须能回查到原始文档

## 7. Agent 图契约

```
route_intent → (retrieve_context | call_tool | clarify | smalltalk) → compose_answer → (handoff | end)
```

- 状态对象字段：`session_id, lang, platform, market, message, intent, needs_clarification, tool_calls, hits, citations, reply, handoff, handoff_reason, pending_approval, usage`
- 路由节点输出 JSON 必须含 `intent`（封闭集内）与 `need_clarification`
- 置信度低于阈值或商品指代不清 → 走 `clarify`，不许猜
- 投诉/质量/支付/物流异常 → 允许转人工，转人工必须同时建工单

## 8. 评测指标定义

| 指标 | 定义 |
|---|---|
| intent macro-F1 | 9类售前意图，混淆矩阵落盘 |
| retrieval hit@5 | 期望 doc_id 出现在前5 |
| tool accuracy | `expected_tools` 与调用集合完全一致的比例 |
| clarification accuracy | `needs_clarification` 与期望一致 |
| handoff accuracy | `should_handoff` 与响应一致 |
| answer correctness | LLM 判定 + 人工抽检20%，两数分列，不合并 |
| citation correctness | 引用 doc_id 存在于知识库且支撑结论 |
| P50/P95 latency | 单轮端到端 |
| cost per turn | 按 token 单价折算人民币 |

## 9. 环境与运行

- Python 3.13.2，Node 22.16，**本机无 Docker**
- 向量库默认 `local`（numpy + sqlite，进程内），`qdrant-client` 本地模式可选
- 启动：`uvicorn app.main:app --reload --port 8000`
- 前端：`npm run dev`（Vite，代理 `/api` 到 8000）
- 密钥只从环境变量读，仓库内不得出现明文 key