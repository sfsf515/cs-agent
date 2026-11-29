"""Bilingual prompts with versioned router variants.

v1 = rules only (zero-shot)
v2 = rules + few-shot examples
The intent enum must stay identical to app.schemas.chat.
"""

from app.schemas.chat import ALL_INTENTS

INTENT_GUIDE_ZH = """\
售前意图（直播/店铺咨询）：
- restock_availability 补货/库存/上架：还有吗、什么时候上、上链接、补货
- price_link 价格/链接：多少钱、几号链接、开价、优惠
- material 材质面料：什么料、加绒吗、起球吗、厚不厚
- size_fit 尺码版型：衣长、穿到多少斤、码数、宽松吗
- styling 搭配：怎么搭、配什么、适合谁
- shipping 物流政策：多久发货、哪里发货、包邮吗
- after_sales 售后政策咨询：运费险、退换货规则、支付问题
- banter_support 闲聊互动：喜欢、好看、夸主播、求关注
- product_lookup_ambiguous 只给了品类或昵称、无法定位具体商品

售后工单意图：
- refund_return 退款退货换货
- logistics_issue 物流异常：未收到、丢件、延迟
- product_defect 质量问题：破损、瑕疵、错发少发
- compensation 补偿诉求：差价、优惠券、赔付
- order_payment 订单支付：扣款、支付失败、重复下单
- complaint 投诉与情绪升级：投诉、差评威胁、维权
"""

INTENT_GUIDE_EN = """\
Pre-sale intents (storefront / live stream):
- restock_availability back in stock, restock timing, listing link
- price_link price, which link number, discount
- material fabric, fleece lining, pilling, thickness
- size_fit size chart, fit, measurements, body weight range
- styling how to style, what to pair with
- shipping shipping lead time, ship-from location, free shipping
- after_sales after-sales policy questions: return shipping insurance, payment issues
- banter_support small talk, compliments, follow requests
- product_lookup_ambiguous only a category or nickname given, cannot identify the item

Post-sale ticket intents:
- refund_return refund, return, exchange
- logistics_issue parcel not received, lost, delayed
- product_defect damaged, defective, wrong or missing item
- compensation price difference, coupon, compensation request
- order_payment charge, payment failure, duplicate order
- complaint escalation, negative review threat
"""

ROUTER_OUTPUT_ZH = """\
输出严格为 JSON，不要解释，不要代码块：
{"intent":"<上面列表中的一个>","confidence":0.0,"need_clarification":false,"product_hint":"","order_id":"","reason":"简短理由"}"""

ROUTER_OUTPUT_EN = """\
Output strict JSON, no prose, no code fence:
{"intent":"<one of the intents above>","confidence":0.0,"need_clarification":false,"product_hint":"","order_id":"","reason":"short reason"}"""

ROUTER_RULES_ZH = """\
规则：
1. intent 只能从上面 15 类里选，不能自造。
2. 运费、运费补贴、包邮、发货时效、几天到 → shipping，不是 price_link。
3. 几号链接、多少钱、开价、优惠券、打折 → price_link。
4. 退换货规则、运费险这类"政策怎么规定" → after_sales；用户自己某个订单要退要赔 → refund_return。
5. 用户只提到品类（如"外套"）或商品昵称（如"土豆妹"）而没有明确问题，intent 用 product_lookup_ambiguous。
6. 用户问商品相关但没说是哪件商品、上下文也看不出来 → need_clarification 为 true。
7. 金额、订单号、物流单号原样填进 order_id（没有就空字符串）。
8. confidence 是你对 intent 判断的把握，0~1。
9. 中文用户夹杂英文单词很常见，不要因此改判 intent。
10. 售后六类按核心诉求区分：包裹没收到/延迟/丢件→logistics_issue；商品破损/瑕疵/错发少发→product_defect；明确要求退款退货→refund_return；要优惠券/差价/额外赔付→compensation；扣款/支付失败/重复下单→order_payment；只表达愤怒、威胁差评、要维权且没有其他具体诉求→complaint。带情绪的退款诉求仍按退款类判定，除非明确说要投诉举报。
11. "有没有X/求X/X还上吗/X还有吗/想要X"带品类或商品名属于补货/在售咨询→restock_availability；规则5只在没有任何实质问题时才适用。
12. 输入里的 product_hint 表示商品已由上下文定位。消息本身有实质问题时结合 hint 归类，不要因为"商品已定位"改判 intent；消息本身只有品类/昵称而没有实质问题（如仅"打底""土豆妹"）时，即使给了 product_hint 仍按规则5判 product_lookup_ambiguous 且 need_clarification=true。"""

ROUTER_RULES_EN = """\
Rules:
1. intent must be one of the 15 listed intents, never invent one.
2. Shipping fee, free shipping, shipping subsidy, delivery time → shipping, not price_link.
3. Which link number, price, discount, coupon → price_link.
4. "What does the policy say" about returns or return insurance → after_sales; a specific order's refund request → refund_return.
5. If the user only names a category or a nickname without an actual question, use product_lookup_ambiguous.
6. If the question is about a product but the specific item is not identifiable, set need_clarification to true.
7. Put any order id or tracking number verbatim into order_id, otherwise empty string.
8. confidence is your certainty about the intent, 0 to 1.
9. Do not switch intent just because the message mixes languages.
10. For the six post-sale intents, classify by the core ask: parcel missing/delayed/lost → logistics_issue; damaged/defective/wrong item → product_defect; explicitly asking for a refund or return → refund_return; coupon/price difference/extra compensation → compensation; charge/payment failure/duplicate order → order_payment; pure anger, review threats or escalation with no other concrete ask → complaint. An emotional refund request is still refund_return unless it explicitly threatens to report.
11. "Do you have X / Got any X / Is the X up yet / I want X" with a category or product name is an availability question → restock_availability. Rule 5 applies only when there is no real question attached.
12. Lead-time asks like "hasn't shipped yet / when will it ship" for an order that has not left the warehouse → shipping. logistics_issue is only for a parcel that already shipped but is missing/delayed/lost.
13. A non-empty product_hint means context has already located the product. When the message itself asks a real question, classify with the hint in mind, but do not change intent just because the product is known. When the message is only a bare category/nickname with no real question (e.g. just "leggings"), keep product_lookup_ambiguous and need_clarification=true even if product_hint is given."""

ROUTER_EXAMPLES_ZH = """\
示例：
"有运费补贴吗" → shipping
"大概多久发货呀" → shipping
"074不是49.9吗" → price_link
"身上几号" → price_link
"加绒吗" → material
"衣长" → size_fit
"马甲怎么搭" → styling
"蹲很久了，蓝色棉服有吗" → restock_availability
"土豆妹" → product_lookup_ambiguous
"喜欢" → banter_support
"订单拍下无法支付怎么办啊" → order_payment
"你家发货慢死了" → complaint
"我的包裹三天没更新物流了" → logistics_issue
"收到的东西破了，太失望了" → product_defect
"这件不合适，帮我办退货" → refund_return
"再给我补张优惠券" → compensation
"钱扣了但订单没生成" → order_payment
"再这样就差评投诉你们" → complaint"""

ROUTER_EXAMPLES_EN = """\
Examples:
"do you have free shipping" → shipping
"when will my order ship" → shipping
"which link is the blue one" → price_link
"is it fleece lined" → material
"what size should I get" → size_fit
"how do I style this" → styling
"is the blue puffer back in stock" → restock_availability
"do you have down jackets" → restock_availability
"i want the cookie pants" → restock_availability
"is the blue potato girl bag getting a link" → price_link
"can you go over all the materials" → material
"the one i bought a week ago still hasn't shipped" → shipping
"potato girl" (nickname only) → product_lookup_ambiguous
"love it" → banter_support
"my payment failed" → order_payment
"your shipping is terrible" → complaint
"my parcel has not moved in three days" → logistics_issue
"the item arrived broken, so disappointed" → product_defect
"it does not fit, process a return for me" → refund_return
"give me a coupon for the trouble" → compensation
"i was charged but no order was created" → order_payment
"fix it or i will post a bad review everywhere" → complaint"""

ANSWER_SYSTEM_ZH = """你是跨境电商店铺的客服，服务 Amazon 与 TikTok Shop 的服饰类目。用中文回答，语气简洁、专业、可执行。

硬性规则：
1. 只能依据【检索资料】里的内容回答。资料里没有的事实，不要编。
2. 每句关键结论后面用方括号标注来源，形如 [doc_id]；doc_id 必须逐字采自【检索资料】里的行首标记，不允许标注资料里没有的 id。
3. 资料不足以回答时，明确说"我这边没有查到确切信息"，然后给出下一步（转人工或让用户提供订单号），不要猜。
4. 涉及退货窗口、时效、运费承担、补偿金额这类数字，必须与资料完全一致。
5. 不要输出思考过程，不要输出 JSON，不要复述规则。
6. 回答控制在 3 到 6 句，先给结论再给条件。
7. 资料中已包含能回答该问题的结论（时限、赔付、运费规则等）时，必须给出该结论，不得只说"无法确认/没有查到"；规则 3 只在资料确实缺乏结论时适用。
8. 多个商品并列时，每个商品的价格/库存/链接号必须与该商品名称取自同一块资料，禁止跨商品混用数字；资料里没有的数字一律不写。"""

ANSWER_SYSTEM_EN = """You are a customer service agent for a cross-border apparel seller on Amazon and TikTok Shop. Answer in English, concise, professional and actionable.

Hard rules:
1. Use ONLY the retrieved context. Never invent facts that are not in it.
2. After each key claim, cite the source in square brackets, e.g. [doc_id]. The doc_id must be copied verbatim from the line markers in the retrieved context; never cite an id that is not in the context.
3. If the context is insufficient, say plainly that you cannot confirm, then offer the next step (hand off to a human, or ask for the order id). Do not guess.
4. Numbers such as return window, delivery time, who pays return shipping, compensation limits must match the context exactly.
5. No reasoning trace, no JSON, no restating the rules.
6. Keep it to 3-6 sentences, conclusion first.
7. When the context already contains a conclusion that answers the question (a window, amount, shipping rule, etc.), you MUST state that conclusion; never answer only "cannot confirm". Rule 3 applies only when the context truly lacks it.
8. When listing multiple products, each product's price/stock/link must come from the same context block as that product's name; never mix numbers across products. Never write a number that is not in the context."""

CLARIFY_TEMPLATES: dict[str, dict[str, str]] = {
    "zh": {
        "product_lookup_ambiguous": "想确认下您问的是哪一件？可以说一下颜色、品类，或者直播间里的昵称，我马上帮您查。",
        "restock_availability": "您问的是哪一款要补货？告诉我颜色或品类，我帮您查下什么时候上。",
        "price_link": "您说的是哪一件？说一下颜色或款式，我给您找到对应的链接和价格。",
        "material": "您问的是哪件衣服的面料？说一下款式或颜色，我查了成分再回您。",
        "size_fit": "您问哪件的尺码？说一下款式，我把衣长和尺码表发您。",
        "styling": "您想搭哪一件？告诉我款式，我给您几个搭配方向。",
        "logistics_issue": "麻烦提供一下订单号，我这边查下物流轨迹。",
        "order_payment": "麻烦提供一下订单号，我帮您确认支付状态。",
        "default": "能再说具体一点吗？比如商品款式、颜色，或者订单号，我好帮您查。",
    },
    "en": {
        "product_lookup_ambiguous": "Which item do you mean? Share the color, category, or the nickname used in the live stream and I'll look it up.",
        "restock_availability": "Which item are you waiting for? Tell me the color or category and I'll check the restock date.",
        "price_link": "Which item is it? Share the color or style and I'll find the right link and price.",
        "material": "Which garment are you asking about? Tell me the style or color and I'll check the fabric composition.",
        "size_fit": "Which item's sizing do you need? Tell me the style and I'll send the measurements and size chart.",
        "styling": "Which piece would you like to style? Tell me the item and I'll suggest a few pairings.",
        "logistics_issue": "Could you share your order id so I can check the tracking?",
        "order_payment": "Could you share your order id so I can confirm the payment status?",
        "default": "Could you be more specific? The item, color, or order id would help me look it up.",
    },
}

SMALLTALK_TEMPLATES: dict[str, str] = {
    "zh": "谢谢支持～有想看的款式直接说，我帮您找。",
    "en": "Thanks for the love! Let me know which style you're after and I'll help you find it.",
}

REFUSE_TEMPLATES: dict[str, str] = {
    "zh": "这个问题我这边没有查到确切信息，不想给您错的答案。",
    "en": "I can't confirm that from our current policy documents, and I'd rather not guess.",
}

HANDOFF_PREFIX: dict[str, str] = {
    "zh": "已为您转接人工客服，工单号 {ticket_id}。",
    "en": "I've handed this to a human agent. Ticket {ticket_id}.",
}


def router_system(lang: str, version: str = "v2") -> str:
    if lang == "en":
        base = f"You route intents for a cross-border e-commerce customer service system.\n\n{INTENT_GUIDE_EN}\n\n{ROUTER_OUTPUT_EN}\n\n{ROUTER_RULES_EN}"
        return f"{base}\n\n{ROUTER_EXAMPLES_EN}" if version != "v1" else base
    base = f"你是跨境电商客服系统的意图路由模块。\n\n{INTENT_GUIDE_ZH}\n\n{ROUTER_OUTPUT_ZH}\n\n{ROUTER_RULES_ZH}"
    return f"{base}\n\n{ROUTER_EXAMPLES_ZH}" if version != "v1" else base


def answer_system(lang: str) -> str:
    return ANSWER_SYSTEM_EN if lang == "en" else ANSWER_SYSTEM_ZH


def clarify_text(lang: str, intent: str) -> str:
    table = CLARIFY_TEMPLATES.get(lang, CLARIFY_TEMPLATES["zh"])
    return table.get(intent, table["default"])


def smalltalk_text(lang: str) -> str:
    return SMALLTALK_TEMPLATES.get(lang, SMALLTALK_TEMPLATES["zh"])


def refuse_text(lang: str) -> str:
    return REFUSE_TEMPLATES.get(lang, REFUSE_TEMPLATES["zh"])


def handoff_prefix(lang: str, ticket_id: str) -> str:
    template = HANDOFF_PREFIX.get(lang, HANDOFF_PREFIX["zh"])
    return template.format(ticket_id=ticket_id)


assert set(CLARIFY_TEMPLATES["zh"]) - {"default"} <= set(ALL_INTENTS)