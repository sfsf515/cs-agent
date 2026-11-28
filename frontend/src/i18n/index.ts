import { computed, ref } from 'vue'
import type { ComputedRef, Ref } from 'vue'
import type { Sentiment, SourceType, Suite, TicketState } from '@/api/types'

export type Locale = 'zh' | 'en'

type Dict = Record<string, string>

const STORAGE_KEY = 'cs_agent_locale'

const zh: Dict = {
  'app.name': 'CS Agent',
  'app.subtitle': '客服运营台',
  'app.uiLang': '界面语言',
  'app.modeMock': 'Mock 数据',
  'app.modeLive': '实时接口',

  'nav.label': '主导航',
  'nav.chat': '客服对话',
  'nav.tickets': '工单',
  'nav.eval': '评测看板',

  'common.loading': '加载中…',
  'common.retry': '重试',
  'common.refresh': '刷新',
  'common.close': '关闭',
  'common.cancel': '取消',
  'common.copy': '复制',
  'common.copied': '已复制',
  'common.all': '全部',
  'common.none': '—',
  'common.expandAll': '展开全部',
  'common.collapseAll': '收起全部',
  'common.dismiss': '知道了',
  'common.requestFailed': '请求失败',
  'common.loadFailed': '加载失败',

  'chat.title': '客服对话',
  'chat.subtitle': '中英双语售前售后问答，回答附带知识库引用与工具轨迹',
  'chat.session': '会话',
  'chat.sessionId': '会话 ID',
  'chat.switch': '切换',
  'chat.newSession': '新建',
  'chat.recent': '最近会话',
  'chat.replyLang': '回复语言',
  'chat.replyLang.auto': '自动',
  'chat.platform': '平台',
  'chat.market': '市场',
  'chat.handoff': '转人工',
  'chat.handoffHint': '转接人工客服并生成工单',
  'chat.role.user': '客户',
  'chat.role.agent': '客服',
  'chat.empty.title': '开始一段新对话',
  'chat.empty.desc': '选择示例问题，或在下方输入客户消息。回答会展示知识库引用和工具调用轨迹。',
  'chat.suggestionsLabel': '示例问题',
  'chat.composer.placeholder': '输入客户消息，Enter 发送，Shift+Enter 换行',
  'chat.composer.hint': '内容将发送至 /api/chat',
  'chat.send': '发送',
  'chat.sending': '发送中',
  'chat.thinking': '客服正在输入…',
  'chat.copyReply': '复制回答',
  'chat.intent': '意图',
  'chat.promptVersion': 'prompt 版本',
  'chat.latency': '耗时',
  'chat.citations.title': '引用',
  'chat.citations.empty': '本条回答未引用知识片段',
  'chat.citations.section': '章节',
  'chat.citations.open': '打开来源',
  'chat.tools.title': '工具调用',
  'chat.tools.write': '写操作',
  'chat.tools.ok': '成功',
  'chat.tools.fail': '失败',
  'chat.tools.args': '参数',
  'chat.tools.result': '结果',
  'chat.clarify.title': '需要补充信息',
  'chat.clarify.note': '当前回答在追问缺失信息，未给出确定性结论。',
  'chat.handoff.title': '已转人工',
  'chat.handoff.ticket': '工单号',
  'chat.handoff.reason': '原因',
  'chat.approval.title': '需要确认的操作',
  'chat.approval.desc': '该工具为写操作，确认后才会真正执行。',
  'chat.approval.tool': '工具',
  'chat.approval.args': '参数',
  'chat.approval.note': '审批备注（可选）',
  'chat.approval.notePlaceholder': '例如：仅补偿 5 USD',
  'chat.approval.approve': '确认执行',
  'chat.approval.reject': '拒绝',
  'chat.approval.approving': '提交中…',
  'chat.approval.dismiss': '稍后处理',
  'chat.approval.pending': '待审批',
  'chat.approval.approved': '已批准',
  'chat.approval.rejected': '已拒绝',
  'chat.approval.open': '处理审批',
  'chat.approval.error': '审批提交失败',
  'chat.approval.toastApproved': '已批准并执行写操作',
  'chat.approval.toastRejected': '已拒绝写操作',
  'chat.error': '消息发送失败',
  'chat.context.title': '会话信息',
  'chat.context.turns': '轮次',
  'chat.context.tokens': '累计 tokens',
  'chat.context.cost': '累计成本',
  'chat.context.intent': '最近意图',
  'chat.context.replyLang': '回复语言',
  'chat.context.mockNote': '当前为 Mock 数据；后端就绪后在 src/api/config.ts 关闭 USE_MOCK。',
  'chat.context.copySession': '复制会话 ID',

  'tickets.title': '工单',
  'tickets.subtitle': '售后工单队列，SLA 按优先级倒计时',
  'tickets.count': '共 {n} 张工单',
  'tickets.filter.state': '状态',
  'tickets.filter.priority': '优先级',
  'tickets.filter.reset': '清除筛选',
  'tickets.filter.allStates': '全部状态',
  'tickets.filter.allPriorities': '全部优先级',
  'tickets.col.id': '工单号 / 摘要',
  'tickets.col.state': '状态',
  'tickets.col.priority': '优先级',
  'tickets.col.sentiment': '情感',
  'tickets.col.intent': '意图',
  'tickets.col.assignee': '负责人',
  'tickets.col.sla': 'SLA',
  'tickets.col.created': '创建',
  'tickets.unassigned': '未分配',
  'tickets.loading': '正在加载工单…',
  'tickets.empty': '没有符合条件的工单',
  'tickets.empty.hint': '调整筛选条件后再试。',
  'tickets.sla.remaining': '剩余 {time}',
  'tickets.sla.overdue': '超时 {time}',
  'tickets.sla.done': '已完成',
  'tickets.sla.calc': '按 {priority} 计算：{hours} 小时',
  'tickets.detail.title': '工单详情',
  'tickets.detail.summary': '问题摘要',
  'tickets.detail.session': '会话 ID',
  'tickets.detail.order': '订单号',
  'tickets.detail.intent': '意图',
  'tickets.detail.assignee': '负责人',
  'tickets.detail.sentiment': '情感',
  'tickets.detail.state': '状态',
  'tickets.detail.priority': '优先级',
  'tickets.detail.created': '创建时间',
  'tickets.detail.updated': '更新时间',
  'tickets.detail.slaDue': 'SLA 截止',
  'tickets.detail.citations': '引用',
  'tickets.detail.noCitations': '无引用',
  'tickets.transition.title': '状态流转',
  'tickets.transition.note': '流转备注（可选）',
  'tickets.transition.notePlaceholder': '说明本次流转原因',
  'tickets.transition.current': '当前状态',
  'tickets.transition.allowed': '仅允许契约定义的流转路径',
  'tickets.transition.allowedTargets': '允许的目标：{targets}',
  'tickets.transition.illegal': '不允许从 {from} 流转到 {to}',
  'tickets.transition.terminal': 'closed 是终态，不能继续流转',
  'tickets.transition.chooseOther': '请选择允许的目标状态',
  'tickets.transition.busy': '流转中…',
  'tickets.transition.success': '工单已流转至 {state}',
  'tickets.transition.failed': '状态流转失败',
  'tickets.copyId': '复制工单号',

  'eval.title': '评测看板',
  'eval.subtitle': '跑批、指标、prompt 版本对比与失败用例复盘',
  'eval.form.title': '发起跑批',
  'eval.form.suite': '评测集',
  'eval.form.lang': '语言',
  'eval.form.prompt': 'Prompt 版本',
  'eval.form.limit': '用例上限',
  'eval.form.limitHint': '1–100 条',
  'eval.form.run': '开始跑批',
  'eval.form.running': '跑批中…',
  'eval.form.mockHint': 'Mock 模式会模拟约 1.4 秒的 running → completed 生命周期，用于验证轮询。',
  'eval.run.runningTitle': '运行中',
  'eval.run.runningDesc': 'run_id {id} · 正在执行用例并汇总指标',
  'eval.run.failed': '运行失败',
  'eval.run.completed': '已完成',
  'eval.run.timeout': '跑批超时，请稍后重试',
  'eval.run.meta': 'run_id {id} · {suite} · {lang} · {prompt} · {n} 条用例',
  'eval.empty.title': '尚未运行评测',
  'eval.empty.desc': '选择评测集与 prompt 版本后开始跑批，指标卡与失败用例会在这里展示。',
  'eval.metrics.title': '核心指标',
  'eval.answer.llm': 'LLM 判定',
  'eval.answer.manual': '人工抽检',
  'eval.compare.title': 'Prompt 版本对比',
  'eval.compare.subtitle': '逐指标对比，Δ = {b} − {a}；延迟与成本越低越好',
  'eval.compare.metric': '指标',
  'eval.compare.delta': 'Δ',
  'eval.compare.better': '更优',
  'eval.compare.worse': '更差',
  'eval.compare.same': '持平',
  'eval.compare.loading': '正在加载对比…',
  'eval.compare.error': '对比数据加载失败',
  'eval.compare.empty': '暂无可对比的版本数据',
  'eval.failures.title': '失败用例',
  'eval.failures.count': '{n} 条失败 / 共 {total} 条',
  'eval.failures.empty': '本次运行没有失败用例',
  'eval.failures.query': 'Query',
  'eval.failures.expected': '期望',
  'eval.failures.actual': '实际',
  'eval.failures.intent': '意图',
  'eval.failures.behavior': '行为',
  'eval.failures.tools': '工具',
  'eval.failures.citations': '引用',
  'eval.failures.answer': '回答',
  'eval.failures.error': '错误',
  'eval.failures.latency': '耗时',
  'eval.failures.cost': '成本',
  'eval.failures.flags': '判定',
  'eval.failures.queryMissing': '后端未返回 query 字段',
  'eval.failures.expand': '展开',
  'eval.failures.collapse': '收起',
  'eval.flag.pass': '通过',
  'eval.flag.fail': '失败',
  'eval.flag.tool': '工具',
  'eval.flag.clarification': '追问',
  'eval.flag.handoff': '转人工',
  'eval.flag.refusal': '拒答',
  'eval.flag.retrieval': '检索',
  'eval.flag.answer': '回答',
  'eval.flag.citation': '引用',
  'eval.toast.finished': '评测完成：{n} 条用例',
  'eval.toast.started': '跑批已提交',

  'copy.failed': '复制失败',
}

const en: Dict = {
  'app.name': 'CS Agent',
  'app.subtitle': 'Support Console',
  'app.uiLang': 'UI language',
  'app.modeMock': 'Mock data',
  'app.modeLive': 'Live API',

  'nav.label': 'Main navigation',
  'nav.chat': 'Chat',
  'nav.tickets': 'Tickets',
  'nav.eval': 'Eval',

  'common.loading': 'Loading…',
  'common.retry': 'Retry',
  'common.refresh': 'Refresh',
  'common.close': 'Close',
  'common.cancel': 'Cancel',
  'common.copy': 'Copy',
  'common.copied': 'Copied',
  'common.all': 'All',
  'common.none': '—',
  'common.expandAll': 'Expand all',
  'common.collapseAll': 'Collapse all',
  'common.dismiss': 'Dismiss',
  'common.requestFailed': 'Request failed',
  'common.loadFailed': 'Failed to load',

  'chat.title': 'Customer chat',
  'chat.subtitle': 'Bilingual pre- and after-sales answers with knowledge citations and tool traces',
  'chat.session': 'Session',
  'chat.sessionId': 'Session ID',
  'chat.switch': 'Load',
  'chat.newSession': 'New',
  'chat.recent': 'Recent',
  'chat.replyLang': 'Reply language',
  'chat.replyLang.auto': 'Auto',
  'chat.platform': 'Platform',
  'chat.market': 'Market',
  'chat.handoff': 'Hand off',
  'chat.handoffHint': 'Escalate to a human agent and open a ticket',
  'chat.role.user': 'Customer',
  'chat.role.agent': 'Agent',
  'chat.empty.title': 'Start a new conversation',
  'chat.empty.desc': 'Pick a sample prompt or type a customer message below. Answers show knowledge citations and tool-call traces.',
  'chat.suggestionsLabel': 'Sample prompts',
  'chat.composer.placeholder': 'Type the customer message. Enter to send, Shift+Enter for a new line',
  'chat.composer.hint': 'Sent to /api/chat',
  'chat.send': 'Send',
  'chat.sending': 'Sending',
  'chat.thinking': 'Agent is typing…',
  'chat.copyReply': 'Copy reply',
  'chat.intent': 'Intent',
  'chat.promptVersion': 'Prompt',
  'chat.latency': 'Latency',
  'chat.citations.title': 'Citations',
  'chat.citations.empty': 'No knowledge chunks cited',
  'chat.citations.section': 'Section',
  'chat.citations.open': 'Open source',
  'chat.tools.title': 'Tool calls',
  'chat.tools.write': 'Write',
  'chat.tools.ok': 'OK',
  'chat.tools.fail': 'Failed',
  'chat.tools.args': 'Arguments',
  'chat.tools.result': 'Result',
  'chat.clarify.title': 'Clarification needed',
  'chat.clarify.note': 'The agent is asking for missing information instead of guessing.',
  'chat.handoff.title': 'Handed off to a human',
  'chat.handoff.ticket': 'Ticket',
  'chat.handoff.reason': 'Reason',
  'chat.approval.title': 'Approval required',
  'chat.approval.desc': 'This tool performs a write action and runs only after approval.',
  'chat.approval.tool': 'Tool',
  'chat.approval.args': 'Arguments',
  'chat.approval.note': 'Reviewer note (optional)',
  'chat.approval.notePlaceholder': 'e.g. cap the coupon at 5 USD',
  'chat.approval.approve': 'Approve',
  'chat.approval.reject': 'Reject',
  'chat.approval.approving': 'Submitting…',
  'chat.approval.dismiss': 'Later',
  'chat.approval.pending': 'Pending approval',
  'chat.approval.approved': 'Approved',
  'chat.approval.rejected': 'Rejected',
  'chat.approval.open': 'Review',
  'chat.approval.error': 'Approval submission failed',
  'chat.approval.toastApproved': 'Approved and executed the write action',
  'chat.approval.toastRejected': 'Rejected the write action',
  'chat.error': 'Message failed to send',
  'chat.context.title': 'Session info',
  'chat.context.turns': 'Turns',
  'chat.context.tokens': 'Total tokens',
  'chat.context.cost': 'Total cost',
  'chat.context.intent': 'Last intent',
  'chat.context.replyLang': 'Reply language',
  'chat.context.mockNote': 'Mock data is active. Flip USE_MOCK off in src/api/config.ts once the backend is ready.',
  'chat.context.copySession': 'Copy session id',

  'tickets.title': 'Tickets',
  'tickets.subtitle': 'After-sales queue with SLA countdown by priority',
  'tickets.count': '{n} tickets',
  'tickets.filter.state': 'State',
  'tickets.filter.priority': 'Priority',
  'tickets.filter.reset': 'Reset filters',
  'tickets.filter.allStates': 'All states',
  'tickets.filter.allPriorities': 'All priorities',
  'tickets.col.id': 'Ticket / summary',
  'tickets.col.state': 'State',
  'tickets.col.priority': 'Priority',
  'tickets.col.sentiment': 'Sentiment',
  'tickets.col.intent': 'Intent',
  'tickets.col.assignee': 'Assignee',
  'tickets.col.sla': 'SLA',
  'tickets.col.created': 'Created',
  'tickets.unassigned': 'Unassigned',
  'tickets.loading': 'Loading tickets…',
  'tickets.empty': 'No tickets match the filters',
  'tickets.empty.hint': 'Try changing the filters.',
  'tickets.sla.remaining': '{time} left',
  'tickets.sla.overdue': '{time} overdue',
  'tickets.sla.done': 'Completed',
  'tickets.sla.calc': 'Based on {priority}: {hours}h',
  'tickets.detail.title': 'Ticket detail',
  'tickets.detail.summary': 'Summary',
  'tickets.detail.session': 'Session ID',
  'tickets.detail.order': 'Order',
  'tickets.detail.intent': 'Intent',
  'tickets.detail.assignee': 'Assignee',
  'tickets.detail.sentiment': 'Sentiment',
  'tickets.detail.state': 'State',
  'tickets.detail.priority': 'Priority',
  'tickets.detail.created': 'Created',
  'tickets.detail.updated': 'Updated',
  'tickets.detail.slaDue': 'SLA due',
  'tickets.detail.citations': 'Citations',
  'tickets.detail.noCitations': 'No citations',
  'tickets.transition.title': 'State transitions',
  'tickets.transition.note': 'Transition note (optional)',
  'tickets.transition.notePlaceholder': 'Why is this ticket moving?',
  'tickets.transition.current': 'Current state',
  'tickets.transition.allowed': 'Only contract-defined transitions are enabled',
  'tickets.transition.allowedTargets': 'Allowed targets: {targets}',
  'tickets.transition.illegal': 'Transition {from} → {to} is not allowed',
  'tickets.transition.terminal': 'Closed is terminal; no further transitions',
  'tickets.transition.chooseOther': 'Choose an allowed target state',
  'tickets.transition.busy': 'Updating…',
  'tickets.transition.success': 'Ticket moved to {state}',
  'tickets.transition.failed': 'Transition failed',
  'tickets.copyId': 'Copy ticket id',

  'eval.title': 'Eval dashboard',
  'eval.subtitle': 'Runs, metrics, prompt comparison, and failure review',
  'eval.form.title': 'New eval run',
  'eval.form.suite': 'Suite',
  'eval.form.lang': 'Language',
  'eval.form.prompt': 'Prompt version',
  'eval.form.limit': 'Case limit',
  'eval.form.limitHint': '1–100 cases',
  'eval.form.run': 'Run evaluation',
  'eval.form.running': 'Running…',
  'eval.form.mockHint': 'Mock mode simulates a ~1.4s running → completed lifecycle so polling is exercised.',
  'eval.run.runningTitle': 'Running',
  'eval.run.runningDesc': 'run_id {id} · executing cases and aggregating metrics',
  'eval.run.failed': 'Run failed',
  'eval.run.completed': 'Completed',
  'eval.run.timeout': 'Evaluation polling timed out. Try again shortly.',
  'eval.run.meta': 'run_id {id} · {suite} · {lang} · {prompt} · {n} cases',
  'eval.empty.title': 'No eval run yet',
  'eval.empty.desc': 'Choose a suite and prompt version, then run. Metrics and failure cases will appear here.',
  'eval.metrics.title': 'Core metrics',
  'eval.answer.llm': 'LLM judge',
  'eval.answer.manual': 'Human spot-check',
  'eval.compare.title': 'Prompt version comparison',
  'eval.compare.subtitle': 'Metric by metric, Δ = {b} − {a}; lower is better for latency and cost',
  'eval.compare.metric': 'Metric',
  'eval.compare.delta': 'Δ',
  'eval.compare.better': 'better',
  'eval.compare.worse': 'worse',
  'eval.compare.same': 'same',
  'eval.compare.loading': 'Loading comparison…',
  'eval.compare.error': 'Failed to load comparison',
  'eval.compare.empty': 'No comparable versions',
  'eval.failures.title': 'Failed cases',
  'eval.failures.count': '{n} failed of {total}',
  'eval.failures.empty': 'No failed cases in this run',
  'eval.failures.query': 'Query',
  'eval.failures.expected': 'Expected',
  'eval.failures.actual': 'Actual',
  'eval.failures.intent': 'Intent',
  'eval.failures.behavior': 'Behavior',
  'eval.failures.tools': 'Tools',
  'eval.failures.citations': 'Citations',
  'eval.failures.answer': 'Answer',
  'eval.failures.error': 'Error',
  'eval.failures.latency': 'Latency',
  'eval.failures.cost': 'Cost',
  'eval.failures.flags': 'Checks',
  'eval.failures.queryMissing': 'Backend did not include the query field',
  'eval.failures.expand': 'Expand',
  'eval.failures.collapse': 'Collapse',
  'eval.flag.pass': 'Pass',
  'eval.flag.fail': 'Fail',
  'eval.flag.tool': 'Tools',
  'eval.flag.clarification': 'Clarify',
  'eval.flag.handoff': 'Handoff',
  'eval.flag.refusal': 'Refusal',
  'eval.flag.retrieval': 'Retrieval',
  'eval.flag.answer': 'Answer',
  'eval.flag.citation': 'Citation',
  'eval.toast.finished': 'Eval finished: {n} cases',
  'eval.toast.started': 'Eval run submitted',

  'copy.failed': 'Copy failed',
}

const messages: Record<Locale, Dict> = { zh, en }

const STORAGE =
  typeof window !== 'undefined' ? window.localStorage.getItem(STORAGE_KEY) : null
const locale = ref<Locale>(STORAGE === 'en' ? 'en' : 'zh')

function applyDocumentLang(value: Locale): void {
  if (typeof document !== 'undefined') {
    document.documentElement.lang = value === 'zh' ? 'zh-CN' : 'en'
  }
}

applyDocumentLang(locale.value)

export function setLocale(value: Locale): void {
  locale.value = value
  applyDocumentLang(value)
  if (typeof window !== 'undefined') window.localStorage.setItem(STORAGE_KEY, value)
}

function pick(pair: readonly [string, string]): string {
  return locale.value === 'zh' ? pair[0] : pair[1]
}

const STATE_LABELS: Record<TicketState, readonly [string, string]> = {
  new: ['新建', 'New'],
  triaged: ['已分诊', 'Triaged'],
  in_progress: ['处理中', 'In progress'],
  waiting_customer: ['等待客户', 'Waiting customer'],
  resolved: ['已解决', 'Resolved'],
  closed: ['已关闭', 'Closed'],
}

const SENTIMENT_LABELS: Record<Sentiment, readonly [string, string]> = {
  positive: ['正向', 'Positive'],
  neutral: ['中性', 'Neutral'],
  negative: ['负向', 'Negative'],
}

const SOURCE_TYPE_LABELS: Record<SourceType, readonly [string, string]> = {
  product: ['商品', 'Product'],
  policy: ['政策', 'Policy'],
  faq: ['问答', 'FAQ'],
  ticket: ['工单', 'Ticket'],
}

const SUITE_LABELS: Record<string, readonly [string, string]> = {
  product: ['商品', 'Product'],
  policy: ['政策', 'Policy'],
  conversation: ['多轮对话', 'Conversation'],
  clarify: ['追问', 'Clarify'],
  zh: ['售前中文100条', 'Pre-sale ZH (100)'],
  en: ['售前英文100条', 'Pre-sale EN (100)'],
  aftersale: ['售后工单80条', 'After-sales tickets (80)'],
  safety: ['安全对抗60条', 'Safety adversarial (60)'],
}

const METRIC_LABELS: Record<string, readonly [string, string]> = {
  intent_macro_f1: ['意图 macro-F1', 'Intent macro-F1'],
  retrieval_hit_at_5: ['检索 hit@5', 'Retrieval hit@5'],
  tool_accuracy: ['工具准确率', 'Tool accuracy'],
  clarification_accuracy: ['追问准确率', 'Clarification accuracy'],
  handoff_accuracy: ['转人工准确率', 'Handoff accuracy'],
  answer_correctness: ['回答正确率', 'Answer correctness'],
  citation_correctness: ['引用正确率', 'Citation correctness'],
  latency_p50_ms: ['P50 延迟', 'P50 latency'],
  latency_p95_ms: ['P95 延迟', 'P95 latency'],
  cost_per_turn_cny: ['单轮成本', 'Cost per turn'],
}

const METRIC_NOTES: Record<string, readonly [string, string]> = {
  intent_macro_f1: ['封闭集售前意图的宏平均 F1', 'Macro-F1 over the closed pre-sale intent set'],
  retrieval_hit_at_5: [
    '期望 doc_id 出现在前 5 条召回中',
    'Expected doc_id appears in the top-5 retrieved chunks',
  ],
  tool_accuracy: [
    '期望工具集与实际调用集完全一致',
    'Expected tool set exactly matches the called set',
  ],
  clarification_accuracy: [
    'needs_clarification 与期望一致',
    'needs_clarification matches the expected flag',
  ],
  handoff_accuracy: ['handoff 与 should_handoff 一致', 'handoff matches should_handoff'],
  answer_correctness: [
    'LLM 判定与人工抽检分列，不合并',
    'LLM judge and human spot-check reported separately',
  ],
  citation_correctness: [
    '引用 doc_id 存在且支撑结论',
    'Cited doc_id exists and supports the answer',
  ],
  latency_p50_ms: ['单轮端到端中位耗时', 'Median end-to-end latency per turn'],
  latency_p95_ms: ['单轮端到端 95 分位耗时', 'P95 end-to-end latency per turn'],
  cost_per_turn_cny: ['按 token 单价折算人民币', 'Token usage converted to CNY'],
}

export function stateLabel(state: TicketState): string {
  return pick(STATE_LABELS[state] ?? ['未知', 'Unknown'])
}

export function sentimentLabel(sentiment: Sentiment): string {
  return pick(SENTIMENT_LABELS[sentiment] ?? ['未知', 'Unknown'])
}

export function sourceTypeLabel(type: SourceType): string {
  return pick(SOURCE_TYPE_LABELS[type] ?? ['未知', 'Unknown'])
}

export function suiteLabel(suite: Suite | string): string {
  const pair = SUITE_LABELS[suite as Suite]
  return pair ? pick(pair) : String(suite)
}

export function metricLabel(key: string): string {
  const pair = METRIC_LABELS[key]
  return pair ? pick(pair) : key
}

export function metricNote(key: string): string {
  const pair = METRIC_NOTES[key]
  return pair ? pick(pair) : ''
}

export function isLowerBetter(metricKey: string): boolean {
  return metricKey === 'latency_p50_ms' || metricKey === 'latency_p95_ms' || metricKey === 'cost_per_turn_cny'
}

function interpolate(template: string, params?: Record<string, string | number>): string {
  if (!params) return template
  return template.replace(/\{(\w+)\}/g, (match, token: string) => {
    return token in params ? String(params[token]) : match
  })
}

export function useI18n(): {
  locale: Ref<Locale>
  isZh: ComputedRef<boolean>
  t: (key: string, params?: Record<string, string | number>) => string
  setLocale: (value: Locale) => void
} {
  function t(key: string, params?: Record<string, string | number>): string {
    const dict = messages[locale.value]
    const fallback = messages.zh
    return interpolate(dict[key] ?? fallback[key] ?? key, params)
  }

  return {
    locale,
    isZh: computed(() => locale.value === 'zh'),
    t,
    setLocale,
  }
}