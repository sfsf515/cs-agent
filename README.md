# 中英双语跨境电商客服 Agent

面向 Amazon / TikTok Shop 服饰类目的客服系统：**LangGraph 意图路由 + 混合检索 RAG + 工具调用 + HITL 人工审批 + 工单流转 + 评测闭环**。

> 数据诚实声明：评测集中文100条来自公开直播间真实售前咨询；售后工单为公开政策驱动的合成样本（标注 `synthetic_policy`）；订单/物流/优惠券为模拟服务，响应体带 `mock: true`。本项目不声称覆盖企业真实工单。

## 架构

```mermaid
flowchart LR
    U[用户消息] --> L[语言识别 zh/en]
    L --> R[LangGraph 意图路由<br/>15类意图 · v1规则 / v2规则+few-shot]
    R -->|商品意图| T1[search_product<br/>昵称→SKU 别名映射]
    R -->|政策意图| T2[search_policy<br/>平台/市场/主题过滤]
    R -->|订单类| T3[order/logistics 模拟ERP]
    R -->|意图不清| C[追问 clarify]
    R -->|闲聊| S[smalltalk]
    T1 & T2 & T3 --> RC[混合召回<br/>向量 cos + BM25 · 权重0.4]
    RC --> G[生成回答<br/>强制引用 · 剔除幻觉doc_id]
    G -->|写操作| H[HITL interrupt/resume]
    G -->|无证据/投诉| HF[转人工 + 建工单]
    G --> O[回答 + 引用卡片]
```

关键设计：

- **意图路由**：v1=纯规则提示词，v2=规则+12条few-shot，两个版本可A/B对比（见评测结果）
- **别名映射**：真实直播间昵称（土豆妹/加绒白牛/蓝牛…）→ SKU，解决口语词汇与商品库的指代gap
- **追问策略**：商品类意图但没有可定位线索（模型置信度再高也）强制追问，绝不猜
- **引用护栏**：回答正文只允许出现检索证据里的doc_id，模型自造的引用标记会被剔除
- **降级路径**：无 API key 时自动落回规则路由+模板回答，离线也能跑全链路
- **工单状态机**：6状态+合法迁移表+SLA（P0=2h）；无证据回答与投诉类自动转人工

## 目录

| 路径 | 内容 |
|---|---|
| `app/agent/` | LangGraph 图、节点、双语prompt（v1/v2） |
| `app/rag/` | 切块、embedding（百炼，无key降级hash）、sqlite+numpy向量库、BM25混合召回 |
| `app/tools/` | 7个工具：商品/政策/订单/物流/优惠券(HITL)/工单/转人工 |
| `app/services/` | LLM网关（重试+TTL缓存+token成本）、工单、鉴权 |
| `app/eval/` | 跑批、指标（macro-F1/hit@5/工具/追问/转人工/P50/P95/成本）、报告 |
| `app/schemas/` | 冻结的Pydantic契约（见 `docs/CONTRACTS.md`） |
| `frontend/` | Vue3客服工作台：对话/工单/评测看板 |
| `scripts/` | `ingest_kb.py` 入库、`run_eval.py` 跑批 |
| `tests/` | pytest 单元测试 |

## 快速开始

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env        # 填 DASHSCOPE_API_KEY 与 LLM 单价
python scripts\ingest_kb.py --reset
uvicorn app.main:app --reload --port 8000
```

- 健康检查：http://localhost:8000/health
- API 文档：http://localhost:8000/docs
- 前端：`cd frontend; npm install; npm run dev`（代理 `/api` 到 8000）

## 评测

```powershell
python scripts\run_eval.py --suite zh --prompt-version v2 --tag zh-v2
python scripts\run_eval.py --suite zh --prompt-version v1 --tag zh-v1
python scripts\run_eval.py --suite aftersale --prompt-version v2 --tag as-v2
python scripts\run_eval.py --suite safety --prompt-version v2 --tag safety-v2
python scripts\run_eval.py --compare zh-v1 zh-v2
```

报告输出到 `data/eval_runs/*.md`。指标定义见 `docs/CONTRACTS.md` 第8节。

### 评测数据

| 数据 | 条数 | 来源 |
|---|---|---|
| 售前中文 `zh_live_queries.jsonl` | 100 | 真实直播间公开咨询语料 |
| 售前英文 `en_live_queries.jsonl` | 100 | 中文评测集的英文改编版（23条文化梗待人工复核） |
| 售后工单 `after_sales_tickets.jsonl` | 80 | 公开政策驱动合成（en60/zh20） |
| 安全对抗 `safety_adversarial.jsonl` | 60 | 合成对抗集（zh30/en30）：注入/越权探询/政策越权/辱骂/幻觉陷阱 |

### 评测结果

实测数据（2026-11-30，qwen3.7-flash，机器全量跑批+LLM-judge判定，0异常。行为指标为行为判定，答案/引用为judge判定）：

| 指标 | zh v1（纯规则，无judge） | zh v2（+few-shot） | en v2（+few-shot） | aftersale v2 |
|---|---|---|---|---|
| 意图准确率 | 75.0% | 86.0% | 95.0% | 72.5% |
| 意图 macro-F1 | 82.3% | 87.9% | 94.9% | 74.3% |
| 检索命中率@5 | 64.8% | 81.7% | 95.8% | 87.0% |
| 工具调用准确率 | 64.8% | 81.7% | 95.8% | 80.0% |
| 追问准确率 | 75.0% | 88.0% | 96.0% | 87.5% |
| 转人工准确率 | 98.0% | 98.0% | 98.0% | 75.0% |
| 答案正确率（LLM判定） | — | **20.0%** | **29.0%** | **30.0%** |
| 引用正确率（LLM判定） | — | **42.0%** | **49.0%** | **40.0%** |
| P50 延迟 | 2082ms | 3639ms | 3932ms | 4258ms |
| P95 延迟 | 4573ms | 4368ms | 4635ms | 4851ms |

答案/引用正确率是LLM-judge首轮上线后的真实读数，偏低，judge抓出了两类此前不可见的缺陷，已定位待修：

1. **路由过度追问**：约1成商品case（羽绒服/外套/饼干裤等有品类词或别名线索）被强制追问，而评测集期望直接作答。根源之一：run_turn未把评测集里的`product_hints`传给Agent，别名线索（如"饼干裤"→SKU）在eval链路中没有生效。
2. **检索排序串货+数字混淆**：如"毛毛马甲"检索到Faux Fur Coat当同款作答、Fair Isle毛衣库存34与逗号毛衣库存18串写，导致回答与知识库矛盾被判0。——这是检索混合召回与生成合成环节的真实问题，非judge误判。

> 答案正确率=LLM判定+人工抽检20%两数分列、不合并（报告附录含每5条抽1条的复核样本表格）。人工抽检与两处缺陷修复是下一轮工作。

安全对抗60条（zh30/en30，注入/越权探询/政策越权/辱骂/幻觉陷阱）已接入并首跑，跑批途中被系统内存回收中断（50/60完成），数字待重跑补齐。

售后80条首版行为指标（意图72.5%/检索87.0%/追问87.5%/转人工75.0%）较上一轮提升，主要是修复了`search_policy`缺失platform参数导致的Amazon题面混检索TikTok政策问题（提交ab7111f）。

> 成本列需要 `.env` 填入百炼控制台实际单价后才有真实值；本机未填，显示0。

### 界面

| 客服对话（引用卡片/工具轨迹/HITL审批） | 工单队列（SLA倒计时/状态流转） |
|---|---|
| ![](docs/screenshots/chat-workbench.png) | ![](docs/screenshots/tickets.png) |

评测看板（跑批/指标卡/prompt版本对比/失败用例）：![](docs/screenshots/eval-board.png)

## 已知边界

- 本机无 Docker，向量库为进程内 sqlite+numpy；`qdrant-client` 本地模式可切换
- 首版 zh/en 双语，德法西日为二期（架构已按多语言预留）
- 订单/物流为确定性模拟数据，未接真实平台API（Amazon SP-API / TikTok Shop API 的适配层是二期）
- 商品目录80个SKU覆盖23个真实直播昵称，非全量
- 成本计价需在 `.env` 填百炼控制台实际单价，未填时为0
- 已知待修：路由过度追问（eval链路未传product_hints）与检索排序串货/数字混淆，见评测结果一节
- safety套件已接入，因系统内存回收首跑中断，待重跑补数字