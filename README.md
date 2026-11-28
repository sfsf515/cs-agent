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

实测数据（2026-11-29，qwen3.7-flash，100条售前中文，机器全量评分，0异常）：

| 指标 | zh v1（纯规则） | zh v2（+few-shot） | en v2（+few-shot） | Δ zh |
|---|---|---|---|---|
| 意图准确率 | 75.0% | **88.0%** | **96.0%** | +13.0pp |
| 意图 macro-F1 | 82.3% | **89.8%** | **96.0%** | +7.5pp |
| 检索命中率@5 | 64.8% | **84.5%** | **95.8%** | +19.7pp |
| 工具调用准确率 | 64.8% | **84.5%** | **94.4%** | +19.7pp |
| 追问准确率 | 75.0% | **88.0%** | **96.0%** | +13.0pp |
| 转人工准确率 | 98.0% | **99.0%** | 95.0% | +1.0pp |
| P50 延迟 | 2082ms | 3820ms | 4009ms | +1738ms |
| P95 延迟 | 4573ms | 4736ms | 4821ms | +163ms |

结论：few-shot 以约+1.7s P50 延迟换取 +13pp 意图准确率与 +19.7pp 检索/工具准确率。英文套件在补齐英文品类词表与问句 few-shot 后达到 96.0% 意图准确率，检索/工具/追问四项次指标全部 94% 以上；剩余4条为混合句式与"求揪+链接"双诉求边界。

售后工单80条（v2，首版）：意图准确率70.0%、检索命中率@5为85.7%、追问86.3%、转人工73.8%。售后6类意图（退货/物流/缺陷/补偿/支付/投诉）天然重叠，是当前最低的一项，下一轮工作是：①标注协议按"核心诉求"细化，②金额索赔/多诉求/老年用户求助等复杂case进入转人工规则，③用LLM-judge复测答案正确率（已接入，见最新run）。

答案正确率与引用正确率=知识库答案键（`expected_points`，67/100条ready，取自catalog/政策真实数值）+LLM-judge（0/0.5/1，qwen3.7-flash），按契约第8节与人工抽检20%两数分列、不合并；无key时该两项为空不填0。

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