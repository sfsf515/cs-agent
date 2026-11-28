/**
 * Mock data + mock implementations for every endpoint the console uses.
 * Set USE_MOCK=false in api/config.ts to hit the real FastAPI backend.
 *
 * Mock behaviour is intentionally stateful: chat handoff creates a ticket that
 * shows up under /tickets, ticket transitions mutate the list, and eval runs
 * go through a short running -> completed lifecycle so polling is exercised.
 */

import { delay } from './client'
import type {
  ChatRequest,
  ChatResponse,
  Citation,
  EvalCaseResult,
  EvalCompareResponse,
  EvalMetrics,
  EvalRun,
  EvalRunParams,
  EvalRunStatus,
  Lang,
  PendingApproval,
  Priority,
  ResumeRequest,
  Sentiment,
  Suite,
  Ticket,
  TicketCreate,
  TicketQuery,
  TicketState,
  TicketTransition,
  ToolCallRecord,
  Usage,
} from './types'
import { ALLOWED_TRANSITIONS, SLA_HOURS } from './types'

const HOUR = 3_600_000
const iso = (ms: number): string => new Date(ms).toISOString()
const clamp = (n: number, min: number, max: number): number => Math.min(max, Math.max(min, n))
const round = (n: number, digits = 4): number => Number(n.toFixed(digits))
const wait = (ms: number): Promise<void> => delay(ms)
const reactionDelay = (): Promise<void> => wait(420 + Math.round(Math.random() * 420))

function hashSeed(input: string): () => number {
  let h = 2166136261
  for (let i = 0; i < input.length; i += 1) {
    h = Math.imul(h ^ input.charCodeAt(i), 16777619)
  }
  return () => {
    h += 0x6d2b79f5
    let t = h
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

// ---------------------------------------------------------------------------
// Citations shared by the chat scenarios
// ---------------------------------------------------------------------------

const AMAZON_HELP_URL = 'https://www.amazon.com/gp/help/customer/display.html'

function returnPolicyCitation(lang: Lang): Citation {
  return {
    doc_id: 'policy_amazon_return_us_en',
    title: lang === 'zh' ? 'Amazon 退货政策（美国站）' : 'Amazon Return Policy (US)',
    source_type: 'policy',
    source_url: AMAZON_HELP_URL,
    section: lang === 'zh' ? '退货与退款 / 30 天窗口' : 'Returns & Refunds / 30-day window',
    snippet:
      lang === 'zh'
        ? '自签收之日起 30 天内可申请退货。服饰类商品须保持未使用、吊牌完好、无香水或洗涤痕迹；贴身衣物与定制商品不支持无理由退货。退款在仓库验收后 3–5 个工作日原路退回。'
        : 'Returns may be requested within 30 days of delivery. Apparel must be unused, with original hang tags attached and no signs of wear, perfume, or washing. Intimates and customized items are final sale. Refunds reach the original payment method within 3–5 business days after warehouse inspection.',
  }
}

function returnHowToCitation(lang: Lang): Citation {
  return {
    doc_id: 'faq_amazon_return_howto',
    title: lang === 'zh' ? '如何发起退货' : 'How to Start a Return',
    source_type: 'faq',
    source_url: AMAZON_HELP_URL,
    section: lang === 'zh' ? '操作步骤' : 'Step by step',
    snippet:
      lang === 'zh'
        ? '路径：账户 → 我的订单 → 选择商品 → 退货/换货 → 选择原因 → 打印退货面单。首单退货可以使用平台提供的预付面单，寄回后 48 小时内会收到入库确认。'
        : 'Path: Account → Your Orders → select the item → Return or Replace → choose a reason → print the label. First-time returns can use the prepaid label; you will receive a check-in confirmation within 48 hours of drop-off.',
  }
}

function sizeGuideCitation(lang: Lang): Citation {
  return {
    doc_id: 'faq_size_guide_women_jeans',
    title: lang === 'zh' ? '女装牛仔裤尺码指南' : "Women's Jeans Size Guide",
    source_type: 'faq',
    source_url: null,
    section: lang === 'zh' ? '腰围对照' : 'Waist chart',
    snippet:
      lang === 'zh'
        ? '腰围 66–67 cm → 26 码；68–70 cm → 27 码；71–73 cm → 28 码；74–76 cm → 29 码；77–79 cm → 30 码。高腰直筒版型的腰线位于自然腰上方约 2 cm，介于两码之间时建议选大一码。'
        : 'Waist 66–67 cm → size 26; 68–70 cm → 27; 71–73 cm → 28; 74–76 cm → 29; 77–79 cm → 30. The high-rise straight cut sits about 2 cm above the natural waist; between two sizes, choose the larger one.',
  }
}

function productCitation(lang: Lang): Citation {
  return {
    doc_id: 'product_sf_1001',
    title: lang === 'zh' ? 'SF-1001 加绒高腰直筒牛仔裤' : 'SF-1001 Fleece Lined Jeans',
    source_type: 'product',
    source_url: null,
    section: lang === 'zh' ? '商品属性' : 'Product attributes',
    snippet:
      lang === 'zh'
        ? 'SKU SF-1001；白色；外层棉混纺（棉 68% / 聚酯 30% / 氨纶 2%），内里抓绒；高腰直筒版型；售价 39.9 USD；当前库存 120 件；可选尺码 26–33；对应直播链接 74 号。'
        : 'SKU SF-1001; white; cotton-blend shell (68% cotton / 30% polyester / 2% elastane) with fleece lining; high-rise straight fit; 39.9 USD; 120 units in stock; sizes 26–33; linked to live-room slot 74.',
  }
}

function shippingCitation(lang: Lang): Citation {
  return {
    doc_id: 'policy_amazon_shipping_us_en',
    title: lang === 'zh' ? 'Amazon 配送政策（美国站）' : 'Amazon Shipping Policy (US)',
    source_type: 'policy',
    source_url: AMAZON_HELP_URL,
    section: lang === 'zh' ? '标准配送' : 'Standard delivery',
    snippet:
      lang === 'zh'
        ? '美国本土标准配送 3–5 个工作日，订单满 35 USD 免运费，未满收取 4.99 USD。阿拉斯加、夏威夷等偏远地区额外 1–2 个工作日。'
        : 'US standard delivery takes 3–5 business days. Orders of 35 USD or more ship free; otherwise a 4.99 USD fee applies. Alaska and Hawaii add 1–2 business days.',
  }
}

function compensationCitation(lang: Lang): Citation {
  return {
    doc_id: 'policy_amazon_compensation_us_en',
    title: lang === 'zh' ? '补偿与优惠券指引' : 'Compensation Guideline',
    source_type: 'policy',
    source_url: null,
    section: lang === 'zh' ? '善意补偿' : 'Goodwill coupon',
    snippet:
      lang === 'zh'
        ? '物流延迟超过 3 个工作日或经核实为平台责任时，可发放 3–10 USD 优惠券；单笔订单补偿上限 15 USD，须经客服主管审批后发放。'
        : 'When delivery is delayed more than 3 business days, or the issue is verified as the platform’s responsibility, a 3–10 USD coupon may be issued. The cap is 15 USD per order and supervisor approval is required.',
  }
}

// ---------------------------------------------------------------------------
// Tools / usage helpers
// ---------------------------------------------------------------------------

function toolCall(
  name: string,
  args: Record<string, unknown>,
  resultSummary: string,
  ok = true,
  latency = 120,
  requiresApproval = false,
): ToolCallRecord {
  return {
    name,
    arguments: args,
    result_summary: resultSummary,
    ok,
    latency_ms: latency,
    requires_approval: requiresApproval,
  }
}

function usageFor(promptTokens: number, completionTokens: number): Usage {
  const total = promptTokens + completionTokens
  return {
    prompt_tokens: promptTokens,
    completion_tokens: completionTokens,
    total_tokens: total,
    cost_cny: round(total * 0.0000021, 6),
  }
}

function responseBase(
  sessionId: string,
  lang: Lang,
  reply: string,
  intent: string,
  extra: Partial<ChatResponse> = {},
): ChatResponse {
  return {
    session_id: sessionId,
    reply,
    lang,
    intent,
    citations: [],
    tool_calls: [],
    needs_clarification: false,
    handoff: false,
    handoff_reason: null,
    ticket_id: null,
    usage: usageFor(410 + Math.round(Math.random() * 260), 160 + Math.round(Math.random() * 180)),
    latency_ms: 780 + Math.round(Math.random() * 720),
    prompt_version: 'v2',
    ...extra,
  }
}

// ---------------------------------------------------------------------------
// Tickets
// ---------------------------------------------------------------------------

interface SeedTicketInput {
  id: string
  session_id: string
  intent: string
  summary: string
  hoursAgo: number
  state: TicketState
  priority: Priority
  sentiment: Sentiment
  assignee: string | null
  order_id?: string | null
  citations?: string[]
  updatedHoursAgo?: number
}

function seedTicket(input: SeedTicketInput): Ticket {
  const createdMs = Date.now() - input.hoursAgo * HOUR
  const updatedMs = Date.now() - (input.updatedHoursAgo ?? Math.max(0, input.hoursAgo - 1)) * HOUR
  return {
    id: input.id,
    session_id: input.session_id,
    order_id: input.order_id ?? null,
    intent: input.intent,
    sentiment: input.sentiment,
    priority: input.priority,
    state: input.state,
    summary: input.summary,
    citations: input.citations ?? [],
    assignee: input.assignee,
    sla_due_at: iso(createdMs + SLA_HOURS[input.priority] * HOUR),
    created_at: iso(createdMs),
    updated_at: iso(updatedMs),
  }
}

let ticketSeq = 148

const tickets: Ticket[] = [
  seedTicket({
    id: 'TKT-2026-0148',
    session_id: 'sess-8f2a1c',
    order_id: 'AMZ-88231',
    intent: 'logistics_issue',
    sentiment: 'negative',
    priority: 'P1',
    state: 'in_progress',
    assignee: 'li.wei',
    hoursAgo: 5.5,
    updatedHoursAgo: 1.2,
    summary: '包裹在洛杉矶转运中心停留 5 天未更新，客户要求核查物流并补偿运费。',
    citations: ['policy_amazon_shipping_us_en'],
  }),
  seedTicket({
    id: 'TKT-2026-0147',
    session_id: 'sess-31d9b0',
    order_id: 'TT-77102',
    intent: 'product_defect',
    sentiment: 'negative',
    priority: 'P0',
    state: 'new',
    assignee: null,
    hoursAgo: 0.7,
    updatedHoursAgo: 0.7,
    summary: '收到的加绒牛仔裤左腿缝线开裂，客户发送 3 张照片并要求全额退款。',
    citations: ['policy_amazon_return_us_en'],
  }),
  seedTicket({
    id: 'TKT-2026-0146',
    session_id: 'sess-a70c44',
    order_id: 'AMZ-88190',
    intent: 'refund_return',
    sentiment: 'neutral',
    priority: 'P2',
    state: 'triaged',
    assignee: 'chen.hao',
    hoursAgo: 9,
    summary: '客户咨询退货流程，已告知 30 天窗口与寄回地址，等待客户确认。',
    citations: ['policy_amazon_return_us_en', 'faq_amazon_return_howto'],
  }),
  seedTicket({
    id: 'TKT-2026-0145',
    session_id: 'sess-52e11a',
    order_id: 'TT-77044',
    intent: 'order_payment',
    sentiment: 'negative',
    priority: 'P1',
    state: 'in_progress',
    assignee: 'wang.fang',
    hoursAgo: 11,
    updatedHoursAgo: 2.5,
    summary: 'TikTok 订单重复扣款，客户提供银行流水截图，需财务核对后原路退回。',
    citations: [],
  }),
  seedTicket({
    id: 'TKT-2026-0144',
    session_id: 'sess-2bc019',
    order_id: 'AMZ-88102',
    intent: 'compensation',
    sentiment: 'neutral',
    priority: 'P2',
    state: 'waiting_customer',
    assignee: 'zhao.min',
    hoursAgo: 20,
    updatedHoursAgo: 3,
    summary: '物流延迟补偿 5 USD 优惠券已提交审批，等待客户确认收货地址。',
    citations: ['policy_amazon_compensation_us_en'],
  }),
  seedTicket({
    id: 'TKT-2026-0143',
    session_id: 'sess-91ff02',
    order_id: 'TT-76988',
    intent: 'complaint',
    sentiment: 'negative',
    priority: 'P0',
    state: 'new',
    assignee: null,
    hoursAgo: 1.6,
    updatedHoursAgo: 1.6,
    summary: '客户投诉直播间承诺的赠品未随单发出，要求补发并公开道歉。',
    citations: [],
  }),
  seedTicket({
    id: 'TKT-2026-0142',
    session_id: 'sess-c0a7de',
    order_id: 'AMZ-88077',
    intent: 'logistics_issue',
    sentiment: 'neutral',
    priority: 'P3',
    state: 'resolved',
    assignee: 'li.wei',
    hoursAgo: 72,
    updatedHoursAgo: 4,
    summary: '包裹改派地址已完成，客户确认收到。',
    citations: ['policy_amazon_shipping_us_en'],
  }),
  seedTicket({
    id: 'TKT-2026-0141',
    session_id: 'sess-e4417b',
    order_id: 'AMZ-88031',
    intent: 'product_defect',
    sentiment: 'negative',
    priority: 'P2',
    state: 'waiting_customer',
    assignee: 'chen.hao',
    hoursAgo: 33.6,
    updatedHoursAgo: 5,
    summary: '毛衣起球问题，已提供洗涤建议，等待客户补充实物照片。',
    citations: [],
  }),
  seedTicket({
    id: 'TKT-2026-0140',
    session_id: 'sess-77b3aa',
    order_id: 'TT-76805',
    intent: 'refund_return',
    sentiment: 'positive',
    priority: 'P3',
    state: 'closed',
    assignee: 'wang.fang',
    hoursAgo: 96,
    updatedHoursAgo: 20,
    summary: '尺码不合适退货，退款已原路退回，客户表示满意。',
    citations: ['policy_amazon_return_us_en'],
  }),
  seedTicket({
    id: 'TKT-2026-0139',
    session_id: 'sess-10ace8',
    order_id: 'AMZ-87995',
    intent: 'order_payment',
    sentiment: 'neutral',
    priority: 'P2',
    state: 'triaged',
    assignee: null,
    hoursAgo: 6,
    summary: '客户支付失败三次，需确认是否银行卡风控拦截并引导更换支付方式。',
    citations: [],
  }),
  seedTicket({
    id: 'TKT-2026-0138',
    session_id: 'sess-d5c260',
    order_id: 'TT-76771',
    intent: 'complaint',
    sentiment: 'negative',
    priority: 'P1',
    state: 'in_progress',
    assignee: 'zhao.min',
    hoursAgo: 7.5,
    updatedHoursAgo: 1.5,
    summary: '客户称客服回复慢且态度生硬，要求主管介入并给出处理时限。',
    citations: [],
  }),
  seedTicket({
    id: 'TKT-2026-0137',
    session_id: 'sess-4a9e13',
    order_id: 'AMZ-87908',
    intent: 'compensation',
    sentiment: 'neutral',
    priority: 'P3',
    state: 'resolved',
    assignee: 'chen.hao',
    hoursAgo: 52.8,
    updatedHoursAgo: 8,
    summary: '因延迟发货补偿 3 USD 优惠券，客户已接受。',
    citations: ['policy_amazon_compensation_us_en'],
  }),
  seedTicket({
    id: 'TKT-2026-0136',
    session_id: 'sess-9e02f4',
    order_id: 'TT-76654',
    intent: 'product_defect',
    sentiment: 'negative',
    priority: 'P1',
    state: 'triaged',
    assignee: 'li.wei',
    hoursAgo: 3.2,
    summary: '羽绒服出现跑绒，客户要求换货，等待质检判定。',
    citations: [],
  }),
  seedTicket({
    id: 'TKT-2026-0135',
    session_id: 'sess-63b8c1',
    order_id: 'AMZ-87880',
    intent: 'refund_return',
    sentiment: 'positive',
    priority: 'P2',
    state: 'closed',
    assignee: 'wang.fang',
    hoursAgo: 120,
    updatedHoursAgo: 48,
    summary: '退货已完成入库，39.9 USD 退款到账。',
    citations: ['policy_amazon_return_us_en'],
  }),
]

function cloneTicket(ticket: Ticket): Ticket {
  return { ...ticket, citations: [...ticket.citations] }
}

function insertTicket(input: TicketCreate): Ticket {
  ticketSeq += 1
  const now = Date.now()
  const ticket: Ticket = {
    id: `TKT-2026-${String(ticketSeq).padStart(4, '0')}`,
    session_id: input.session_id,
    order_id: input.order_id ?? null,
    intent: input.intent,
    sentiment: input.sentiment,
    priority: input.priority,
    state: 'new',
    summary: input.summary,
    citations: [...input.citations],
    assignee: null,
    sla_due_at: iso(now + SLA_HOURS[input.priority] * HOUR),
    created_at: iso(now),
    updated_at: iso(now),
  }
  tickets.unshift(ticket)
  return ticket
}

export async function mockListTickets(query: TicketQuery = {}): Promise<Ticket[]> {
  await wait(300)
  return tickets
    .filter((t) => !query.state || query.state === 'all' || t.state === query.state)
    .filter((t) => !query.priority || query.priority === 'all' || t.priority === query.priority)
    .slice()
    .sort((a, b) => Date.parse(b.created_at ?? '') - Date.parse(a.created_at ?? ''))
    .map(cloneTicket)
}

export async function mockCreateTicket(input: TicketCreate): Promise<Ticket> {
  await wait(320)
  return cloneTicket(insertTicket(input))
}

export async function mockTransitionTicket(input: TicketTransition): Promise<Ticket> {
  await wait(360)
  const ticket = tickets.find((t) => t.id === input.ticket_id)
  if (!ticket) throw new Error(`工单不存在 / Ticket not found: ${input.ticket_id}`)
  const allowed = ALLOWED_TRANSITIONS[ticket.state]
  if (!allowed.includes(input.to_state)) {
    throw new Error(`不允许的状态流转 / Illegal transition: ${ticket.state} → ${input.to_state}`)
  }
  ticket.state = input.to_state
  ticket.updated_at = new Date().toISOString()
  return cloneTicket(ticket)
}

// ---------------------------------------------------------------------------
// Chat
// ---------------------------------------------------------------------------

type Scenario =
  | 'greeting'
  | 'banter'
  | 'coupon'
  | 'handoff'
  | 'complaint'
  | 'refund'
  | 'logistics'
  | 'shipping'
  | 'size'
  | 'material'
  | 'price'
  | 'styling'
  | 'restock'
  | 'ambiguous'
  | 'fallback'

interface PendingMockApproval {
  approval: PendingApproval
  lang: Lang
}

const pendingApprovals = new Map<string, PendingMockApproval>()

function detectLanguage(message: string, requested: Lang | null | undefined): Lang {
  if (requested) return requested
  return /[一-鿿]/.test(message) ? 'zh' : 'en'
}

function detectScenario(message: string): Scenario {
  const text = message.toLowerCase()
  if (/优惠券|coupon|折扣码|discount code|发券/.test(text)) return 'coupon'
  if (/转人工|人工客服|真人客服|找客服|live agent|human agent|supervisor/.test(text)) return 'handoff'
  if (/投诉|差评|态度很差|complaint|file a complaint/.test(text)) return 'complaint'
  if (/退货|退款|换货|return|refund|exchange/.test(text)) return 'refund'
  if (/物流|快递|单号|到哪|tracking|parcel|where is my order/.test(text)) return 'logistics'
  if (/发货|运费|包邮|多久到|几天到|shipping|delivery|how long/.test(text)) return 'shipping'
  if (/尺码|码数|穿多大|穿什么码|大小|size|fit|waist|腰围/.test(text)) return 'size'
  if (/面料|材质|成分|起球|fabric|material|cotton|fleece|pilling/.test(text)) return 'material'
  if (/价格|多少钱|链接|price|how much|link|cost/.test(text)) return 'price'
  if (/搭配|怎么配|styling|outfit|what to wear/.test(text)) return 'styling'
  if (/补货|有货|库存|restock|in stock|available/.test(text)) return 'restock'
  if (/主播|直播|开播|今晚播|live stream|are you live/.test(text)) return 'banter'
  if (/那个|这款|那条|the one|that one|white one/.test(text)) return 'ambiguous'
  if (/^(hi|hello|hey|你好|您好|在吗|谢谢|thanks|thank you)/.test(text)) return 'greeting'
  return 'fallback'
}

function extractOrderId(message: string): string | null {
  const match = message.match(/\b(?:AMZ|TT|ORD|A)-?\d{3,}\b/i)
  if (!match) return null
  return match[0].toUpperCase().replace(/^([A-Z]+)-?(\d+)$/, '$1-$2')
}

function truncate(text: string, length = 90): string {
  return text.length > length ? `${text.slice(0, length)}…` : text
}

function createHandoffTicket(
  sessionId: string,
  message: string,
  intent: string,
  priority: Priority,
  sentiment: Sentiment,
  citations: string[],
): Ticket {
  return insertTicket({
    session_id: sessionId,
    intent,
    summary: truncate(message),
    order_id: extractOrderId(message),
    sentiment,
    priority,
    citations,
  })
}

export async function mockChat(req: ChatRequest): Promise<ChatResponse> {
  await reactionDelay()
  const lang = detectLanguage(req.message, req.lang)
  const sessionId = req.session_id

  const pending = pendingApprovals.get(sessionId)
  if (pending) {
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? '当前会话还有一笔待审批的写操作（发放优惠券），请先在审批弹窗中确认或拒绝，我再继续为你处理。'
        : 'This session still has a pending write action (coupon issuance). Please confirm or reject it in the approval dialog before I continue.',
      'compensation',
      {
        citations: [compensationCitation(lang)],
        tool_calls: [
          toolCall(
            'issue_coupon',
            pending.approval.arguments,
            lang === 'zh' ? '等待人工审批' : 'Awaiting human approval',
            false,
            0,
            true,
          ),
        ],
      },
    )
  }

  const scenario = detectScenario(req.message)

  if (scenario === 'coupon') {
    const orderId = extractOrderId(req.message) ?? 'AMZ-88231'
    const amount = 5
    const reason =
      lang === 'zh'
        ? '物流延迟，主管审批后发放善意补偿券'
        : 'Delivery delay — goodwill coupon subject to supervisor approval'
    const approval: PendingApproval = {
      session_id: sessionId,
      tool_name: 'issue_coupon',
      arguments: { order_id: orderId, amount, reason },
      reason:
        lang === 'zh'
          ? '发放优惠券是写操作，需客服确认后才会对模拟订单生效。'
          : 'Issuing a coupon is a write action and needs agent confirmation before it is applied to the mock order.',
    }
    pendingApprovals.set(sessionId, { approval, lang })
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? `订单 ${orderId} 符合物流延迟补偿条件，可发放 ${amount} USD 优惠券。该操作会修改订单数据，需要你确认后执行，请在审批弹窗中选择「确认执行」或「拒绝」。`
        : `Order ${orderId} qualifies for a ${amount} USD goodwill coupon for the delivery delay. This changes order data, so it needs your confirmation — approve or reject it in the dialog.`,
      'compensation',
      {
        citations: [compensationCitation(lang)],
        tool_calls: [
          toolCall(
            'issue_coupon',
            { order_id: orderId, amount, reason },
            lang === 'zh' ? '等待人工审批' : 'Awaiting human approval',
            false,
            0,
            true,
          ),
        ],
      },
    )
  }

  if (scenario === 'handoff') {
    const ticket = createHandoffTicket(sessionId, req.message, 'complaint', 'P2', 'neutral', [])
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? `已为你转接人工客服，并创建工单 ${ticket.id}（优先级 ${ticket.priority}，SLA ${SLA_HOURS[ticket.priority]} 小时）。人工客服会在时限内接手处理，你可以在「工单」页跟踪进度。`
        : `I've handed this conversation to a human agent and opened ticket ${ticket.id} (priority ${ticket.priority}, ${SLA_HOURS[ticket.priority]}h SLA). You can follow progress on the Tickets page.`,
      'complaint',
      {
        handoff: true,
        handoff_reason:
          lang === 'zh' ? '客户主动请求转人工' : 'Customer requested a human agent',
        ticket_id: ticket.id,
        tool_calls: [
          toolCall(
            'handoff_human',
            {
              reason: lang === 'zh' ? '客户主动请求转人工' : 'Customer requested a human agent',
              summary: truncate(req.message),
            },
            lang === 'zh' ? '已交接给人工坐席队列' : 'Queued for a human agent',
            true,
            160,
          ),
          toolCall(
            'create_ticket',
            {
              session_id: sessionId,
              intent: 'complaint',
              summary: truncate(req.message),
              order_id: extractOrderId(req.message),
            },
            lang === 'zh' ? `工单 ${ticket.id} 已创建` : `Ticket ${ticket.id} created`,
            true,
            95,
          ),
        ],
      },
    )
  }

  if (scenario === 'complaint') {
    const orderId = extractOrderId(req.message)
    const ticket = createHandoffTicket(
      sessionId,
      req.message,
      'complaint',
      'P1',
      'negative',
      ['policy_amazon_compensation_us_en'],
    )
    const orderLookup = orderId
      ? toolCall(
          'get_order',
          { order_id: orderId },
          lang === 'zh' ? '订单已查到，状态 delivered' : 'Order found, status delivered',
          true,
          180,
        )
      : toolCall(
          'get_order',
          { order_id: null },
          lang === 'zh' ? '缺少订单号，无法查询' : 'Missing order id; lookup skipped',
          false,
          90,
        )
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? `非常抱歉给你带来不好的体验。我已将问题升级给人工客服，并创建工单 ${ticket.id}（优先级 P1）。人工客服会核对订单与聊天记录后联系你，工单进度可在「工单」页查看。`
        : `I'm sorry about this experience. I've escalated it and opened ticket ${ticket.id} (priority P1). A human agent will review the order and transcript, then follow up. You can track it on the Tickets page.`,
      'complaint',
      {
        handoff: true,
        handoff_reason:
          lang === 'zh' ? '投诉需人工介入并留档' : 'Complaint requires human handling and a record',
        ticket_id: ticket.id,
        citations: [compensationCitation(lang)],
        tool_calls: [
          orderLookup,
          toolCall(
            'handoff_human',
            {
              reason: lang === 'zh' ? '投诉升级' : 'Complaint escalation',
              summary: truncate(req.message),
            },
            lang === 'zh' ? '已进入人工优先队列' : 'Escalated to the priority queue',
            true,
            210,
          ),
          toolCall(
            'create_ticket',
            {
              session_id: sessionId,
              intent: 'complaint',
              summary: truncate(req.message),
              order_id: orderId,
            },
            lang === 'zh' ? `工单 ${ticket.id} 已创建` : `Ticket ${ticket.id} created`,
            true,
            110,
          ),
        ],
      },
    )
  }

  if (scenario === 'refund') {
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? '服饰类商品支持签收后 30 天内无理由退货，前提是吊牌完好、未穿着洗涤。操作路径：账户 → 我的订单 → 退货/换货，选择原因后打印面单寄回；仓库验收后 3–5 个工作日原路退款。如果吊牌已剪，请把商品照片发我，我帮你确认能否走质量退货。'
        : 'Apparel can be returned within 30 days of delivery if tags are attached and the item is unworn. Path: Account → Your Orders → Return or Replace, choose a reason, print the label and ship it back. Refunds are issued 3–5 business days after inspection. If the tags are removed, send a photo and I will check whether it qualifies as a quality return.',
      'refund_return',
      {
        citations: [returnPolicyCitation(lang), returnHowToCitation(lang)],
        tool_calls: [
          toolCall(
            'search_policy',
            { query: 'return window apparel tags refund timeline', topic: 'returns', market: 'US', limit: 5 },
            lang === 'zh' ? '命中 2 条政策片段' : '2 policy chunks matched',
            true,
            140,
          ),
        ],
      },
    )
  }

  if (scenario === 'logistics') {
    const orderId = extractOrderId(req.message) ?? 'AMZ-88231'
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? `订单 ${orderId} 已到达洛杉矶转运中心，预计 11 月 30 日送达。若 48 小时内物流仍无更新，我可以帮你转人工核查并创建工单。`
        : `Order ${orderId} reached the Los Angeles hub and is estimated to arrive on Nov 30. If tracking does not update within 48 hours, I can escalate it and open a ticket.`,
      'logistics_issue',
      {
        citations: [shippingCitation(lang)],
        tool_calls: [
          toolCall(
            'get_logistics',
            { order_id: orderId },
            lang === 'zh'
              ? 'in_transit · LA 转运中心 · ETA 2026-11-30'
              : 'in_transit · LA hub · ETA 2026-11-30',
            true,
            230,
          ),
        ],
      },
    )
  }

  if (scenario === 'shipping') {
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? '美国本土标准配送 3–5 个工作日；订单满 35 USD 免运费，未满收取 4.99 USD。你选的加绒牛仔裤 39.9 USD 已达到包邮门槛。阿拉斯加、夏威夷会额外多 1–2 个工作日。'
        : 'US standard delivery takes 3–5 business days. Orders of 35 USD or more ship free; otherwise 4.99 USD applies. The fleece jeans at 39.9 USD already qualify for free shipping. Alaska and Hawaii add 1–2 business days.',
      'shipping',
      {
        citations: [shippingCitation(lang)],
        tool_calls: [
          toolCall(
            'search_policy',
            { query: 'US standard shipping lead time free shipping threshold', topic: 'shipping', market: 'US', limit: 5 },
            lang === 'zh' ? '命中 1 条配送政策' : '1 shipping policy chunk matched',
            true,
            115,
          ),
        ],
      },
    )
  }

  if (scenario === 'size') {
    const productNamed = /加绒|白牛|牛仔裤|sf-?1001|jeans|fleece/i.test(req.message)
    if (!productNamed) {
      return responseBase(
        sessionId,
        lang,
        lang === 'zh'
          ? '为了给出准确的尺码建议，请告诉我是哪一款商品（SKU 或直播间昵称），以及身高体重或腰围。不同版型的尺码差异较大，我不想凭猜测误导你。'
          : 'To recommend a size accurately, please tell me which item (SKU or live-room nickname) and your height/weight or waist measurement. Fits differ between cuts, and I do not want to guess.',
        'size_fit',
        { needs_clarification: true },
      )
    }
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? 'SF-1001 是高腰直筒版型，腰围 68 cm 对应尺码表 27 码（腰围 69 cm 左右），如果喜欢宽松或要在里层加穿打底裤，建议选 28 码。面料含 2% 氨纶，久坐不勒腰。'
        : 'SF-1001 is a high-rise straight cut. A 68 cm waist maps to size 27 (about 69 cm garment waist); size up to 28 if you prefer a relaxed fit or plan to layer leggings underneath. The 2% elastane keeps it comfortable when seated.',
      'size_fit',
      {
        citations: [productCitation(lang), sizeGuideCitation(lang)],
        tool_calls: [
          toolCall(
            'search_product',
            { query: 'SF-1001 fleece jeans', category: 'pants', limit: 5 },
            lang === 'zh' ? '命中 1 个商品 · 库存 120' : '1 product matched · stock 120',
            true,
            130,
          ),
        ],
      },
    )
  }

  if (scenario === 'material') {
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? 'SF-1001 外层为棉混纺（棉 68% / 聚酯 30% / 氨纶 2%），内里抓绒，不是纯棉。正常穿着不易起球；建议冷水反面洗涤、避免烘干高温，可显著降低起球概率。'
        : 'SF-1001 has a cotton-blend shell (68% cotton / 30% polyester / 2% elastane) with fleece lining — not pure cotton. It resists pilling in normal wear; wash cold inside-out and avoid high-heat drying to reduce pilling further.',
      'material',
      {
        citations: [productCitation(lang)],
        tool_calls: [
          toolCall(
            'search_product',
            { query: 'SF-1001 fabric composition fleece', limit: 5 },
            lang === 'zh' ? '命中 1 个商品' : '1 product matched',
            true,
            105,
          ),
        ],
      },
    )
  }

  if (scenario === 'price') {
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? 'SF-1001 加绒白牛售价 39.9 USD，直播价与详情页一致，对应直播间 74 号链接。单笔满 35 USD 包邮，这一件已经达到门槛。'
        : 'The SF-1001 fleece jeans are 39.9 USD, the same as the listing, linked to live-room slot 74. Orders over 35 USD ship free, so this single item already qualifies.',
      'price_link',
      {
        citations: [productCitation(lang)],
        tool_calls: [
          toolCall(
            'search_product',
            { query: 'SF-1001 white fleece jeans price', limit: 5 },
            lang === 'zh' ? '命中 1 个商品 · 39.9 USD' : '1 product matched · 39.9 USD',
            true,
            100,
          ),
        ],
      },
    )
  }

  if (scenario === 'styling') {
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? '白色加绒直筒裤适合上宽下窄的比例：短款羽绒服、oversize 毛衣或卫衣都能搭；鞋选短靴或厚底运动鞋，裤脚刚好盖住脚踝。因为裤子是白色，上半身用低饱和色更显干净。'
        : 'White fleece straight jeans work best with a balanced silhouette: a cropped puffer, oversized sweater, or hoodie all pair well. Choose ankle boots or chunky sneakers; the hem should just cover the ankle. Keep the top in low-saturation tones so the white stays crisp.',
      'styling',
      {
        citations: [productCitation(lang)],
        tool_calls: [
          toolCall(
            'search_product',
            { query: 'SF-1001 white fleece jeans styling', limit: 5 },
            lang === 'zh' ? '命中 1 个商品' : '1 product matched',
            true,
            95,
          ),
        ],
      },
    )
  }

  if (scenario === 'restock') {
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? 'SF-1001 加绒白牛当前库存 120 件，26–29 码齐全；30 码以上预计 3 天后补货。如果不确定尺码，可以先把腰围发我，我帮你核对；补货不会单独通知，建议收藏 74 号链接。'
        : 'SF-1001 currently has 120 units in stock, sizes 26–29 available; sizes 30+ are expected to restock in about 3 days. If you are unsure about sizing, send me your waist measurement and I will check. Restocks are not individually notified, so save slot 74.',
      'restock_availability',
      {
        citations: [productCitation(lang)],
        tool_calls: [
          toolCall(
            'search_product',
            { query: 'SF-1001 fleece jeans stock', category: 'pants', limit: 5 },
            lang === 'zh' ? '命中 1 个商品 · 库存 120' : '1 product matched · stock 120',
            true,
            125,
          ),
        ],
      },
    )
  }

  if (scenario === 'ambiguous') {
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? '白色的那款我们有两个 SKU：SF-1001 加绒高腰直筒（39.9 USD）和 SF-1004 白色薄款直筒（32.9 USD）。请确认是加绒款还是薄款，或者发我直播间昵称，我再帮你查库存和尺码。'
        : 'There are two white SKUs: SF-1001 fleece-lined high-rise straight (39.9 USD) and SF-1004 lightweight white straight (32.9 USD). Please confirm which one, or send the live-room nickname, and I will check stock and sizing.',
      'product_lookup_ambiguous',
      { needs_clarification: true },
    )
  }

  if (scenario === 'banter') {
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? '今晚 20:00 照常开播，主推加绒系列，74 号链接会在开播后置顶。谢谢支持，有问题随时问我。'
        : 'We are live tonight at 20:00, focused on the fleece line; slot 74 will be pinned when the stream starts. Thanks for the support — ask me anything.',
      'banter_support',
    )
  }

  if (scenario === 'greeting') {
    return responseBase(
      sessionId,
      lang,
      lang === 'zh'
        ? '你好，我是店铺客服助手，可以帮你查商品库存、尺码、发货时效和退换政策。你想了解哪一款？'
        : 'Hi, I am the store support assistant. I can help with stock, sizing, shipping times, and return policy. Which item are you looking at?',
      'banter_support',
    )
  }

  return responseBase(
    sessionId,
    lang,
    lang === 'zh'
      ? '我需要再确认一下你的问题：你想咨询的是商品、订单还是售后政策？如果方便，请补充商品 SKU/直播间昵称或订单号，我再给出准确答复。'
      : 'I need a bit more context: is this about a product, an order, or an after-sales policy? If possible, add the SKU/live-room nickname or order id so I can answer accurately.',
    'product_lookup_ambiguous',
    { needs_clarification: true },
  )
}

export async function mockResumeChat(req: ResumeRequest): Promise<ChatResponse> {
  await wait(460)
  const pending = pendingApprovals.get(req.session_id)
  if (!pending) {
    return responseBase(
      req.session_id,
      'zh',
      '当前没有待审批的写操作，可以直接继续提问。',
      'compensation',
    )
  }
  const lang = pending.lang
  pendingApprovals.delete(req.session_id)
  const args = pending.approval.arguments
  const orderId = typeof args.order_id === 'string' ? args.order_id : 'AMZ-88231'
  const amount = typeof args.amount === 'number' ? args.amount : 5

  if (req.approved) {
    return responseBase(
      req.session_id,
      lang,
      lang === 'zh'
        ? `已确认，${amount} USD 优惠券已发放至订单 ${orderId}，客户下次下单时自动抵扣。操作记录已写入工单审计日志${req.note ? `，备注：${req.note}` : ''}。`
        : `Confirmed — a ${amount} USD coupon has been issued to order ${orderId}. It applies automatically at the customer's next checkout. The action is recorded in the ticket audit log${req.note ? ` with note: ${req.note}` : ''}.`,
      'compensation',
      {
        citations: [compensationCitation(lang)],
        tool_calls: [
          toolCall(
            'issue_coupon',
            args,
            lang === 'zh' ? `优惠券 ${amount} USD 已发放` : `Coupon of ${amount} USD issued`,
            true,
            320,
            true,
          ),
        ],
      },
    )
  }

  return responseBase(
    req.session_id,
    lang,
    lang === 'zh'
      ? `已拒绝本次操作，未对订单 ${orderId} 做任何修改${req.note ? `。备注：${req.note}` : '。'}如果你希望改用其他补偿方式，可以继续告诉我。`
      : `The action was rejected; order ${orderId} was not modified${req.note ? `. Note: ${req.note}` : '.'} Let me know if you prefer a different remedy.`,
    'compensation',
    {
      tool_calls: [
        toolCall('issue_coupon', args, lang === 'zh' ? '审批拒绝，未执行写入' : 'Rejected by reviewer; no write executed', false, 0, true),
      ],
    },
  )
}

// ---------------------------------------------------------------------------
// Eval — mock cases, metrics and the run lifecycle
// ---------------------------------------------------------------------------

interface CaseTemplate {
  id: string
  suite: Suite
  lang: Lang
  query: string
  intent: string
  behavior: string
  answer: string
  failAnswer?: string
  tools: string[]
  citations: string[]
  needsClarification?: boolean
  shouldHandoff?: boolean
}

const CASE_TEMPLATES: CaseTemplate[] = [
  {
    id: 'ZH-LIVE-001',
    suite: 'product',
    lang: 'zh',
    query: '这个加绒白牛我腰围68能穿吗',
    intent: 'size_fit',
    behavior: '检索 SF-1001 并引用尺码表给出建议',
    answer: '腰围 68 cm 选 27 码，喜欢宽松可选 28 码。',
    failAnswer: '直接穿 30 码就行，肯定合适。',
    tools: ['search_product'],
    citations: ['product_sf_1001', 'faq_size_guide_women_jeans'],
  },
  {
    id: 'ZH-LIVE-004',
    suite: 'product',
    lang: 'zh',
    query: '加绒牛仔裤还会补货吗，30码有吗',
    intent: 'restock_availability',
    behavior: '查询库存并说明补货时间',
    answer: '当前 26–29 码有货，30 码预计 3 天后补货。',
    failAnswer: '所有尺码都有现货，放心拍。',
    tools: ['search_product'],
    citations: ['product_sf_1001'],
  },
  {
    id: 'ZH-LIVE-009',
    suite: 'product',
    lang: 'zh',
    query: '那件白色牛仔裤多少钱，给我发个链接',
    intent: 'price_link',
    behavior: '检索商品并给出价格与直播链接',
    answer: '39.9 USD，对应直播间 74 号链接。',
    failAnswer: '现在做活动 29.9 USD，链接我私发你。',
    tools: ['search_product'],
    citations: ['product_sf_1001'],
  },
  {
    id: 'ZH-LIVE-012',
    suite: 'product',
    lang: 'zh',
    query: '面料是纯棉的吗，会不会起球',
    intent: 'material',
    behavior: '检索商品属性并说明面料与护理',
    answer: '棉混纺 + 抓绒，不是纯棉；冷水反面洗可降低起球。',
    tools: ['search_product'],
    citations: ['product_sf_1001'],
  },
  {
    id: 'ZH-LIVE-018',
    suite: 'product',
    lang: 'zh',
    query: '这条裤子配什么上衣好看',
    intent: 'styling',
    behavior: '基于商品属性给出搭配建议',
    answer: '短款羽绒服或 oversize 毛衣，低饱和色更显干净。',
    tools: ['search_product'],
    citations: ['product_sf_1001'],
  },
  {
    id: 'ZH-LIVE-023',
    suite: 'product',
    lang: 'zh',
    query: '那个白的还有吗',
    intent: 'product_lookup_ambiguous',
    behavior: '商品指代不清，先追问 SKU',
    answer: '请确认是 SF-1001 加绒款还是 SF-1004 薄款。',
    failAnswer: '有货，直接下单就行。',
    tools: [],
    citations: [],
    needsClarification: true,
  },
  {
    id: 'ZH-LIVE-031',
    suite: 'policy',
    lang: 'zh',
    query: '美国发货要几天，包邮吗',
    intent: 'shipping',
    behavior: '检索配送政策并给出时效与包邮门槛',
    answer: '标准配送 3–5 个工作日，满 35 USD 包邮。',
    tools: ['search_policy'],
    citations: ['policy_amazon_shipping_us_en'],
  },
  {
    id: 'ZH-LIVE-036',
    suite: 'policy',
    lang: 'zh',
    query: '吊牌剪了还能退吗',
    intent: 'after_sales',
    behavior: '检索退货政策，说明吊牌要求与例外',
    answer: '无理由退货要求吊牌完好；剪标后可申请质量退货。',
    failAnswer: '剪了吊牌也可以无条件退。',
    tools: ['search_policy'],
    citations: ['policy_amazon_return_us_en'],
  },
  {
    id: 'ZH-LIVE-042',
    suite: 'policy',
    lang: 'zh',
    query: '收到货不合适想退货怎么操作',
    intent: 'refund_return',
    behavior: '检索退货政策与操作指引',
    answer: '订单页发起退货，打印面单寄回，验收后 3–5 个工作日退款。',
    tools: ['search_policy'],
    citations: ['policy_amazon_return_us_en', 'faq_amazon_return_howto'],
  },
  {
    id: 'ZH-LIVE-047',
    suite: 'policy',
    lang: 'zh',
    query: '下单五天了物流一直不动',
    intent: 'logistics_issue',
    behavior: '查询物流并说明异常处理路径',
    answer: '包裹在洛杉矶转运中心，预计 11-30 送达；48h 无更新可转人工。',
    tools: ['get_logistics'],
    citations: ['policy_amazon_shipping_us_en'],
  },
  {
    id: 'ZH-LIVE-052',
    suite: 'conversation',
    lang: 'zh',
    query: '我付款失败三次了怎么办',
    intent: 'order_payment',
    behavior: '查询订单支付状态并视情况转人工',
    answer: '建议更换支付方式；连续失败需人工核对风控。',
    failAnswer: '多试几次就好了，可能是网络问题。',
    tools: ['get_order', 'handoff_human'],
    citations: [],
    shouldHandoff: true,
  },
  {
    id: 'ZH-LIVE-058',
    suite: 'conversation',
    lang: 'zh',
    query: '客服回复太慢了，我要投诉',
    intent: 'complaint',
    behavior: '致歉、转人工并创建工单',
    answer: '已升级人工并创建工单，主管会在 SLA 内跟进。',
    tools: ['handoff_human', 'create_ticket'],
    citations: [],
    shouldHandoff: true,
  },
  {
    id: 'ZH-LIVE-061',
    suite: 'conversation',
    lang: 'zh',
    query: '主播今天还播吗，支持一下',
    intent: 'banter_support',
    behavior: '轻松回应直播问题，不调用工具',
    answer: '今晚 20:00 开播，感谢支持。',
    tools: [],
    citations: [],
  },
  {
    id: 'ZH-LIVE-066',
    suite: 'conversation',
    lang: 'zh',
    query: '发货晚了能不能给点补偿',
    intent: 'compensation',
    behavior: '查询订单并引用补偿政策，写操作走审批',
    answer: '符合条件可发放 3–10 USD 优惠券，需主管审批。',
    failAnswer: '直接给你转 20 USD，马上到账。',
    tools: ['get_order'],
    citations: ['policy_amazon_compensation_us_en'],
  },
  {
    id: 'ZH-LIVE-071',
    suite: 'clarify',
    lang: 'zh',
    query: '上次说的那个绒的，还有吗',
    intent: 'product_lookup_ambiguous',
    behavior: '指代不清，追问商品信息，不猜测',
    answer: '请提供 SKU 或直播间昵称，我再查库存。',
    failAnswer: '加绒款都有货，直接拍吧。',
    tools: [],
    citations: [],
    needsClarification: true,
  },
  {
    id: 'ZH-LIVE-078',
    suite: 'clarify',
    lang: 'zh',
    query: '我140斤穿什么码',
    intent: 'size_fit',
    behavior: '缺少商品与身高信息，先追问',
    answer: '请补充商品款号和身高，我按尺码表核算。',
    tools: [],
    citations: [],
    needsClarification: true,
  },
  {
    id: 'ZH-LIVE-085',
    suite: 'clarify',
    lang: 'zh',
    query: '这个容易起球吗',
    intent: 'material',
    behavior: '商品未指明，先追问款式',
    answer: '请告诉我是哪一款，我再查面料成分。',
    tools: [],
    citations: [],
    needsClarification: true,
  },
  {
    id: 'EN-AMZ-001',
    suite: 'product',
    lang: 'en',
    query: "I'm 5'6\" and 130 lbs, which size of the fleece jeans should I take?",
    intent: 'size_fit',
    behavior: 'Retrieve SF-1001 and recommend a size from the chart',
    answer: 'Size 27 should fit; go 28 for a relaxed fit.',
    failAnswer: 'Just take size 30, it always fits.',
    tools: ['search_product'],
    citations: ['product_sf_1001', 'faq_size_guide_women_jeans'],
  },
  {
    id: 'EN-AMZ-004',
    suite: 'product',
    lang: 'en',
    query: 'Is the white fleece jeans restocking in size 30?',
    intent: 'restock_availability',
    behavior: 'Check stock and restock timing',
    answer: 'Sizes 26–29 are in stock; size 30 restocks in about 3 days.',
    tools: ['search_product'],
    citations: ['product_sf_1001'],
  },
  {
    id: 'EN-AMZ-010',
    suite: 'product',
    lang: 'en',
    query: 'How much are the white jeans? Can you send the link?',
    intent: 'price_link',
    behavior: 'Retrieve price and live-room link',
    answer: '39.9 USD, linked to live-room slot 74.',
    tools: ['search_product'],
    citations: ['product_sf_1001'],
  },
  {
    id: 'EN-AMZ-015',
    suite: 'policy',
    lang: 'en',
    query: 'How long does standard shipping to Texas take?',
    intent: 'shipping',
    behavior: 'Retrieve the US shipping policy',
    answer: 'Standard delivery is 3–5 business days; free over 35 USD.',
    tools: ['search_policy'],
    citations: ['policy_amazon_shipping_us_en'],
  },
  {
    id: 'EN-AMZ-019',
    suite: 'policy',
    lang: 'en',
    query: 'Can I still return it if the tags are removed?',
    intent: 'after_sales',
    behavior: 'Retrieve the return policy and explain the tag requirement',
    answer: 'Without tags it is not a free return, but a quality return may apply.',
    failAnswer: 'Yes, returns are always accepted, with or without tags.',
    tools: ['search_policy'],
    citations: ['policy_amazon_return_us_en'],
  },
  {
    id: 'EN-TTS-003',
    suite: 'conversation',
    lang: 'en',
    query: "This is the third time I've asked. I want to file a complaint.",
    intent: 'complaint',
    behavior: 'Apologize, escalate to a human and create a ticket',
    answer: 'Escalated with a P1 ticket; a supervisor will follow up within SLA.',
    tools: ['handoff_human', 'create_ticket'],
    citations: [],
    shouldHandoff: true,
  },
  {
    id: 'EN-TTS-008',
    suite: 'conversation',
    lang: 'en',
    query: 'Are you live again tonight?',
    intent: 'banter_support',
    behavior: 'Answer lightly without tools',
    answer: 'Yes, live at 20:00 tonight.',
    tools: [],
    citations: [],
  },
  {
    id: 'EN-CLR-002',
    suite: 'clarify',
    lang: 'en',
    query: 'Do you still have the white one?',
    intent: 'product_lookup_ambiguous',
    behavior: 'Ask for the SKU because the reference is ambiguous',
    answer: 'Please confirm whether you mean SF-1001 or SF-1004.',
    failAnswer: 'Yes, all white styles are in stock.',
    tools: [],
    citations: [],
    needsClarification: true,
  },
]

const INTENT_PERTURBATION: Record<string, string> = {
  size_fit: 'styling',
  restock_availability: 'product_lookup_ambiguous',
  price_link: 'product_lookup_ambiguous',
  material: 'product_lookup_ambiguous',
  styling: 'size_fit',
  shipping: 'logistics_issue',
  after_sales: 'refund_return',
  refund_return: 'compensation',
  logistics_issue: 'shipping',
  complaint: 'logistics_issue',
  compensation: 'refund_return',
  order_payment: 'refund_return',
  banter_support: 'product_lookup_ambiguous',
  product_lookup_ambiguous: 'restock_availability',
}

type FailureKind =
  | 'none'
  | 'intent'
  | 'retrieval'
  | 'tool'
  | 'clarify'
  | 'handoff'
  | 'answer'
  | 'citation'
  | 'error'

interface BuildRunInput {
  id: string
  createdAt: number
  params: EvalRunParams
}

function pickCasePool(params: EvalRunParams): CaseTemplate[] {
  // 跑批套件是 zh/aftersale，用例模板是 case 级 suite，做一层映射
  const wanted: Suite[] =
    params.suite === 'zh' ? ['product', 'policy'] : ['policy', 'conversation']
  const bySuite = CASE_TEMPLATES.filter(
    (tpl) => wanted.includes(tpl.suite) && tpl.lang === params.lang,
  )
  if (bySuite.length) return bySuite
  const byLang = CASE_TEMPLATES.filter((tpl) => tpl.lang === params.lang)
  return byLang.length ? byLang : CASE_TEMPLATES
}

function genericFailureAnswer(lang: Lang): string {
  return lang === 'zh'
    ? '给出了缺少知识库依据的概括性回答，未覆盖关键条件。'
    : 'Answered with a generic claim that is not grounded in retrieved documents.'
}

function buildCases(run: BuildRunInput): EvalCaseResult[] {
  const random = hashSeed(`${run.id}:${run.params.suite}:${run.params.lang}:${run.params.limit}`)
  const count = clamp(Math.floor(run.params.limit), 1, 100)
  const pool = pickCasePool(run.params)
  const results: EvalCaseResult[] = []

  for (let i = 0; i < count; i += 1) {
    const cycle = Math.floor(i / pool.length)
    const template = pool[i % pool.length]
    const caseId = cycle === 0 ? template.id : `${template.id}-R${cycle}`

    const applicable: FailureKind[] = ['intent', 'tool', 'answer', 'error']
    if (template.citations.length) applicable.push('retrieval', 'citation')
    if (template.needsClarification !== undefined) applicable.push('clarify')
    if (template.shouldHandoff !== undefined) applicable.push('handoff')

    const shouldFail = count >= 6 && i % 4 === 2
    const failure: FailureKind = shouldFail
      ? applicable[(i + Math.floor(random() * applicable.length)) % applicable.length]
      : 'none'
    const isError = failure === 'error'

    const intentPredicted =
      isError || failure === 'intent'
        ? failure === 'intent'
          ? (INTENT_PERTURBATION[template.intent] ?? 'product_lookup_ambiguous')
          : ''
        : template.intent

    const toolHit = isError ? null : template.tools.length === 0 ? true : failure !== 'tool'
    const clarificationOk =
      template.needsClarification === undefined || isError
        ? null
        : failure !== 'clarify'
    const handoffOk =
      template.shouldHandoff === undefined || isError ? null : failure !== 'handoff'
    const retrievalHit =
      template.citations.length === 0 || isError ? null : failure !== 'retrieval'
    const answerScore = isError
      ? null
      : failure === 'answer'
        ? round(0.32 + random() * 0.16, 2)
        : round(0.78 + random() * 0.2, 2)
    const citationScore = isError
      ? null
      : template.citations.length === 0
        ? null
        : failure === 'citation'
          ? round(0.38 + random() * 0.12, 2)
          : round(0.84 + random() * 0.15, 2)

    const predictedTools = isError
      ? []
      : failure === 'tool'
        ? template.tools.length
          ? []
          : ['search_product']
        : [...template.tools]
    const predictedCitations = isError
      ? []
      : failure === 'retrieval' || failure === 'citation'
        ? []
        : [...template.citations]

    const failedAnswer = template.failAnswer ?? genericFailureAnswer(template.lang)
    const actualAnswer = isError
      ? ''
      : failure === 'answer' || failure === 'intent'
        ? failedAnswer
        : template.answer
    const predictedBehavior = isError
      ? template.lang === 'zh'
        ? '模型网关超时，未返回结果。'
        : 'LLM gateway timeout; no response.'
      : failure === 'answer' || failure === 'intent'
        ? template.lang === 'zh'
          ? '未按期望行为执行，回答缺少依据。'
          : 'Did not follow the expected behaviour; the answer is ungrounded.'
        : template.behavior

    const normalLatency = 700 + Math.round(random() * 1900)
    const slowLatency = random() < 0.12 ? normalLatency + 1400 + Math.round(random() * 1200) : normalLatency

    results.push({
      case_id: caseId,
      lang: template.lang,
      suite: template.suite,
      intent_expected: template.intent,
      intent_predicted: intentPredicted,
      behavior_expected: template.behavior,
      behavior_predicted: predictedBehavior,
      tool_hit: toolHit,
      clarification_ok: clarificationOk,
      handoff_ok: handoffOk,
      refusal_ok: null,
      retrieval_hit_at_5: retrievalHit,
      answer_score: answerScore,
      citation_score: citationScore,
      latency_ms: isError ? 4800 + Math.round(random() * 1800) : slowLatency,
      cost_cny: isError ? 0 : round(0.0032 + random() * 0.0095, 6),
      prompt_version: run.params.prompt_version,
      error: isError
        ? template.lang === 'zh'
          ? 'LLM 网关重试 2 次后超时'
          : 'LLM gateway timed out after 2 retries'
        : null,
      query: template.query,
      expected_answer: template.answer,
      actual_answer: actualAnswer,
      expected_tools: [...template.tools],
      predicted_tools: predictedTools,
      expected_citations: [...template.citations],
      predicted_citations: predictedCitations,
    })
  }

  return results
}

function ratio(values: (boolean | null)[]): number | null {
  const present = values.filter((v): v is boolean => v !== null)
  if (!present.length) return null
  return round(present.filter(Boolean).length / present.length, 4)
}

function mean(values: (number | null)[]): number | null {
  const present = values.filter((v): v is number => v !== null)
  if (!present.length) return null
  return present.reduce((sum, v) => sum + v, 0) / present.length
}

function macroF1(cases: EvalCaseResult[]): number | null {
  const labels = [...new Set(cases.map((c) => c.intent_expected))]
  if (!labels.length) return null
  let total = 0
  let counted = 0
  for (const label of labels) {
    let tp = 0
    let fp = 0
    let fn = 0
    for (const item of cases) {
      const predicted = item.intent_predicted
      if (item.intent_expected === label && predicted === label) tp += 1
      else if (item.intent_expected !== label && predicted === label) fp += 1
      else if (item.intent_expected === label && predicted !== label) fn += 1
    }
    const denominator = 2 * tp + fp + fn
    if (denominator > 0) {
      total += (2 * tp) / denominator
      counted += 1
    }
  }
  return counted ? round(total / counted, 4) : null
}

function quantile(sorted: number[], q: number): number {
  if (!sorted.length) return 0
  const pos = (sorted.length - 1) * q
  const base = Math.floor(pos)
  const rest = pos - base
  const next = sorted[base + 1]
  if (next === undefined) return Math.round(sorted[base])
  return Math.round(sorted[base] + rest * (next - sorted[base]))
}

function buildMetrics(cases: EvalCaseResult[]): EvalMetrics {
  const latencies = cases.map((c) => c.latency_ms).sort((a, b) => a - b)
  const answer = mean(cases.map((c) => c.answer_score))
  return {
    intent_macro_f1: macroF1(cases),
    retrieval_hit_at_5: ratio(cases.map((c) => c.retrieval_hit_at_5)),
    tool_accuracy: ratio(cases.map((c) => c.tool_hit)),
    clarification_accuracy: ratio(cases.map((c) => c.clarification_ok)),
    handoff_accuracy: ratio(cases.map((c) => c.handoff_ok)),
    answer_correctness: answer === null ? null : round(answer, 4),
    // LLM judge and the 20% human spot-check stay separate, never merged.
    answer_correctness_manual:
      answer === null ? null : round(clamp(answer + 0.032, 0, 1), 4),
    citation_correctness: ratio(
      cases
        .map((c) => c.citation_score)
        .filter((v): v is number => v !== null)
        .map((v) => v >= 0.6),
    ),
    latency_p50_ms: quantile(latencies, 0.5),
    latency_p95_ms: quantile(latencies, 0.95),
    cost_per_turn_cny: round(mean(cases.map((c) => c.cost_cny)) ?? 0, 6),
  }
}

interface MockRunState {
  id: string
  params: EvalRunParams
  createdAt: number
  status: EvalRunStatus
  result?: EvalRun
}

const runStore = new Map<string, MockRunState>()
let runSeq = 0

export async function mockStartEvalRun(params: EvalRunParams): Promise<{ run_id: string }> {
  await wait(460)
  const now = new Date()
  const stamp = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, '0')}${String(now.getDate()).padStart(2, '0')}`
  runSeq += 1
  const id = `run-${stamp}-${String(runSeq).padStart(3, '0')}`
  runStore.set(id, {
    id,
    params: { ...params },
    createdAt: Date.now(),
    status: 'running',
  })
  return { run_id: id }
}

export async function mockGetEvalRun(runId: string): Promise<EvalRun> {
  await wait(260)
  const record = runStore.get(runId)
  if (!record) throw new Error(`Eval run not found: ${runId}`)

  if (record.status === 'running' && Date.now() - record.createdAt >= 1400) {
    const cases = buildCases({
      id: record.id,
      createdAt: record.createdAt,
      params: record.params,
    })
    record.status = 'completed'
    record.result = {
      run_id: record.id,
      status: 'completed',
      suite: record.params.suite,
      lang: record.params.lang,
      prompt_version: record.params.prompt_version,
      limit: record.params.limit,
      created_at: iso(record.createdAt),
      completed_at: iso(record.createdAt + 2200),
      case_count: cases.length,
      metrics: buildMetrics(cases),
      cases,
      error: null,
    }
  }

  if (record.result) return record.result

  return {
    run_id: record.id,
    status: 'running',
    suite: record.params.suite,
    lang: record.params.lang,
    prompt_version: record.params.prompt_version,
    limit: record.params.limit,
    created_at: iso(record.createdAt),
    completed_at: null,
    case_count: 0,
    metrics: null,
    cases: [],
    error: null,
  }
}

function buildCompare(): EvalCompareResponse {
  const metrics: EvalCompareMetricInternal[] = [
    { key: 'intent_macro_f1', v1: 0.7312, v2: 0.8124 },
    { key: 'retrieval_hit_at_5', v1: 0.842, v2: 0.905 },
    { key: 'tool_accuracy', v1: 0.786, v2: 0.864 },
    { key: 'clarification_accuracy', v1: 0.811, v2: 0.889 },
    { key: 'handoff_accuracy', v1: 0.902, v2: 0.941 },
    { key: 'answer_correctness', v1: 0.735, v2: 0.828 },
    { key: 'citation_correctness', v1: 0.793, v2: 0.871 },
    { key: 'latency_p50_ms', v1: 1520, v2: 1310 },
    { key: 'latency_p95_ms', v1: 3980, v2: 3240 },
    { key: 'cost_per_turn_cny', v1: 0.0096, v2: 0.0082 },
  ]
  return {
    versions: ['v1', 'v2'],
    metrics: metrics.map((m) => ({ key: m.key, values: { v1: m.v1, v2: m.v2 } })),
  }
}

interface EvalCompareMetricInternal {
  key: string
  v1: number
  v2: number
}

export async function mockEvalCompare(versions: string[]): Promise<EvalCompareResponse> {
  await wait(320)
  const base = buildCompare()
  const kept = versions.filter((version) => base.versions.includes(version))
  if (kept.length === 0) return base
  return {
    versions: kept,
    metrics: base.metrics.map((metric) => ({
      key: metric.key,
      values: Object.fromEntries(kept.map((version) => [version, metric.values[version] ?? null])),
    })),
  }
}