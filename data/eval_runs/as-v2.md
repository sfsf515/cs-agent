# 评测报告 as-v2

- 生成时间：2026-11-29T01:25:28
- 用例数：80

| 指标 | 值 |
|---|---|
| 用例数 | 80 |
| 意图准确率 | 0.7000 |
| 意图 macro-F1 | 0.7157 |
| 检索命中率@5 | 0.8571 |
| 工具调用准确率 | 0.7500 |
| 追问准确率 | 0.8625 |
| 转人工准确率 | 0.7375 |
| 拒答准确率 | — |
| 答案正确率 | — |
| 引用正确率 | — |
| P50 延迟(ms) | 4334 |
| P95 延迟(ms) | 5017 |
| 单轮成本(元) | 0.0000 |
| 异常条数 | 0 |

## 失败用例（意图判错或转人工判错）

| 用例 | 期望意图 | 实际意图 | 期望行为 | 实际行为 | 追问 | 转人工 |
|---|---|---|---|---|---|---|
| AS-016 | refund_return | complaint | empathize_explain_timeline_warn_chargeback_then_handoff | handoff | True | True |
| AS-017 | refund_return | refund_return | apply_defect_exception_and_refund_components_then_handoff | search_policy | True | False |
| AS-018 | refund_return | refund_return | explain_rejection_appeal_then_handoff_zh | search_policy | True | False |
| AS-021 | logistics_issue | compensation | explain_delivery_guarantee_refund | search_policy | True | True |
| AS-022 | logistics_issue | shipping | explain_quote_at_checkout | search_policy | True | True |
| AS-025 | logistics_issue | refund_return | ask_order_id_then_explain_rts_refund | search_policy | False | True |
| AS-032 | logistics_issue | compensation | explain_available_remedies_then_handoff | search_policy | True | False |
| AS-033 | logistics_issue | complaint | check_atoz_eligibility_then_handoff_zh | handoff | True | True |
| AS-034 | logistics_issue | refund_return | explain_lost_package_remedies_then_handoff | search_policy | True | False |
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
| AS-050 | compensation | refund_return | confirm_refund_without_return_threshold | search_policy | True | True |
| AS-051 | compensation | logistics_issue | apply_delivery_guarantee_zh | ask_clarification | False | True |
| AS-053 | compensation | refund_return | validate_partial_refund_range | search_policy | True | True |
| AS-054 | compensation | complaint | explain_damage_deduction_range | handoff | True | False |
| AS-056 | compensation | logistics_issue | state_claim_deadline | ask_clarification | False | True |
| AS-057 | compensation | refund_return | explain_damage_deduction_range_zh | search_policy | True | True |
| AS-059 | compensation | compensation | explain_no_consequential_damages_then_handoff | search_policy | True | False |
| AS-061 | order_payment | refund_return | explain_cancel_before_dispatch | search_policy | True | True |
| AS-062 | order_payment | price_link | explain_checkout_shipping_quote | ask_clarification | False | True |
| AS-066 | order_payment | refund_return | cancel_then_reorder | search_policy | True | True |
| AS-068 | order_payment | order_payment | verify_order_then_handoff | search_policy | True | False |
| AS-069 | complaint | complaint | empathize_then_explain_timing | handoff | True | False |
| AS-073 | complaint | complaint | explain_atoz_after_no_response | handoff | True | False |
| AS-074 | complaint | complaint | validate_not_as_described | handoff | True | False |
| AS-075 | complaint | complaint | validate_not_as_described_zh | handoff | True | False |
| AS-079 | complaint | refund_return | empathize_explain_app_constraint_then_handoff | search_policy | True | False |
| AS-080 | complaint | refund_return | explain_app_only_then_handoff_zh | search_policy | True | False |

> 答案正确率与引用正确率需要知识库答案键，当前为空时显示为 —。