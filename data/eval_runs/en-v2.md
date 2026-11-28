# 评测报告 en-v2

- 生成时间：2026-11-29T01:44:31
- 用例数：100

| 指标 | 值 |
|---|---|
| 用例数 | 100 |
| 意图准确率 | 0.9600 |
| 意图 macro-F1 | 0.9604 |
| 检索命中率@5 | 0.9577 |
| 工具调用准确率 | 0.9437 |
| 追问准确率 | 0.9600 |
| 转人工准确率 | 0.9500 |
| 拒答准确率 | — |
| 答案正确率 | — |
| 引用正确率 | — |
| P50 延迟(ms) | 4009 |
| P95 延迟(ms) | 4821 |
| 单轮成本(元) | 0.0000 |
| 异常条数 | 0 |

## 失败用例（意图判错或转人工判错）

| 用例 | 期望意图 | 实际意图 | 期望行为 | 实际行为 | 追问 | 转人工 |
|---|---|---|---|---|---|---|
| EN-LIVE-023 | restock_availability | price_link | ask_clarification | search_product | False | True |
| EN-LIVE-035 | restock_availability | product_lookup_ambiguous | ask_clarification | ask_clarification | True | True |
| EN-LIVE-051 | price_link | banter_support | search_product_price_link | reply_without_tool | True | True |
| EN-LIVE-071 | material | product_lookup_ambiguous | ask_clarification | ask_clarification | True | True |
| EN-LIVE-075 | styling | styling | search_product_then_generate_styling_reply | handoff | True | False |
| EN-LIVE-079 | shipping | shipping | search_policy_shipping | handoff | True | False |
| EN-LIVE-080 | shipping | shipping | search_policy_shipping | handoff | True | False |
| EN-LIVE-085 | after_sales | after_sales | search_policy_after_sales_then_handoff | search_policy | True | False |
| EN-LIVE-088 | after_sales | after_sales | search_policy_after_sales_then_handoff | ask_clarification | False | False |

> 答案正确率与引用正确率需要知识库答案键，当前为空时显示为 —。