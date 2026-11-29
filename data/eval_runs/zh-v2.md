# 评测报告 zh-v2

- 生成时间：2026-11-29T11:27:43
- 用例数：100

| 指标 | 值 |
|---|---|
| 用例数 | 100 |
| 意图准确率 | 0.9200 |
| 意图 macro-F1 | 0.9143 |
| 检索命中率@5 | 0.9155 |
| 工具调用准确率 | 0.9155 |
| 追问准确率 | 0.9200 |
| 转人工准确率 | 0.9900 |
| 拒答准确率 | — |
| 答案正确率 | 0.2600 |
| 引用正确率 | 0.5000 |
| P50 延迟(ms) | 3908 |
| P95 延迟(ms) | 4927 |
| 单轮成本(元) | 0.0000 |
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
| ZH-LIVE-081 | shipping | logistics_issue | search_policy_shipping | ask_clarification | False | True |
| ZH-LIVE-083 | shipping | logistics_issue | search_policy_shipping | ask_clarification | False | True |
| ZH-LIVE-088 | after_sales | after_sales | search_policy_after_sales_then_handoff | ask_clarification | False | False |
| ZH-LIVE-092 | banter_support | restock_availability | smalltalk_reply | search_product | True | True |

## 人工抽检20%样本（每5条抽1条，复核结果在最后一列填写）

| 用例 | 问题(截断) | 回答(截断) | 答案分 | 引用分 | 复核 |
|---|---|---|---|---|---|
| ZH-LIVE-001 | 我扣累了宝贝！你能看见土豆妹和手套 怎么看不见我这个啊 波点蝴蝶结上了吗 | 波点蝴蝶结上衣（SKU: SF-2001）目前有货，库存为 52 件 [product_SF-2001]。 蓝色土豆妹包（SKU: SF-9201）有货，库存为 | 0.5000 | 1.0000 |  |
| ZH-LIVE-007 | 灰色裙子上一下 | 目前灰色半身裙（SKU: SF-6001）有货，库存为42件 [product_SF-6001]。 灰色短裙（SKU: SF-6007）也有货，库存为55件 [ | 0.5000 | 1.0000 |  |
| ZH-LIVE-013 | 有蓝色条纹裤吗 | 有的，目前有蓝色条纹阔腿裤（SKU: SF-3006）在售 [product_SF-3006]。 当前库存为 58 件，价格为 36.9 USD [produc | 1.0000 | 1.0000 |  |
| ZH-LIVE-018 | 蓝色围巾还有吗 | 蓝色围巾（SKU: SF-8001）目前库存为 80，有货 [product_SF-8001]。 灰色纯色针织围巾（SKU: SF-8004）显示库存为 0，暂 | 1.0000 | 1.0000 |  |
| ZH-LIVE-024 | 求饼干裤 | 饼干裤（SKU: SF-3001）目前库存为 90 件，有货 [product_SF-3001]。 该商品售价为 39.9 USD，材质为灯芯绒 [produc | 1.0000 | 1.0000 |  |
| ZH-LIVE-030 | 想要羽绒服 | 目前库存充足的款式有：米色长款羽绒服（SF-4002，$89.9）、灰色中长款羽绒服（SF-4005，$82.9）和紫色轻薄羽绒服（SF-4004，$59.9） | 0.5000 | 1.0000 |  |
| ZH-LIVE-036 | 马甲还有吗 | 目前所有马甲款式均有现货，具体库存如下：排骨羽绒马甲（SF-7005）28件 [product_SF-7005]、毛毛马甲（SF-7001）26件 [produ | 0.0000 | 0.5000 |  |
| ZH-LIVE-041 | 牛角包还有吗 | 目前牛角包（SKU: SF-9205）有货，库存为 55 件 [product_SF-9205]。 该商品价格为 26.9 USD，材质为 PU 皮革 [pro | 1.0000 | 1.0000 |  |
| ZH-LIVE-046 | 蓝色手套 几号 | 蓝色手套对应 SKU 为 SF-9301 [product_SF-9301]。 尺码分为 S、M、L 三档，分别对应美国女装的 S、M、L 码 [product | 0.0000 | 1.0000 |  |
| ZH-LIVE-052 | 灰色裙子几号 | 灰色半身裙（Midi Skirt）对应链接 60 [product_SF-6001]。 灰色短裙（Mini Skirt）对应链接 66 [product_SF- | 1.0000 | 1.0000 |  |
| ZH-LIVE-058 | 074不是49.9吗 | 是的，High-Waist Straight Jeans 074 的价格确实是 49.9 USD [product_SF-3008]。 | 1.0000 | 1.0000 |  |
| ZH-LIVE-068 | 这个外套加绒吗 | 您未指定具体款式，不同外套的加绒情况如下：[product_SF-5005] 毛毛外套（Faux Fur Coat）面料为仿皮草，资料未标注有内衬抓绒。[pro | 0.0000 | 0.0000 |  |
| ZH-LIVE-079 | 哪里发货呀 | 我这边没有查到确切信息。请提供订单号，以便查询具体发货地 [policy_amazon_shipping_us_zh]。 | 0.5000 | 1.0000 |  |
| ZH-LIVE-084 | 大概多久发货072大概多久发货 | 我这边没有查到确切信息。[policy_amazon_shipping_us_en] 亚马逊不公布统一的固定运输时间，具体时效取决于所选的配送速度和商品重量/尺 | 1.0000 | 0.5000 |  |

> 未判定用例（no_points/not_applicable类）不并入答案/引用正确率。