import { http } from './client'
import { USE_MOCK } from './config'
import { mockChat, mockResumeChat } from './mock'
import type {
  ChatRequest,
  ChatResponse,
  PendingApproval,
  ResumeRequest,
} from './types'

export function sendChat(payload: ChatRequest): Promise<ChatResponse> {
  if (USE_MOCK) return mockChat(payload)
  return http<ChatResponse>('/chat', { method: 'POST', body: payload })
}

export function resumeChat(payload: ResumeRequest): Promise<ChatResponse> {
  if (USE_MOCK) return mockResumeChat(payload)
  return http<ChatResponse>('/chat/resume', { method: 'POST', body: payload })
}

/**
 * HITL approval detection.
 * Contract v1 does not declare `pending_approval` on ChatResponse. Use it when
 * present; otherwise derive from a write tool that is flagged requires_approval
 * and has NOT completed (ok=false means the tool is still awaiting approval).
 * A completed write (ok=true) after resume must not re-trigger the dialog.
 */
export function approvalFromResponse(response: ChatResponse): PendingApproval | null {
  if (response.pending_approval) return response.pending_approval
  const writeCall = response.tool_calls.find(
    (call) => call.requires_approval && !call.ok,
  )
  if (!writeCall) return null
  return {
    session_id: response.session_id,
    tool_name: writeCall.name,
    arguments: writeCall.arguments,
    reason: writeCall.result_summary,
  }
}