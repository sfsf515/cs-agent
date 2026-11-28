# 评测报告 zh-v2

- 生成时间：2026-11-29T02:29:23
- 用例数：100

| 指标 | 值 |
|---|---|
| 用例数 | 100 |
| 意图准确率 | 0.8400 |
| 意图 macro-F1 | 0.8602 |
| 检索命中率@5 | 0.8028 |
| 工具调用准确率 | 0.8028 |
| 追问准确率 | 0.8600 |
| 转人工准确率 | 0.9800 |
| 拒答准确率 | — |
| 答案正确率 | 0.1700 |
| 引用正确率 | 0.4300 |
| P50 延迟(ms) | 3769 |
| P95 延迟(ms) | 4532 |
| 单轮成本(元) | 0.0000 |
| 异常条数 | 0 |

> 答案/引用正确率为LLM判定（qwen3.7-flash，判定67条；跳过：no_points=33）。按契约第8节，人工抽检20%与LLM判定两数分列、不合并，样本见文末附录。

## 失败用例（意图判错或转人工判错）

| 用例 | 期望意图 | 实际意图 | 期望行为 | 实际行为 | 追问 | 转人工 |
|---|---|---|---|---|---|---|
| ZH-LIVE-006 | restock_availability | size_fit | search_product_availability | search_product | True | True |
| ZH-LIVE-017 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-024 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-026 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-029 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-030 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-033 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-035 | restock_availability | price_link | ask_clarification | ask_clarification | True | True |
| ZH-LIVE-042 | restock_availability | banter_support | search_product_availability | reply_without_tool | True | True |
| ZH-LIVE-045 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-051 | price_link | banter_support | search_product_price_link | reply_without_tool | True | True |
| ZH-LIVE-059 | price_link | banter_support | search_product_price_link | reply_without_tool | True | True |
| ZH-LIVE-071 | material | restock_availability | ask_clarification | ask_clarification | True | True |
| ZH-LIVE-079 | shipping | shipping | search_policy_shipping | handoff | True | False |
| ZH-LIVE-081 | shipping | logistics_issue | search_policy_shipping | ask_clarification | False | True |
| ZH-LIVE-083 | shipping | logistics_issue | search_policy_shipping | ask_clarification | False | True |
| ZH-LIVE-088 | after_sales | after_sales | search_policy_after_sales_then_handoff | ask_clarification | False | False |
| ZH-LIVE-092 | banter_support | product_lookup_ambiguous | smalltalk_reply | ask_clarification | False | True |

## 人工抽检20%样本（每5条抽1条，复核结果在最后一列填写）

| 用例 | 问题(截断) | 回答(截断) | 答案分 | 引用分 | 复核 |
|---|---|---|---|---|---|
| ZH-LIVE-001 | 我扣累了宝贝！你能看见土豆妹和手套 怎么看不见我这个啊 波点蝴蝶结上了吗 | 波点蝴蝶结上衣（SKU: SF-2001）目前库存为 52 件，已上架可售 [product_SF-2001]。 土豆妹系列中，蓝色款（SF-9201）、牛仔款 | 0.5000 | 1.0000 |  |
| ZH-LIVE-007 | 灰色裙子上一下 | 我这边没有查到确切信息。灰色半身裙（SKU: SF-6001）目前库存为42件，灰色短裙（SKU: SF-6007）库存为55件，均处于有货状态 [produc | 0.5000 | 1.0000 |  |
| ZH-LIVE-013 | 有蓝色条纹裤吗 | 有的，蓝色条纹阔腿裤（SKU: SF-3006）目前有货 [product_SF-3006]。 当前库存为 58 件，价格为 36.9 USD [product | 0.5000 | 1.0000 |  |
| ZH-LIVE-018 | 蓝色围巾还有吗 | 蓝色围巾（SKU: SF-8001）目前库存为 80，有货 [product_SF-8001]。 灰色纯色针织围巾（SKU: SF-8004）当前库存为 0，暂 | 1.0000 | 1.0000 |  |
| ZH-LIVE-024 | 求饼干裤 | 想确认下您问的是哪一件？可以说一下颜色、品类，或者直播间里的昵称，我马上帮您查。 | 0.0000 | 0.0000 |  |
| ZH-LIVE-030 | 想要羽绒服 | 想确认下您问的是哪一件？可以说一下颜色、品类，或者直播间里的昵称，我马上帮您查。 | 0.5000 | 0.0000 |  |
| ZH-LIVE-036 | 马甲还有吗 | 目前所有马甲款式均有现货 [product_SF-7005]。排骨羽绒马甲（白色）库存28件 [product_SF-7005]。毛毛马甲（灰色）库存26件 [ | 0.0000 | 0.5000 |  |
| ZH-LIVE-041 | 牛角包还有吗 | 目前牛角包（SKU: SF-9205）有货，库存为 55 件 [product_SF-9205]。 该商品售价为 26.9 USD [product_SF-92 | 1.0000 | 1.0000 |  |
| ZH-LIVE-046 | 蓝色手套 几号 | 蓝色手套对应 SKU 为 SF-9301 [product_SF-9301]。尺码分为 S、M、L 三档，分别对应美国女装的 S、M、L 码 [product_ | 0.0000 | 1.0000 |  |
| ZH-LIVE-052 | 灰色裙子几号 | 灰色半身裙（Midi Skirt）是60号链接 [product_SF-6001]。 灰色短裙（Mini Skirt）是66号链接 [product_SF-60 | 0.5000 | 1.0000 |  |
| ZH-LIVE-058 | 074不是49.9吗 | 是的，High-Waist Straight Jeans 074 的价格确实是 49.9 USD [product_SF-3008]。 | 1.0000 | 1.0000 |  |
| ZH-LIVE-068 | 这个外套加绒吗 | 请问您具体指的是哪一款外套？资料中显示 SKU 为 SF-5005 的 Faux Fur Coat（毛毛外套）加绒 [product_SF-5005]。若您指的 | 0.5000 | 1.0000 |  |
| ZH-LIVE-079 | 哪里发货呀 | 我这边没有查到确切信息。请提供订单号，以便我为您查询具体的发货仓库或物流详情。  已为您转接人工客服，工单号 T-20261129-0001。 | 0.0000 | 0.0000 |  |
| ZH-LIVE-084 | 大概多久发货072大概多久发货 | 常规订单默认处理时间为 1-2 个工作日 [policy_tiktok_shipping_us_zh]。 若为缺货补发，处理时间为 3-15 个工作日 [pol | 0.0000 | 0.0000 |  |

> 未判定用例（no_points/not_applicable类）不并入答案/引用正确率。