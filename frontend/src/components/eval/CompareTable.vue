<script setup lang="ts">
import { computed } from 'vue'
import Icon from '@/components/Icon.vue'
import { useI18n, metricLabel, metricNote, isLowerBetter } from '@/i18n'
import type { EvalCompareResponse } from '@/api/types'
import { formatCny, formatPercent } from '@/utils/format'

const props = defineProps<{
  data: EvalCompareResponse | null
  loading: boolean
  error: string
}>()

const emit = defineEmits<{ (event: 'retry'): void }>()
const { t } = useI18n()

const versions = computed(() => props.data?.versions ?? [])
const baseVersion = computed(() => versions.value[0] ?? 'v1')
const headVersion = computed(() => versions.value[versions.value.length - 1] ?? 'v2')

const subtitle = computed(() =>
  t('eval.compare.subtitle', { a: baseVersion.value, b: headVersion.value }),
)

const rows = computed(() => {
  const metrics = props.data?.metrics ?? []
  return metrics.map((metric) => {
    const values = versions.value.map((version) => metric.values[version] ?? null)
    const first = values[0] ?? null
    const last = values[values.length - 1] ?? null
    const delta = first === null || last === null ? null : last - first
    return { metric, values, delta }
  })
})

function thresholdFor(key: string): number {
  if (key === 'latency_p50_ms' || key === 'latency_p95_ms') return 1
  if (key === 'cost_per_turn_cny') return 0.00005
  return 0.0005
}

function deltaState(key: string, delta: number | null): 'better' | 'worse' | 'same' {
  if (delta === null) return 'same'
  const threshold = thresholdFor(key)
  if (Math.abs(delta) <= threshold) return 'same'
  const improving = isLowerBetter(key) ? delta < 0 : delta > 0
  return improving ? 'better' : 'worse'
}

function formatMetric(key: string, value: number | null): string {
  if (value === null) return '—'
  if (key === 'latency_p50_ms' || key === 'latency_p95_ms') return `${Math.round(value)} ms`
  if (key === 'cost_per_turn_cny') return formatCny(value, 4)
  return formatPercent(value, 1)
}

function formatDelta(key: string, delta: number | null): string {
  if (delta === null) return '—'
  if (Math.abs(delta) <= thresholdFor(key)) return '0'
  const sign = delta > 0 ? '+' : '−'
  if (key === 'latency_p50_ms' || key === 'latency_p95_ms') {
    return `${sign}${Math.round(Math.abs(delta))} ms`
  }
  if (key === 'cost_per_turn_cny') {
    return `${sign}${formatCny(Math.abs(delta), 4)}`
  }
  return `${sign}${(Math.abs(delta) * 100).toFixed(1)} pp`
}

function deltaTitle(key: string, delta: number | null): string {
  const state = deltaState(key, delta)
  if (state === 'better') return t('eval.compare.better')
  if (state === 'worse') return t('eval.compare.worse')
  return t('eval.compare.same')
}
</script>

<template>
  <section class="card compare-card">
    <div class="card-head compare-head">
      <div>
        <span class="card-title">{{ t('eval.compare.title') }}</span>
        <p class="subtitle">{{ subtitle }}</p>
      </div>
      <div v-if="versions.length" class="version-chips">
        <span v-for="version in versions" :key="version" class="version-chip mono">
          {{ version }}
        </span>
      </div>
    </div>

    <div v-if="props.loading" class="state-row">
      <span class="spinner"></span>
      <span>{{ t('eval.compare.loading') }}</span>
    </div>

    <div v-else-if="props.error" class="state-row error-row">
      <Icon name="alert" :size="14" />
      <span>{{ props.error }}</span>
      <button class="btn sm" type="button" @click="emit('retry')">
        {{ t('common.retry') }}
      </button>
    </div>

    <div v-else-if="!rows.length" class="state-row">
      {{ t('eval.compare.empty') }}
    </div>

    <template v-else>
      <div class="table-wrap">
        <table class="data-table compare-table">
          <thead>
            <tr>
              <th>{{ t('eval.compare.metric') }}</th>
              <th v-for="version in versions" :key="version" class="num-col">{{ version }}</th>
              <th class="num-col">{{ t('eval.compare.delta') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in rows" :key="row.metric.key">
              <td class="metric-cell">
                <span class="metric-name">{{ metricLabel(row.metric.key) }}</span>
                <span
                  v-if="metricNote(row.metric.key)"
                  class="tip-wrap info-dot"
                  tabindex="0"
                  :data-tip="metricNote(row.metric.key)"
                  :aria-label="metricNote(row.metric.key)"
                >
                  <Icon name="info" :size="11" />
                </span>
              </td>
              <td
                v-for="(value, index) in row.values"
                :key="index"
                class="num-cell mono"
                :class="{ base: index === 0, head: index === row.values.length - 1 }"
              >
                {{ formatMetric(row.metric.key, value) }}
              </td>
              <td
                class="num-cell delta-cell mono"
                :class="deltaState(row.metric.key, row.delta)"
                :title="deltaTitle(row.metric.key, row.delta)"
              >
                {{ formatDelta(row.metric.key, row.delta) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="cmp-cards">
        <article v-for="row in rows" :key="`card-${row.metric.key}`" class="cmp-card">
          <div class="cmp-card-head">
            <span class="metric-name">{{ metricLabel(row.metric.key) }}</span>
            <span
              v-if="metricNote(row.metric.key)"
              class="tip-wrap info-dot"
              tabindex="0"
              :data-tip="metricNote(row.metric.key)"
              :aria-label="metricNote(row.metric.key)"
            >
              <Icon name="info" :size="11" />
            </span>
          </div>
          <div class="cmp-card-values">
            <div v-for="(value, index) in row.values" :key="index" class="cmp-value">
              <span class="cmp-version mono">{{ versions[index] }}</span>
              <span class="cmp-number mono">{{ formatMetric(row.metric.key, value) }}</span>
            </div>
            <div class="cmp-value delta-cell" :class="deltaState(row.metric.key, row.delta)">
              <span class="cmp-version">{{ t('eval.compare.delta') }}</span>
              <span class="cmp-number mono">{{ formatDelta(row.metric.key, row.delta) }}</span>
              <span class="cmp-word">{{ deltaTitle(row.metric.key, row.delta) }}</span>
            </div>
          </div>
        </article>
      </div>
    </template>
  </section>
</template>

<style scoped>
.compare-card {
  margin-bottom: 14px;
  overflow: hidden;
}

.compare-head {
  align-items: flex-start;
}

.subtitle {
  margin-top: 2px;
  color: var(--muted);
  font-size: 11px;
  line-height: 1.5;
}

.version-chips {
  display: flex;
  gap: 4px;
}

.version-chip {
  padding: 1px 7px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--surface-2);
  color: var(--text-2);
  font-size: 10.5px;
}

.state-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 20px 16px;
  color: var(--muted);
  font-size: 12px;
}

.error-row {
  color: var(--danger);
}

.error-row .btn {
  margin-left: auto;
}

.table-wrap {
  overflow-x: auto;
}

.compare-table th,
.compare-table td {
  font-size: 12px;
}

.compare-table .num-col {
  text-align: right;
}

.metric-cell {
  display: flex;
  align-items: center;
  gap: 5px;
  white-space: nowrap;
}

.metric-name {
  font-size: 12px;
  color: var(--text-2);
}

.info-dot {
  color: #a5aec0;
  cursor: help;
}

.num-cell {
  color: var(--text-2);
  font-size: 11.5px;
  text-align: right;
  white-space: nowrap;
}

.num-cell.base {
  color: var(--muted);
}

.num-cell.head {
  color: var(--text);
  font-weight: 600;
}

.delta-cell.better {
  color: var(--success);
  font-weight: 600;
}

.delta-cell.worse {
  color: var(--danger);
  font-weight: 600;
}

.delta-cell.same {
  color: var(--muted);
}

.cmp-cards {
  display: none;
}

@media (max-width: 720px) {
  .table-wrap {
    display: none;
  }

  .cmp-cards {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 10px 12px 12px;
  }

  .cmp-card {
    padding: 9px 10px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--surface-2);
  }

  .cmp-card-head {
    display: flex;
    align-items: center;
    gap: 5px;
    margin-bottom: 6px;
  }

  .cmp-card-values {
    display: flex;
    flex-wrap: wrap;
    gap: 6px 12px;
  }

  .cmp-value {
    display: flex;
    flex-direction: column;
    min-width: 64px;
  }

  .cmp-version {
    font-size: 9.5px;
    color: var(--muted);
    letter-spacing: 0.03em;
  }

  .cmp-number {
    font-size: 12px;
    font-weight: 600;
    color: var(--text);
  }

  .cmp-value.delta-cell .cmp-number {
    color: inherit;
  }

  .cmp-word {
    font-size: 9px;
    color: var(--muted);
  }

  .delta-cell.better .cmp-word {
    color: var(--success);
  }

  .delta-cell.worse .cmp-word {
    color: var(--danger);
  }
}
</style>