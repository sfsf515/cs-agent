# 评测报告 zh-v2

- 生成时间：2026-11-29T13:26:11
- 用例数：100

| 指标 | 值 |
|---|---|
| 用例数 | 100 |
| 意图准确率 | 0.9200 |
| 意图 macro-F1 | 0.9143 |
| 检索命中率@5 | 0.9155 |
| 工具调用准确率 | 0.9014 |
| 追问准确率 | 0.9200 |
| 转人工准确率 | 0.9700 |
| 拒答准确率 | — |
| 答案正确率 | 0.2800 |
| 引用正确率 | 0.5200 |
| P50 延迟(ms) | 3841 |
| P95 延迟(ms) | 4733 |
| 单轮成本(元) | 0.0005 |
| 异常条数 | 0 |

> 答案/引用正确率为LLM判定（qwen3.7-flash，判定67条；跳过：no_points=33）。按契约第8节，人工抽检20%与LLM判定两数分列、不合并，样本见文末附录。

## 失败用例（意图判错或转人工判错）

| 用例 | 期望意图 | 实际意图 | 期望行为 | 实际行为 | 追问 | 转人工 |
|---|---|---|---|---|---|---|
| ZH-LIVE-029 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-033 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-035 | restock_availability | price_link | ask_clarification | ask_clarification | True | True |
| ZH-LIVE-045 | restock_availability | product_lookup_ambiguous | search_product_availability | ask_clarification | False | True |
| ZH-LIVE-071 | material | styling | ask_clarification | ask_clarification | True | True |
| ZH-LIVE-075 | styling | styling | search_product_then_generate_styling_reply | handoff | True | False |
| ZH-LIVE-081 | shipping | logistics_issue | search_policy_shipping | ask_clarification | False | True |
| ZH-LIVE-083 | shipping | logistics_issue | search_policy_shipping | ask_clarification | False | True |
| ZH-LIVE-085 | after_sales | after_sales | search_policy_after_sales_then_handoff | search_policy | True | False |
| ZH-LIVE-088 | after_sales | after_sales | search_policy_after_sales_then_handoff | ask_clarification | False | False |
| ZH-LIVE-092 | banter_support | restock_availability | smalltalk_reply | search_product | True | True |

## 人工抽检20%样本（每5条抽1条，复核结果在最后一列填写）

| 用例 | 问题(截断) | 回答(截断) | 答案分 | 引用分 | 复核 |
|---|---|---|---|---|---|
| ZH-LIVE-001 | 我扣累了宝贝！你能看见土豆妹和手套 怎么看不见我这个啊 波点蝴蝶结上了吗 | 波点蝴蝶结上衣（SKU: SF-2001）目前有货，库存为 52 件 [product_SF-2001]。 该商品当前价格为 35.9 USD [product | 0.5000 | 1.0000 |  |
| ZH-LIVE-007 | 灰色裙子上一下 | 目前灰色半身裙（SKU: SF-6001）库存为 42 件，灰色短裙（SKU: SF-6007）库存为 55 件 [product_SF-6001] [prod | 0.5000 | 1.0000 |  |
| ZH-LIVE-013 | 有蓝色条纹裤吗 | 有蓝色条纹裤在售 [product_SF-3006]。 商品名为 Blue Striped Wide-Leg Pants，当前库存为 58 件 [product | 1.0000 | 1.0000 |  |
| ZH-LIVE-018 | 蓝色围巾还有吗 | 蓝色围巾（SKU: SF-8001）目前库存为 80，有货 [product_SF-8001]。 如果您指的是灰色纯色针织围巾（SKU: SF-8004），目前 | 1.0000 | 1.0000 |  |
| ZH-LIVE-024 | 求饼干裤 | 饼干裤（SKU: SF-3001）目前库存为 90 件，处于可售状态 [product_SF-3001]。该商品售价为 39.9 USD，材质为灯芯绒 [pro | 1.0000 | 1.0000 |  |
| ZH-LIVE-030 | 想要羽绒服 | 目前库存充足的款式有：米色长款羽绒服（SKU: SF-4002，价格 $89.9）[product_SF-4002]、灰色中长款羽绒服（SKU: SF-4005 | 0.5000 | 1.0000 |  |
| ZH-LIVE-036 | 马甲还有吗 | 目前所有马甲款式均有现货，无需等待补货 [product_SF-7005]。具体库存如下：排骨羽绒马甲（SF-7005）28件、毛毛马甲（SF-7001）26件 | 0.0000 | 0.5000 |  |
| ZH-LIVE-041 | 牛角包还有吗 | 牛角包（SKU: SF-9205）目前库存为 55 件，有货 [product_SF-9205]。 | 0.5000 | 1.0000 |  |
| ZH-LIVE-046 | 蓝色手套 几号 | 蓝色手套（SKU: SF-9301）的直播链接号是 110 [product_SF-9301]。 该商品目前库存为 90 件，价格为 12.9 美元 [prod | 1.0000 | 1.0000 |  |
| ZH-LIVE-052 | 灰色裙子几号 | 灰色半身裙（SKU: SF-6001）的直播链接号是 60 [product_SF-6001]。 灰色短裙（SKU: SF-6007）的直播链接号是 66 [p | 0.5000 | 1.0000 |  |
| ZH-LIVE-058 | 074不是49.9吗 | 是的，High-Waist Straight Jeans 074 的价格确实是 49.9 USD [product_SF-3008]。该商品目前库存为 33 件 | 1.0000 | 1.0000 |  |
| ZH-LIVE-068 | 这个外套加绒吗 | 您未指定具体外套，目前资料中仅有一款外套 [product_SF-5005]。该款 Faux Fur Coat 材质为仿皮草，明确标注无抓绒内衬 [produc | 0.0000 | 0.0000 |  |
| ZH-LIVE-079 | 哪里发货呀 | 我这边没有查到确切信息。请提供订单号，以便查询具体发货地 [policy_amazon_shipping_us_zh]。 | 0.5000 | 1.0000 |  |
| ZH-LIVE-084 | 大概多久发货072大概多久发货 | 资料中未包含订单“072”的具体发货时间，请提供完整订单号以便查询 [policy_amazon_shipping_us_zh]。 亚马逊不公布所有标准订单的固 | 0.5000 | 1.0000 |  |

> 未判定用例（no_points/not_applicable类）不并入答案/引用正确率。