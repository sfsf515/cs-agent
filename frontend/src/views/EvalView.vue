<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import Badge from '@/components/Badge.vue'
import Icon from '@/components/Icon.vue'
import RunForm from '@/components/eval/RunForm.vue'
import MetricCard from '@/components/eval/MetricCard.vue'
import CompareTable from '@/components/eval/CompareTable.vue'
import FailureCaseList from '@/components/eval/FailureCaseList.vue'
import { compareEvalVersions, getEvalRun, startEvalRun } from '@/api/eval'
import { delay } from '@/api/client'
import type { EvalCompareResponse, EvalRun, EvalRunParams } from '@/api/types'
import { useI18n, metricLabel, metricNote, suiteLabel } from '@/i18n'
import { useToast } from '@/composables/useToast'
import { formatCny, formatDateTime, formatPercent } from '@/utils/format'

const { t, locale } = useI18n()
const { push } = useToast()

const form = ref<EvalRunParams>({
  suite: 'zh',
  lang: 'zh',
  prompt_version: 'v2',
  limit: 20,
})

const running = ref(false)
const runError = ref('')
const run = ref<EvalRun | null>(null)
const activeRunId = ref('')

const compare = ref<EvalCompareResponse | null>(null)
const compareLoading = ref(true)
const compareError = ref('')

let pollToken = 0

interface MetricCardModel {
  key: string
  label: string
  note: string
  value: string
  valueLabel?: string
  secondary?: { label: string; value: string }
}

const metricCards = computed<MetricCardModel[]>(() => {
  const metrics = run.value?.metrics
  if (!metrics) return []
  return [
    {
      key: 'intent_macro_f1',
      label: metricLabel('intent_macro_f1'),
      note: metricNote('intent_macro_f1'),
      value: formatPercent(metrics.intent_macro_f1),
    },
    {
      key: 'retrieval_hit_at_5',
      label: metricLabel('retrieval_hit_at_5'),
      note: metricNote('retrieval_hit_at_5'),
      value: formatPercent(metrics.retrieval_hit_at_5),
    },
    {
      key: 'tool_accuracy',
      label: metricLabel('tool_accuracy'),
      note: metricNote('tool_accuracy'),
      value: formatPercent(metrics.tool_accuracy),
    },
    {
      key: 'clarification_accuracy',
      label: metricLabel('clarification_accuracy'),
      note: metricNote('clarification_accuracy'),
      value: formatPercent(metrics.clarification_accuracy),
    },
    {
      key: 'handoff_accuracy',
      label: metricLabel('handoff_accuracy'),
      note: metricNote('handoff_accuracy'),
      value: formatPercent(metrics.handoff_accuracy),
    },
    {
      key: 'answer_correctness',
      label: metricLabel('answer_correctness'),
      note: metricNote('answer_correctness'),
      value: formatPercent(metrics.answer_correctness),
      valueLabel: t('eval.answer.llm'),
      secondary: {
        label: t('eval.answer.manual'),
        value: formatPercent(metrics.answer_correctness_manual),
      },
    },
    {
      key: 'citation_correctness',
      label: metricLabel('citation_correctness'),
      note: metricNote('citation_correctness'),
      value: formatPercent(metrics.citation_correctness),
    },
    {
      key: 'latency_p50_ms',
      label: metricLabel('latency_p50_ms'),
      note: metricNote('latency_p50_ms'),
      value: `${Math.round(metrics.latency_p50_ms)} ms`,
    },
    {
      key: 'latency_p95_ms',
      label: metricLabel('latency_p95_ms'),
      note: metricNote('latency_p95_ms'),
      value: `${Math.round(metrics.latency_p95_ms)} ms`,
    },
    {
      key: 'cost_per_turn_cny',
      label: metricLabel('cost_per_turn_cny'),
      note: metricNote('cost_per_turn_cny'),
      value: formatCny(metrics.cost_per_turn_cny, 4),
    },
  ]
})

const runMeta = computed(() => {
  const current = run.value
  if (!current) return ''
  return t('eval.run.meta', {
    id: current.run_id,
    suite: suiteLabel(current.suite),
    lang: current.lang,
    prompt: current.prompt_version,
    n: current.case_count,
  })
})

async function loadCompare(): Promise<void> {
  compareLoading.value = true
  compareError.value = ''
  try {
    compare.value = await compareEvalVersions(['zh-v1', 'zh-v2'])
  } catch (error) {
    compareError.value =
      error instanceof Error ? `${t('eval.compare.error')}: ${error.message}` : t('eval.compare.error')
  } finally {
    compareLoading.value = false
  }
}

async function startRun(): Promise<void> {
  if (running.value) return
  const token = ++pollToken
  running.value = true
  runError.value = ''
  run.value = null
  activeRunId.value = ''

  try {
    const runId = await startEvalRun({ ...form.value })
    if (token !== pollToken) return
    activeRunId.value = runId
    push(t('eval.toast.started'), 'info')

    for (let attempt = 0; attempt < 40; attempt += 1) {
      if (token !== pollToken) return
      const result = await getEvalRun(runId)
      if (token !== pollToken) return
      run.value = result

      if (result.status === 'completed') {
        running.value = false
        push(t('eval.toast.finished', { n: result.case_count }), 'success')
        return
      }
      if (result.status === 'failed') {
        running.value = false
        runError.value = result.error || t('eval.run.failed')
        push(runError.value, 'error')
        return
      }
      await delay(700)
    }

    if (token === pollToken) {
      running.value = false
      run.value = null
      runError.value = t('eval.run.timeout')
    }
  } catch (error) {
    if (token !== pollToken) return
    running.value = false
    run.value = null
    runError.value = error instanceof Error ? error.message : t('common.requestFailed')
  }
}

onMounted(() => {
  void loadCompare()
})
</script>

<template>
  <div class="view eval-view">
    <header class="view-intro">
      <div>
        <h1>{{ t('eval.title') }}</h1>
        <p>{{ t('eval.subtitle') }}</p>
      </div>
    </header>

    <RunForm v-model="form" :busy="running" @run="startRun" />

    <p v-if="runError" class="error-banner" role="alert">
      <Icon name="alert" :size="15" />
      <span>{{ runError }}</span>
      <button class="btn sm" type="button" @click="startRun">{{ t('common.retry') }}</button>
    </p>

    <section v-if="running" class="run-state card">
      <div class="state-main">
        <span class="spinner"></span>
        <div>
          <strong>{{ t('eval.run.runningTitle') }}</strong>
          <p class="mono">{{ t('eval.run.runningDesc', { id: activeRunId || '…' }) }}</p>
        </div>
      </div>
    </section>

    <template v-if="run && run.status === 'completed'">
      <div class="run-meta card">
        <div class="run-meta-main">
          <span class="run-meta-icon"><Icon name="chart" :size="16" /></span>
          <div class="run-meta-text">
            <span class="run-meta-label mono">{{ run.run_id }}</span>
            <p>{{ runMeta }}</p>
          </div>
        </div>
        <div class="run-meta-right">
          <Badge tone="success" dot>{{ t('eval.run.completed') }}</Badge>
          <span class="run-time mono">{{ formatDateTime(run.completed_at, locale) }}</span>
        </div>
      </div>

      <section v-if="run.metrics" class="metrics-block">
        <div class="section-heading">
          <h2>{{ t('eval.metrics.title') }}</h2>
          <span class="section-hint">{{ suiteLabel(run.suite) }} · {{ run.case_count }}</span>
        </div>
        <div class="metric-grid">
          <MetricCard
            v-for="card in metricCards"
            :key="card.key"
            :label="card.label"
            :value="card.value"
            :value-label="card.valueLabel"
            :secondary="card.secondary"
            :note="card.note"
          />
        </div>
      </section>
    </template>

    <CompareTable
      :data="compare"
      :loading="compareLoading"
      :error="compareError"
      @retry="loadCompare"
    />

    <FailureCaseList v-if="run && run.status === 'completed'" :cases="run.cases" />

    <section v-if="!running && !run && !runError" class="empty-run card">
      <span class="empty-icon"><Icon name="chart" :size="20" /></span>
      <strong>{{ t('eval.empty.title') }}</strong>
      <p>{{ t('eval.empty.desc') }}</p>
    </section>
  </div>
</template>

<style scoped>
.eval-view {
  max-width: 1240px;
}

.error-banner {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 14px;
  padding: 9px 12px;
  border: 1px solid var(--danger-border);
  border-radius: 6px;
  background: var(--danger-soft);
  color: var(--danger);
  font-size: 12px;
}

.error-banner span {
  flex: 1;
  min-width: 0;
  overflow-wrap: anywhere;
}

.run-state {
  margin-bottom: 14px;
  padding: 14px 16px;
}

.state-main {
  display: flex;
  align-items: center;
  gap: 12px;
}

.state-main strong {
  display: block;
  font-size: 13px;
}

.state-main p {
  margin-top: 2px;
  font-size: 11px;
  color: var(--muted);
  overflow-wrap: anywhere;
}

.run-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding: 10px 14px;
  margin-bottom: 14px;
}

.run-meta-main {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.run-meta-icon {
  flex: none;
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 6px;
  background: var(--primary-soft);
  color: var(--primary);
}

.run-meta-text {
  min-width: 0;
}

.run-meta-label {
  display: block;
  font-size: 11px;
  font-weight: 600;
  color: var(--text-2);
}

.run-meta-text p {
  margin-top: 1px;
  font-size: 10.5px;
  color: var(--muted);
  overflow-wrap: anywhere;
}

.run-meta-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.run-time {
  font-size: 10.5px;
  color: var(--muted);
}

.section-heading {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  margin: 4px 0 9px;
}

.section-heading h2 {
  font-size: 14px;
}

.section-hint {
  font-size: 11px;
  color: var(--muted);
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(158px, 1fr));
  gap: 9px;
  margin-bottom: 18px;
}

.empty-run {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  padding: 34px 20px;
  text-align: center;
  color: var(--muted);
}

.empty-run strong {
  color: var(--text-2);
  font-size: 13px;
}

.empty-run p {
  max-width: 440px;
  font-size: 11.5px;
  line-height: 1.55;
}

.empty-icon {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  margin-bottom: 5px;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--surface-2);
  color: var(--muted);
}

@media (max-width: 640px) {
  .run-meta {
    align-items: flex-start;
  }

  .run-meta-right {
    width: 100%;
    justify-content: space-between;
  }

  .metric-grid {
    gap: 8px;
  }
}
</style>