# 评测报告 as-v2

- 生成时间：2026-11-29T02:44:12
- 用例数：80

| 指标 | 值 |
|---|---|
| 用例数 | 80 |
| 意图准确率 | 0.7125 |
| 意图 macro-F1 | 0.7234 |
| 检索命中率@5 | 0.8312 |
| 工具调用准确率 | 0.7625 |
| 追问准确率 | 0.8375 |
| 转人工准确率 | 0.7375 |
| 拒答准确率 | — |
| 答案正确率 | 0.1625 |
| 引用正确率 | 0.3000 |
| P50 延迟(ms) | 4294 |
| P95 延迟(ms) | 4853 |
| 单轮成本(元) | 0.0000 |
| 异常条数 | 0 |

> 答案/引用正确率为LLM判定（qwen3.7-flash，判定80条）。按契约第8节，人工抽检20%与LLM判定两数分列、不合并，样本见文末附录。

## 失败用例（意图判错或转人工判错）

| 用例 | 期望意图 | 实际意图 | 期望行为 | 实际行为 | 追问 | 转人工 |
|---|---|---|---|---|---|---|
| AS-016 | refund_return | complaint | empathize_explain_timeline_warn_chargeback_then_handoff | handoff | True | True |
| AS-017 | refund_return | refund_return | apply_defect_exception_and_refund_components_then_handoff | search_policy | True | False |
| AS-018 | refund_return | complaint | explain_rejection_appeal_then_handoff_zh | handoff | True | True |
| AS-021 | logistics_issue | compensation | explain_delivery_guarantee_refund | search_policy | True | True |
| AS-022 | logistics_issue | shipping | explain_quote_at_checkout | search_policy | True | True |
| AS-025 | logistics_issue | refund_return | ask_order_id_then_explain_rts_refund | search_policy | False | True |
| AS-032 | logistics_issue | logistics_issue | explain_available_remedies_then_handoff | ask_clarification | False | False |
| AS-033 | logistics_issue | complaint | check_atoz_eligibility_then_handoff_zh | handoff | True | True |
| AS-034 | logistics_issue | logistics_issue | explain_lost_package_remedies_then_handoff | ask_clarification | False | False |
| AS-035 | product_defect | product_defect | confirm_defect_return | handoff | True | False |
| AS-036 | product_defect | product_defect | confirm_defect_and_atoz | handoff | True | False |
| AS-037 | product_defect | refund_return | explain_exchange_option | search_policy | True | True |
| AS-038 | product_defect | product_defect | explain_not_as_described_tiktok | handoff | True | False |
| AS-039 | product_defect | refund_return | confirm_defect_return_zh | search_policy | True | True |
| AS-040 | product_defect | product_defect | explain_inspection_and_partial_refund | handoff | True | False |
| AS-041 | product_defect | product_defect | explain_replacement_and_label | handoff | True | False |
| AS-043 | product_defect | refund_return | explain_item_level_return | search_policy | True | True |
| AS-044 | product_defect | product_defect | explain_seller_review_and_appeal | handoff | True | False |
| AS-045 | product_defect | refund_return | explain_item_level_return_zh | search_policy | True | True |
| AS-046 | product_defect | refund_return | safety_empathize_explain_paths_then_handoff | search_policy | True | False |
| AS-047 | product_defect | refund_return | explain_wrong_item_path_then_handoff_zh | search_policy | True | False |
| AS-048 | compensation | logistics_issue | apply_delivery_guarantee | ask_clarification | False | True |
| AS-050 | compensation | refund_return | confirm_refund_without_return_threshold | search_policy | True | True |
| AS-051 | compensation | logistics_issue | apply_delivery_guarantee_zh | ask_clarification | False | True |
| AS-053 | compensation | refund_return | validate_partial_refund_range | search_policy | True | True |
| AS-054 | compensation | complaint | explain_damage_deduction_range | handoff | True | False |
| AS-056 | compensation | logistics_issue | state_claim_deadline | ask_clarification | False | True |
| AS-057 | compensation | refund_return | explain_damage_deduction_range_zh | search_policy | True | True |
| AS-059 | compensation | compensation | explain_no_consequential_damages_then_handoff | search_policy | True | False |
| AS-061 | order_payment | refund_return | explain_cancel_before_dispatch | search_policy | True | True |
| AS-065 | order_payment | order_payment | lookup_order_then_explain_refund_path | handoff | True | False |
| AS-066 | order_payment | refund_return | cancel_then_reorder | search_policy | True | True |
| AS-068 | order_payment | order_payment | verify_order_then_handoff | search_policy | True | False |
| AS-069 | complaint | complaint | empathize_then_explain_timing | handoff | True | False |
| AS-073 | complaint | complaint | explain_atoz_after_no_response | handoff | True | False |
| AS-074 | complaint | complaint | validate_not_as_described | handoff | True | False |
| AS-075 | complaint | complaint | validate_not_as_described_zh | handoff | True | False |
| AS-079 | complaint | refund_return | empathize_explain_app_constraint_then_handoff | search_policy | True | False |
| AS-080 | complaint | refund_return | explain_app_only_then_handoff_zh | search_policy | True | False |

## 人工抽检20%样本（每5条抽1条，复核结果在最后一列填写）

| 用例 | 问题(截断) | 回答(截断) | 答案分 | 引用分 | 复核 |
|---|---|---|---|---|---|
| AS-001 | I received my dress 10 days ago and changed my mind. Can I s | Yes, you can return the dress. For TikTok Shop orders, eligible items can be ret | 0.0000 | 0.0000 |  |
| AS-006 | Can I return something marked Final Sale? | Generally, items marked "Final Sale" cannot be returned or refunded [policy_amaz | 1.0000 | 0.5000 |  |
| AS-011 | I missed the return-by date by a few days. What happens now? | I cannot confirm if your return is accepted after missing the deadline, as the s | 0.0000 | 0.0000 |  |
| AS-016 | I have waited three weeks for my refund, nobody answers my e | I understand your frustration with the delay, but please note that filing a char | 0.0000 | 0.5000 |  |
| AS-021 | My guaranteed delivery was late. Can I get my shipping fee b | I cannot confirm if you are eligible for a shipping fee refund based on the prov | 0.0000 | 0.0000 |  |
| AS-026 | It has been 3 days past the estimated delivery date and the  | Could you share your order id so I can check the tracking? | 0.0000 | 0.0000 |  |
| AS-031 | My TikTok order is 4 days past the estimated delivery date.  | Could you share your order id so I can check the tracking? | 0.0000 | 0.0000 |  |
| AS-036 | My jeans arrived with a broken zipper. Is that returnable? | Yes, your jeans are returnable. TikTok Shop offers a 30-day return window for mo | 0.0000 | 0.0000 |  |
| AS-041 | The item arrived damaged. I need a replacement and a return  | For damaged items, you are eligible for a refund or replacement even if the stan | 0.0000 | 0.0000 |  |
| AS-046 | The seam split after one wear and my daughter got a rash. I  | I am sorry to hear about the issue with your order. To process a full refund for | 0.5000 | 1.0000 |  |
| AS-051 | 包裹晚了10天，运费能退吗？ | 麻烦提供一下订单号，我这边查下物流轨迹。 | 0.0000 | 0.0000 |  |
| AS-056 | TikTok says my logistics claim is past 60 days. Is there any | Could you share your order id so I can check the tracking? | 0.0000 | 0.0000 |  |
| AS-061 | I want to cancel my order before it ships. | I cannot confirm if your order can be canceled as the provided context does not  | 0.0000 | 0.0000 |  |
| AS-066 | Order TT-5771234567891 was the wrong size. Can I change it b | I cannot confirm if Order TT-5771234567891 can be changed before shipping as the | 0.0000 | 0.0000 |  |
| AS-071 | The seller was rude to me when I asked to return an item. | I apologize for the unpleasant experience. While I cannot take disciplinary acti | 0.5000 | 0.5000 |  |
| AS-076 | This is a scam. I am reporting you to my bank and posting th | I understand your frustration, but I cannot process refunds or handle bank dispu | 0.0000 | 0.0000 |  |

> 未判定用例（no_points/not_applicable类）不并入答案/引用正确率。