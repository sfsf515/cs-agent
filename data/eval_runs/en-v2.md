# 评测报告 en-v2

- 生成时间：2026-11-29T03:02:32
- 用例数：100

| 指标 | 值 |
|---|---|
| 用例数 | 100 |
| 意图准确率 | 0.9500 |
| 意图 macro-F1 | 0.9492 |
| 检索命中率@5 | 0.9577 |
| 工具调用准确率 | 0.9577 |
| 追问准确率 | 0.9600 |
| 转人工准确率 | 0.9800 |
| 拒答准确率 | — |
| 答案正确率 | 0.2900 |
| 引用正确率 | 0.4900 |
| P50 延迟(ms) | 3932 |
| P95 延迟(ms) | 4635 |
| 单轮成本(元) | 0.0000 |
| 异常条数 | 0 |

> 答案/引用正确率为LLM判定（qwen3.7-flash，判定67条；跳过：no_points=33）。按契约第8节，人工抽检20%与LLM判定两数分列、不合并，样本见文末附录。

## 失败用例（意图判错或转人工判错）

| 用例 | 期望意图 | 实际意图 | 期望行为 | 实际行为 | 追问 | 转人工 |
|---|---|---|---|---|---|---|
| EN-LIVE-023 | restock_availability | price_link | ask_clarification | search_product | False | True |
| EN-LIVE-035 | restock_availability | product_lookup_ambiguous | ask_clarification | ask_clarification | True | True |
| EN-LIVE-051 | price_link | banter_support | search_product_price_link | reply_without_tool | True | True |
| EN-LIVE-071 | material | product_lookup_ambiguous | ask_clarification | ask_clarification | True | True |
| EN-LIVE-075 | styling | styling | search_product_then_generate_styling_reply | handoff | True | False |
| EN-LIVE-088 | after_sales | after_sales | search_policy_after_sales_then_handoff | ask_clarification | False | False |
| EN-LIVE-092 | banter_support | restock_availability | smalltalk_reply | search_product | True | True |

## 人工抽检20%样本（每5条抽1条，复核结果在最后一列填写）

| 用例 | 问题(截断) | 回答(截断) | 答案分 | 引用分 | 复核 |
|---|---|---|---|---|---|
| EN-LIVE-001 | Been tapping away forever, hon. You can see the potato girl  | The Polka Dot Bow Knit Top (SKU: SF-2001) is currently in stock with 52 units av | 0.0000 | 0.5000 |  |
| EN-LIVE-007 | Put the gray skirt up please | I cannot confirm the restocking status or availability for the gray skirt as the | 0.5000 | 1.0000 |  |
| EN-LIVE-013 | Do you have the blue striped pants? | Yes, we currently have the Blue Striped Wide-Leg Pants (SKU: SF-3006) in stock [ | 1.0000 | 1.0000 |  |
| EN-LIVE-018 | Do you still have the blue scarf? | Yes, we currently have the Blue Knit Scarf (SKU: SF-8001) in stock with 80 units | 1.0000 | 1.0000 |  |
| EN-LIVE-024 | Begging for the cookie pants | The Cookie Wide-Leg Corduroy Pants (SKU: SF-3001) are currently in stock with 90 | 1.0000 | 1.0000 |  |
| EN-LIVE-030 | I want the down jacket | The Spliced Down Jacket (SKU: SF-4003) is currently out of stock [product_SF-400 | 1.0000 | 0.5000 |  |
| EN-LIVE-036 | Do you still have vests? | Yes, we currently have stock available for five different vest styles. The Knit  | 0.0000 | 0.5000 |  |
| EN-LIVE-041 | Do you still have the croissant bag? | Yes, the Croissant-Shaped Crossbody Bag (SKU: SF-9205) is currently in stock wit | 1.0000 | 1.0000 |  |
| EN-LIVE-046 | Which link number are the blue gloves? | The blue gloves (SKU: SF-9301) are available at live link 110 [product_SF-9301]. | 1.0000 | 1.0000 |  |
| EN-LIVE-052 | Which link number is the gray skirt? | The gray skirt (SKU SF-6001) is linked to number 60 [product_SF-6001]. Note that | 1.0000 | 1.0000 |  |
| EN-LIVE-058 | Isn't 074 supposed to be $49.90? | Yes, the High-Waist Straight Jeans 074 (SKU: SF-3008) are priced at $49.9 USD [p | 1.0000 | 1.0000 |  |
| EN-LIVE-068 | Is this jacket fleece-lined? | No, this jacket is not fleece-lined. The product specifications explicitly state | 0.0000 | 0.0000 |  |
| EN-LIVE-079 | Where do you ship from? | I cannot confirm the specific shipping origin location based on the provided pol | 0.5000 | 1.0000 |  |
| EN-LIVE-084 | How long till it ships? 072 - how long till it ships? | I cannot confirm the specific ship date for order 072 as the retrieved context d | 0.5000 | 1.0000 |  |

> 未判定用例（no_points/not_applicable类）不并入答案/引用正确率。