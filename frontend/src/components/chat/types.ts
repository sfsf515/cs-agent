import type {
  ChatResponse,
  Lang,
  Market,
  PendingApproval,
  Platform,
} from '@/api/types'

export type ApprovalStatus = 'pending' | 'approved' | 'rejected'

export interface ChatApprovalState {
  approval: PendingApproval
  status: ApprovalStatus
  note: string
}

export interface ChatTurn {
  id: string
  role: 'user' | 'assistant'
  text: string
  createdAt: number
  response?: ChatResponse
  approval?: ChatApprovalState
}

export interface ChatSession {
  id: string
  replyLang: Lang | null
  platform: Platform
  market: Market
  turns: ChatTurn[]
  updatedAt: number
}