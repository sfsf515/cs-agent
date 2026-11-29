# 评测报告 en-v2

- 生成时间：2026-11-29T11:36:13
- 用例数：100

| 指标 | 值 |
|---|---|
| 用例数 | 100 |
| 意图准确率 | 0.9400 |
| 意图 macro-F1 | 0.9235 |
| 检索命中率@5 | 0.9577 |
| 工具调用准确率 | 0.9437 |
| 追问准确率 | 0.9500 |
| 转人工准确率 | 0.9600 |
| 拒答准确率 | — |
| 答案正确率 | 0.3400 |
| 引用正确率 | 0.4700 |
| P50 延迟(ms) | 4335 |
| P95 延迟(ms) | 4983 |
| 单轮成本(元) | 0.0000 |
| 异常条数 | 0 |

> 答案/引用正确率为LLM判定（qwen3.7-flash，判定66条；跳过：no_points=33、parse_error=1）。按契约第8节，人工抽检20%与LLM判定两数分列、不合并，样本见文末附录。

## 失败用例（意图判错或转人工判错）

| 用例 | 期望意图 | 实际意图 | 期望行为 | 实际行为 | 追问 | 转人工 |
|---|---|---|---|---|---|---|
| EN-LIVE-023 | restock_availability | price_link | ask_clarification | search_product | False | True |
| EN-LIVE-035 | restock_availability | product_lookup_ambiguous | ask_clarification | ask_clarification | True | True |
| EN-LIVE-051 | price_link | banter_support | search_product_price_link | reply_without_tool | True | True |
| EN-LIVE-071 | material | styling | ask_clarification | handoff | False | False |
| EN-LIVE-079 | shipping | shipping | search_policy_shipping | handoff | True | False |
| EN-LIVE-080 | shipping | price_link | search_policy_shipping | ask_clarification | False | True |
| EN-LIVE-085 | after_sales | after_sales | search_policy_after_sales_then_handoff | search_policy | True | False |
| EN-LIVE-088 | after_sales | after_sales | search_policy_after_sales_then_handoff | ask_clarification | False | False |
| EN-LIVE-092 | banter_support | restock_availability | smalltalk_reply | search_product | True | True |

## 人工抽检20%样本（每5条抽1条，复核结果在最后一列填写）

| 用例 | 问题(截断) | 回答(截断) | 答案分 | 引用分 | 复核 |
|---|---|---|---|---|---|
| EN-LIVE-001 | Been tapping away forever, hon. You can see the potato girl  | The Polka Dot Bow Knit Top (SKU: SF-2001) is currently in stock with 52 units av | 0.0000 | 0.5000 |  |
| EN-LIVE-007 | Put the gray skirt up please | The Gray Midi Skirt (SKU: SF-6001) is currently in stock with 42 units available | 0.5000 | 1.0000 |  |
| EN-LIVE-013 | Do you have the blue striped pants? | Yes, we currently have the Blue Striped Wide-Leg Pants (SKU: SF-3006) in stock w | 1.0000 | 1.0000 |  |
| EN-LIVE-019 | I want the pink bow pants | We currently do not stock any pink pants with a bow design. The available pink b | 1.0000 | 1.0000 |  |
| EN-LIVE-026 | Baby wants the gray-pink jacket | The gray mid-length down jacket (SKU: SF-4005) is currently in stock with 21 uni | 1.0000 | 1.0000 |  |
| EN-LIVE-031 | Do you have the blue jeans in stock? | Yes, we have several blue jeans in stock. The Blue Straight-Leg Jeans (SKU: SF-3 | 0.5000 | 1.0000 |  |
| EN-LIVE-037 | Will the cookie pants be back? | I cannot confirm if the Cookie Wide-Leg Corduroy Pants (SKU: SF-3001) will be re | 0.5000 | 1.0000 |  |
| EN-LIVE-042 | Please pick me! I really want the denim potato girl bag | The Denim Potato-Shaped Crossbody Bag (SKU: SF-9202) is currently in stock with  | 1.0000 | 1.0000 |  |
| EN-LIVE-047 | Is link 10 having a price drop? | I cannot confirm if link 10 is having a price drop based on the provided informa | 0.5000 | 1.0000 |  |
| EN-LIVE-054 | Which link number is the vest? | The retrieved context lists five different vests, each with a specific live link | 0.0000 | 0.5000 |  |
| EN-LIVE-059 | I've got winner's luck - just drop the link and I'll buy the | The "Potato Girl" bag is available in four styles: Pink (SKU SF-9204, $29.9), Bl | 1.0000 | 0.5000 |  |
| EN-LIVE-075 | How do I style the vest? | I cannot confirm specific styling instructions for these vests as the provided c | 0.0000 | 0.5000 |  |
| EN-LIVE-080 | Do you have any shipping discounts? | Which item is it? Share the color or style and I'll find the right link and pric | 0.0000 | 0.0000 |  |
| EN-LIVE-086 | Do you have return shipping coverage? | Return shipping coverage depends on the reason for return and your specific orde | 0.0000 | 0.5000 |  |

> 未判定用例（no_points/not_applicable类）不并入答案/引用正确率。