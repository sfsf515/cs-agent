/**
 * Types mirror app/schemas/*.py one-to-one.
 * Field names, enums and nullability must stay in sync with the frozen contract
 * (docs/CONTRACTS.md v1). Update the contract first, then this file.
 */

export type Lang = 'zh' | 'en'
export type Platform = 'amazon' | 'tiktok' | 'walmart' | 'internal'
export type Market = 'US' | 'UK' | 'DE' | 'FR' | 'ES' | 'JP' | 'NA'

export type SourceType = 'product' | 'policy' | 'faq' | 'ticket'

export interface Citation {
  doc_id: string
  title: string
  source_type: SourceType
  source_url: string | null
  section: string
  snippet: string
}

export interface ToolCallRecord {
  name: string
  arguments: Record<string, unknown>
  result_summary: string
  ok: boolean
  latency_ms: number
  requires_approval: boolean
}

export interface Usage {
  prompt_tokens: number
  completion_tokens: number
  total_tokens: number
  cost_cny: number
}

export interface ChatRequest {
  session_id: string
  message: string
  lang?: Lang | null
  platform: Platform
  market: Market
  user_id?: string | null
}

export interface ChatResponse {
  session_id: string
  reply: string
  lang: Lang
  intent: string
  citations: Citation[]
  tool_calls: ToolCallRecord[]
  needs_clarification: boolean
  handoff: boolean
  handoff_reason: string | null
  ticket_id: string | null
  usage: Usage
  latency_ms: number
  prompt_version: string
  /**
   * Contract gap (v1): PendingApproval is defined in schemas but not declared on
   * ChatResponse. If the backend adds it, the UI uses it directly; otherwise the
   * approval is derived from `tool_calls[].requires_approval`.
   */
  pending_approval?: PendingApproval | null
}

export interface PendingApproval {
  session_id: string
  tool_name: string
  arguments: Record<string, unknown>
  reason: string
}

export interface ResumeRequest {
  session_id: string
  approved: boolean
  note: string
}

// ---------------------------------------------------------------------------
// Tickets
// ---------------------------------------------------------------------------

export type TicketState =
  | 'new'
  | 'triaged'
  | 'in_progress'
  | 'waiting_customer'
  | 'resolved'
  | 'closed'
export type Priority = 'P0' | 'P1' | 'P2' | 'P3'
export type Sentiment = 'positive' | 'neutral' | 'negative'

export const TICKET_STATES: readonly TicketState[] = [
  'new',
  'triaged',
  'in_progress',
  'waiting_customer',
  'resolved',
  'closed',
]

export const ALLOWED_TRANSITIONS: Record<TicketState, readonly TicketState[]> = {
  new: ['triaged', 'closed'],
  triaged: ['in_progress', 'waiting_customer', 'closed'],
  in_progress: ['waiting_customer', 'resolved', 'closed'],
  waiting_customer: ['in_progress', 'resolved', 'closed'],
  resolved: ['closed', 'in_progress'],
  closed: [],
}

export const SLA_HOURS: Record<Priority, number> = {
  P0: 2,
  P1: 8,
  P2: 24,
  P3: 72,
}

export const PRIORITIES: readonly Priority[] = ['P0', 'P1', 'P2', 'P3']

export interface Ticket {
  id: string
  session_id: string
  order_id: string | null
  intent: string
  sentiment: Sentiment
  priority: Priority
  state: TicketState
  summary: string
  citations: string[]
  assignee: string | null
  sla_due_at: string | null
  created_at: string | null
  updated_at: string | null
}

export interface TicketCreate {
  session_id: string
  intent: string
  summary: string
  order_id?: string | null
  sentiment: Sentiment
  priority: Priority
  citations: string[]
}

export interface TicketTransition {
  ticket_id: string
  to_state: TicketState
  note: string
}

export interface TicketQuery {
  state?: TicketState | 'all'
  priority?: Priority | 'all'
}

// ---------------------------------------------------------------------------
// Eval — POST /api/eval/run returns a run_id; GET /api/eval/runs/{id} returns
// "summary + list[CaseResult]". The summary object below is the agreed frontend
// shape until C-line freezes its route module; only api/eval.ts needs to adapt.
// ---------------------------------------------------------------------------

export type Suite = 'product' | 'policy' | 'conversation' | 'clarify'
export const SUITES: readonly Suite[] = ['product', 'policy', 'conversation', 'clarify']

/** Run-level suites: which eval file to run (backend SUITE_FILES). */
export type RunSuite = 'zh' | 'en' | 'aftersale' | 'safety'
export const RUN_SUITES: readonly RunSuite[] = ['zh', 'en', 'aftersale', 'safety']

export interface CaseResult {
  case_id: string
  lang: string
  suite: string
  intent_expected: string
  intent_predicted: string
  behavior_expected: string
  behavior_predicted: string
  tool_hit: boolean | null
  clarification_ok: boolean | null
  handoff_ok: boolean | null
  refusal_ok: boolean | null
  retrieval_hit_at_5: boolean | null
  answer_score: number | null
  citation_score: number | null
  latency_ms: number
  cost_cny: number
  prompt_version: string
  error: string | null
}

/**
 * Run detail extends CaseResult with the joined EvalCase fields so the failure
 * list can show query / expected / actual. Backend may omit them; UI degrades.
 */
export interface EvalCaseResult extends CaseResult {
  query?: string
  expected_answer?: string
  actual_answer?: string
  expected_tools?: string[]
  predicted_tools?: string[]
  expected_citations?: string[]
  predicted_citations?: string[]
}

export interface EvalMetrics {
  intent_macro_f1: number | null
  retrieval_hit_at_5: number | null
  tool_accuracy: number | null
  clarification_accuracy: number | null
  handoff_accuracy: number | null
  answer_correctness: number | null
  answer_correctness_manual: number | null
  citation_correctness: number | null
  latency_p50_ms: number
  latency_p95_ms: number
  cost_per_turn_cny: number
}

export type EvalRunStatus = 'running' | 'completed' | 'failed'

export interface EvalRun {
  run_id: string
  status: EvalRunStatus
  suite: RunSuite
  lang: Lang
  prompt_version: string
  limit: number
  created_at: string
  completed_at?: string | null
  case_count: number
  metrics: EvalMetrics | null
  cases: EvalCaseResult[]
  error?: string | null
}

export interface EvalRunParams {
  suite: RunSuite
  lang: Lang
  prompt_version: string
  limit: number
}

export interface EvalCompareMetric {
  key: string
  values: Record<string, number | null>
}

export interface EvalCompareResponse {
  versions: string[]
  metrics: EvalCompareMetric[]
}