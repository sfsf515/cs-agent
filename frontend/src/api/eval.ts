import { http } from './client'
import { USE_MOCK } from './config'
import { mockEvalCompare, mockGetEvalRun, mockStartEvalRun } from './mock'
import type {
  EvalCompareResponse,
  EvalRun,
  EvalRunParams,
} from './types'

export async function startEvalRun(payload: EvalRunParams): Promise<string> {
  if (USE_MOCK) {
    const { run_id } = await mockStartEvalRun(payload)
    return run_id
  }
  // Contract table names the response as `run_id`; accept both shapes defensively.
  const data = await http<string | { run_id: string }>('/eval/run', {
    method: 'POST',
    body: payload,
  })
  const runId = typeof data === 'string' ? data : data.run_id
  if (!runId) throw new Error('Malformed /api/eval/run response: missing run_id')
  return runId
}

export function getEvalRun(runId: string): Promise<EvalRun> {
  if (USE_MOCK) return mockGetEvalRun(runId)
  return http<EvalRun>(`/eval/runs/${encodeURIComponent(runId)}`)
}

export function compareEvalVersions(versions: string[]): Promise<EvalCompareResponse> {
  if (USE_MOCK) return mockEvalCompare(versions)
  return http<EvalCompareResponse>('/eval/compare', {
    query: { versions: versions.join(',') },
  })
}