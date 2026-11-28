<script setup lang="ts">
import { computed, ref } from 'vue'
import Badge from '@/components/Badge.vue'
import Icon from '@/components/Icon.vue'
import { useI18n, suiteLabel } from '@/i18n'
import type { EvalCaseResult } from '@/api/types'
import { formatCny, formatDurationMs, formatPercent } from '@/utils/format'

const props = defineProps<{ cases: EvalCaseResult[] }>()
const { t } = useI18n()
const openMap = ref<Record<string, boolean>>({})

type FlagField =
  | 'tool_hit'
  | 'clarification_ok'
  | 'handoff_ok'
  | 'refusal_ok'
  | 'retrieval_hit_at_5'

function isFailure(item: EvalCaseResult): boolean {
  if (item.error) return true
  if (item.intent_predicted && item.intent_predicted !== item.intent_expected) return true
  if (item.tool_hit === false) return true
  if (item.clarification_ok === false) return true
  if (item.handoff_ok === false) return true
  if (item.refusal_ok === false) return true
  if (item.retrieval_hit_at_5 === false) return true
  if (item.answer_score !== null && item.answer_score < 0.6) return true
  if (item.citation_score !== null && item.citation_score < 0.6) return true
  return false
}

const failures = computed(() => props.cases.filter(isFailure))

function toggle(caseId: string): void {
  openMap.value = { ...openMap.value, [caseId]: !openMap.value[caseId] }
}

function isOpen(caseId: string): boolean {
  return Boolean(openMap.value[caseId])
}

function flagEntries(item: EvalCaseResult): { label: string; ok: boolean }[] {
  const defs: { field: FlagField; label: string }[] = [
    { field: 'tool_hit', label: t('eval.flag.tool') },
    { field: 'clarification_ok', label: t('eval.flag.clarification') },
    { field: 'handoff_ok', label: t('eval.flag.handoff') },
    { field: 'refusal_ok', label: t('eval.flag.refusal') },
    { field: 'retrieval_hit_at_5', label: t('eval.flag.retrieval') },
  ]
  return defs.flatMap((def) => {
    const value = item[def.field]
    if (value === null || value === undefined) return []
    return [{ label: def.label, ok: value }]
  })
}

function joinList(values: string[] | undefined): string {
  return values && values.length ? values.join(', ') : '—'
}

function scoreTone(score: number): 'success' | 'warning' | 'danger' {
  if (score >= 0.8) return 'success'
  if (score >= 0.6) return 'warning'
  return 'danger'
}
</script>

<template>
  <section class="card failures-card">
    <div class="card-head">
      <span class="card-title">{{ t('eval.failures.title') }}</span>
      <span class="count-text">
        {{ t('eval.failures.count', { n: failures.length, total: props.cases.length }) }}
      </span>
    </div>

    <p v-if="!failures.length" class="empty-line">{{ t('eval.failures.empty') }}</p>

    <div v-else class="fail-list">
      <article
        v-for="item in failures"
        :key="item.case_id"
        class="fail-item"
        :class="{ open: isOpen(item.case_id) }"
      >
        <button
          class="fail-head"
          type="button"
          :aria-expanded="isOpen(item.case_id)"
          @click="toggle(item.case_id)"
        >
          <span class="case-id mono">{{ item.case_id }}</span>
          <Badge tone="neutral">{{ suiteLabel(item.suite) }}</Badge>
          <span class="intent-pair">
            <span class="intent mono">{{ item.intent_expected }}</span>
            <Icon class="intent-arrow" name="chevron-right" :size="11" />
            <span class="intent mono bad">{{ item.intent_predicted || '—' }}</span>
          </span>
          <span v-if="item.error" class="error-tag">{{ t('eval.failures.error') }}</span>
          <span class="latency mono">{{ formatDurationMs(item.latency_ms) }}</span>
          <Icon
            class="chevron"
            :class="{ open: isOpen(item.case_id) }"
            name="chevron-down"
            :size="14"
          />
        </button>

        <div v-if="isOpen(item.case_id)" class="fail-body">
          <div class="query-row">
            <span class="block-k">{{ t('eval.failures.query') }}</span>
            <p class="query-text" :class="{ missing: !item.query }">
              {{ item.query || t('eval.failures.queryMissing') }}
            </p>
          </div>

          <div class="sides">
            <section class="side expected">
              <h4>{{ t('eval.failures.expected') }}</h4>
              <dl>
                <div class="kv">
                  <dt>{{ t('eval.failures.intent') }}</dt>
                  <dd class="mono">{{ item.intent_expected }}</dd>
                </div>
                <div class="kv">
                  <dt>{{ t('eval.failures.behavior') }}</dt>
                  <dd>{{ item.behavior_expected || '—' }}</dd>
                </div>
                <div class="kv">
                  <dt>{{ t('eval.failures.tools') }}</dt>
                  <dd class="mono">{{ joinList(item.expected_tools) }}</dd>
                </div>
                <div class="kv">
                  <dt>{{ t('eval.failures.citations') }}</dt>
                  <dd class="mono">{{ joinList(item.expected_citations) }}</dd>
                </div>
                <div class="kv">
                  <dt>{{ t('eval.failures.answer') }}</dt>
                  <dd>{{ item.expected_answer || '—' }}</dd>
                </div>
              </dl>
            </section>

            <section class="side actual">
              <h4>{{ t('eval.failures.actual') }}</h4>
              <dl>
                <div class="kv">
                  <dt>{{ t('eval.failures.intent') }}</dt>
                  <dd class="mono">{{ item.intent_predicted || '—' }}</dd>
                </div>
                <div class="kv">
                  <dt>{{ t('eval.failures.behavior') }}</dt>
                  <dd>{{ item.behavior_predicted || '—' }}</dd>
                </div>
                <div class="kv">
                  <dt>{{ t('eval.failures.tools') }}</dt>
                  <dd class="mono">{{ joinList(item.predicted_tools) }}</dd>
                </div>
                <div class="kv">
                  <dt>{{ t('eval.failures.citations') }}</dt>
                  <dd class="mono">{{ joinList(item.predicted_citations) }}</dd>
                </div>
                <div class="kv">
                  <dt>{{ t('eval.failures.answer') }}</dt>
                  <dd>{{ item.actual_answer || '—' }}</dd>
                </div>
              </dl>

              <div v-if="item.error" class="error-block">
                <span class="block-k">{{ t('eval.failures.error') }}</span>
                <p>{{ item.error }}</p>
              </div>
            </section>
          </div>

          <div class="flags-row">
            <span class="block-k">{{ t('eval.failures.flags') }}</span>
            <span
              v-for="flag in flagEntries(item)"
              :key="flag.label"
              class="flag"
              :class="flag.ok ? 'pass' : 'fail'"
            >
              <Icon :name="flag.ok ? 'check' : 'close'" :size="11" />
              {{ flag.label }}
            </span>
          </div>

          <div class="scores-row">
            <span v-if="item.answer_score !== null" class="score">
              <span class="score-k">{{ t('eval.flag.answer') }}</span>
              <Badge :tone="scoreTone(item.answer_score)" mono>
                {{ formatPercent(item.answer_score) }}
              </Badge>
            </span>
            <span v-if="item.citation_score !== null" class="score">
              <span class="score-k">{{ t('eval.flag.citation') }}</span>
              <Badge :tone="scoreTone(item.citation_score)" mono>
                {{ formatPercent(item.citation_score) }}
              </Badge>
            </span>
            <span class="meta mono">prompt {{ item.prompt_version }}</span>
            <span class="meta mono">
              {{ formatDurationMs(item.latency_ms) }} · {{ formatCny(item.cost_cny, 4) }}
            </span>
          </div>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
.failures-card {
  overflow: hidden;
}

.count-text {
  font-size: 11px;
  color: var(--muted);
}

.empty-line {
  padding: 18px 16px;
  color: var(--muted);
  font-size: 12px;
}

.fail-list {
  display: flex;
  flex-direction: column;
}

.fail-item {
  border-top: 1px solid var(--border);
}

.fail-item:first-child {
  border-top: 0;
}

.fail-head {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  width: 100%;
  padding: 10px 14px;
  border: 0;
  background: transparent;
  text-align: left;
}

.fail-head:hover {
  background: #fbfcfe;
}

.fail-item.open .fail-head {
  background: var(--surface-2);
}

.case-id {
  font-size: 11.5px;
  font-weight: 600;
  color: var(--text);
}

.intent-pair {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 1px 6px;
  border-radius: 4px;
  border: 1px solid var(--border);
  background: var(--surface-2);
}

.intent {
  font-size: 10px;
  color: var(--text-2);
}

.intent.bad {
  color: var(--danger);
}

.intent-arrow {
  color: var(--muted);
}

.error-tag {
  padding: 1px 6px;
  border-radius: 4px;
  background: var(--danger-soft);
  color: var(--danger);
  font-size: 10px;
  font-weight: 600;
}

.latency {
  margin-left: auto;
  color: var(--muted);
  font-size: 10.5px;
}

.chevron {
  flex: none;
  color: var(--muted);
  transition: transform 0.12s ease;
}

.chevron.open {
  transform: rotate(180deg);
}

.fail-body {
  padding: 2px 14px 14px;
  background: var(--surface-2);
}

.query-row {
  padding: 10px 11px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--surface);
}

.block-k {
  display: block;
  margin-bottom: 3px;
  color: var(--muted);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}

.query-text {
  color: var(--text);
  font-size: 12.5px;
  line-height: 1.55;
  overflow-wrap: anywhere;
}

.query-text.missing {
  color: var(--muted);
  font-style: italic;
}

.sides {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 10px;
}

.side {
  min-width: 0;
  padding: 10px 11px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--surface);
}

.side.expected {
  border-top: 2px solid var(--border-strong);
}

.side.actual {
  border-top: 2px solid var(--warning);
}

.side h4 {
  margin-bottom: 6px;
  color: var(--muted);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.03em;
  text-transform: uppercase;
}

.side dl {
  margin: 0;
}

.kv {
  display: grid;
  grid-template-columns: 58px minmax(0, 1fr);
  gap: 6px;
  padding: 4px 0;
  border-top: 1px dashed var(--border);
  font-size: 11.5px;
}

.kv:first-child {
  border-top: 0;
  padding-top: 0;
}

.kv dt {
  color: var(--muted);
}

.kv dd {
  margin: 0;
  color: var(--text-2);
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.error-block {
  margin-top: 8px;
  padding: 7px 8px;
  border-radius: 5px;
  background: var(--danger-soft);
  color: var(--danger);
  font-size: 11px;
}

.error-block p {
  overflow-wrap: anywhere;
}

.flags-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 10px;
}

.flags-row .block-k {
  margin: 0 2px 0 0;
}

.flag {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px 7px;
  border-radius: 999px;
  border: 1px solid var(--border);
  font-size: 10.5px;
}

.flag.pass {
  border-color: var(--success-border);
  background: var(--success-soft);
  color: var(--success);
}

.flag.fail {
  border-color: var(--danger-border);
  background: var(--danger-soft);
  color: var(--danger);
}

.scores-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: 9px;
  padding-top: 8px;
  border-top: 1px dashed var(--border);
}

.score {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.score-k {
  font-size: 10.5px;
  color: var(--muted);
}

.meta {
  color: var(--muted);
  font-size: 10.5px;
}

.meta:first-of-type {
  margin-left: auto;
}

@media (max-width: 700px) {
  .sides {
    grid-template-columns: minmax(0, 1fr);
  }

  .latency {
    margin-left: 0;
    flex-basis: 100%;
  }

  .fail-head {
    gap: 6px;
  }

  .meta:first-of-type {
    margin-left: 0;
  }
}
</style>