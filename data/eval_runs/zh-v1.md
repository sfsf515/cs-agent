# 评测报告 zh-v1

- 生成时间：2026-11-29T00:53:34
- 用例数：100

| 指标 | 值 |
|---|---|
| 用例数 | 100 |
| 意图准确率 | 0.7500 |
| 意图 macro-F1 | 0.8230 |
| 检索命中率@5 | 0.6479 |
| 工具调用准确率 | 0.6479 |
| 追问准确率 | 0.7500 |
| 转人工准确率 | 0.9800 |
| 拒答准确率 | — |
| 答案正确率 | — |
| 引用正确率 | — |
| P50 延迟(ms) | 2082 |
| P95 延迟(ms) | 4573 |
| 单轮成本(元) | 0.0000 |
| 异常条数 | 0 |

## 失败用例（意图判错或转人工判错）

| 用例 | 期望意图 | 实际意图 | 期望行为 | 实际行为 | 追问 | 转人工 |
|---|---|---|---|---|---|---|
| ZH-LIVE-001 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-006 | restock_availability | size_fit | search_product_availability | search_product | True | True |
| ZH-LIVE-010 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-012 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-017 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-019 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-020 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-021 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-022 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-024 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-026 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-027 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-029 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-030 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-033 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-042 | restock_availability | banter_support | search_product_availability | reply_without_tool | True | True |
| ZH-LIVE-044 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-045 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-049 | price_link | product_lookup_ambiguous | search_product_price_link | ask_clarification | False | True |
| ZH-LIVE-051 | price_link | banter_support | search_product_price_link | reply_without_tool | True | True |
| ZH-LIVE-059 | price_link | banter_support | search_product_price_link | reply_without_tool | True | True |
| ZH-LIVE-071 | material | product_lookup_ambiguous | ask_clarification | ask_clarification | True | True |
| ZH-LIVE-081 | shipping | logistics_issue | search_policy_shipping | ask_clarification | False | True |
| ZH-LIVE-083 | shipping | logistics_issue | search_policy_shipping | ask_clarification | False | True |
| ZH-LIVE-087 | after_sales | after_sales | search_policy_after_sales_then_handoff | ask_clarification | False | False |
| ZH-LIVE-088 | after_sales | after_sales | search_policy_after_sales_then_handoff | ask_clarification | False | False |
| ZH-LIVE-092 | banter_support | product_lookup_ambiguous | smalltalk_reply | ask_clarification | False | True |

> 答案正确率与引用正确率需要知识库答案键，当前为空时显示为 —。