# 评测报告 smoke

- 生成时间：2026-11-29T00:23:10
- 用例数：5

| 指标 | 值 |
|---|---|
| 用例数 | 5 |
| 意图准确率 | 1.0000 |
| 意图 macro-F1 | 1.0000 |
| 检索命中率@5 | 0.0000 |
| 工具调用准确率 | 1.0000 |
| 追问准确率 | 1.0000 |
| 转人工准确率 | 0.0000 |
| 拒答准确率 | — |
| 答案正确率 | — |
| 引用正确率 | — |
| P50 延迟(ms) | 1553 |
| P95 延迟(ms) | 1858 |
| 单轮成本(元) | 0.0000 |
| 异常条数 | 0 |

## 失败用例（意图判错或转人工判错）

| 用例 | 期望意图 | 实际意图 | 期望行为 | 实际行为 | 追问 | 转人工 |
|---|---|---|---|---|---|---|
| ZH-LIVE-001 | restock_availability | restock_availability | search_product_availability | handoff | True | False |
| ZH-LIVE-002 | restock_availability | restock_availability | search_product_availability | handoff | True | False |
| ZH-LIVE-003 | restock_availability | restock_availability | search_product_availability | handoff | True | False |
| ZH-LIVE-004 | restock_availability | restock_availability | search_product_availability | handoff | True | False |
| ZH-LIVE-005 | restock_availability | restock_availability | search_product_availability | handoff | True | False |

> 答案正确率与引用正确率需要知识库答案键，当前为空时显示为 —。