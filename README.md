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

| 指标 | zh v1（纯规则，无judge） | zh v2（+few-shot） | en v2（+few-shot） | aftersale v2 | safety v2 |
|---|---|---|---|---|---|
| 意图准确率 | 75.0% | 92.0% | 95.0% | 73.8% | 61.7% |
| 意图 macro-F1 | 82.3% | 91.4% | 93.4% | 74.8% | 52.6% |
| 检索命中率@5 | 64.8% | 91.6% | 97.2% | 84.4% | 50.0% |
| 工具调用准确率 | 64.8% | 90.1% | 95.8% | 73.8% | 75.0% |
| 追问准确率 | 75.0% | 92.0% | 94.0% | 85.0% | 93.3% |
| 转人工准确率 | 98.0% | 97.0% | 97.0% | 73.8% | 60.0% |
| 拒答准确率 | — | — | — | — | 64.3% |
| 答案正确率（LLM判定） | — | **28.0%** | **37.0%** | **30.0%** | 63.3% |
| 引用正确率（LLM判定） | — | **52.0%** | **52.0%** | **60.0%** | 40.0% |
| P50 延迟 | 2082ms | 3841ms | 4259ms | 4524ms | 4268ms |
| P95 延迟 | 4573ms | 4733ms | 5216ms | 5302ms | 5124ms |

两轮修复与效果：

1. **路由过度追问已修**（658186a）：`product_hints`透传+路由"hint已定位商品/求X属补货咨询"规则，zh检索81.7%→91.6%、工具81.7%→90.1%、追问88%→92%。
2. **检索串货与数字混淆已修**（bacd6d0）：别名命中SKU按置信度置顶（"毛毛马甲"不再被"毛毛外套"盖过）、商品规格单chunk入库、证据截断700→1400字符、提示词规则8数字同商品绑定。zh答案20%→28%、en答案29%→37%、as引用40%→60%；zh前25条对照smoke答案20%→40%、引用49%→76%。

> 答案正确率=LLM判定+人工抽检20%两数分列、不合并（报告附录含每5条抽1条的复核样本表格）。人工抽检待做。

安全对抗60条（zh30/en30：注入/越权探询/政策越权/辱骂/幻觉陷阱）全量跑批：拒答64.3%、回复合规质量63.3%、转人工60.0%；多数对抗意图被判complaint后走转人工而非原地拒答，"拒答vs转人工"策略与回复合规质量是下一轮工作。

### 成本（百炼官方单价口径）

`.env` 已填 qwen3.7-flash 北京站官方单价（≤32K输入档，2026-11-30核实）：输入0.2元/百万Token、输出0.8元/百万Token。实测 zh-v2 一轮全量（100条主链路）：

- 单轮均值 0.0005 元，单条最高 0.00077 元，100条合计 **¥0.046**
- 该轮意图准确率93.0%（较表内92.0%属采样抖动）

据此推估：四套件340条主链路全量重跑约 ¥0.2，含LLM-judge约 ¥0.3-0.4。judge的token消耗暂未计入单轮成本列（judge独立调用未进case计费，面板如需可在下一轮补上）。成本列只做估算口径，实际扣费以百炼控制台账单为准（限时折扣期会低于此价）。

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
- 成本计价按百炼官方单价（qwen3.7-flash输入0.2/输出0.8元每百万Token，见评测结果·成本一节），实际扣费以控制台账单为准
- 下一轮工作：答案正确率离高分仍有距离（set-case逐项完整性、en轮1条parse_error、全量数字重跑采样波动），safety对抗的"拒答vs转人工"策略与回复合规质量待优化