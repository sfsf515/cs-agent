<script setup lang="ts">
import { computed } from 'vue'
import { useNow } from '@/composables/useNow'
import { SLA_HOURS } from '@/api/types'
import type { Ticket } from '@/api/types'
import { useI18n } from '@/i18n'
import { formatDateTime, formatSpan } from '@/utils/format'

const props = withDefaults(
  defineProps<{
    ticket: Ticket
    showBar?: boolean
  }>(),
  { showBar: true },
)

const { t, locale } = useI18n()
const now = useNow()

const HOUR = 3_600_000

const done = computed(
  () => props.ticket.state === 'resolved' || props.ticket.state === 'closed',
)

const dueMs = computed<number | null>(() => {
  if (props.ticket.sla_due_at) {
    const parsed = Date.parse(props.ticket.sla_due_at)
    if (!Number.isNaN(parsed)) return parsed
  }
  if (props.ticket.created_at) {
    const parsed = Date.parse(props.ticket.created_at)
    if (!Number.isNaN(parsed)) {
      return parsed + SLA_HOURS[props.ticket.priority] * HOUR
    }
  }
  return null
})

const remaining = computed<number | null>(() =>
  dueMs.value === null ? null : dueMs.value - now.value,
)

const overdue = computed(() => remaining.value !== null && remaining.value < 0)

const tone = computed(() => {
  if (done.value) return 'done'
  if (overdue.value) return 'danger'
  if (remaining.value !== null && dueMs.value !== null) {
    const total = SLA_HOURS[props.ticket.priority] * HOUR
    const ratio = total > 0 ? remaining.value / total : 0
    if (ratio < 0.25) return 'warning'
  }
  return 'ok'
})

const ratio = computed(() => {
  const total = SLA_HOURS[props.ticket.priority] * HOUR
  if (remaining.value === null || total <= 0) return 0
  return Math.min(1, Math.max(0, remaining.value / total))
})

const label = computed(() => {
  if (done.value) return t('tickets.sla.done')
  if (remaining.value === null) return '—'
  const span = formatSpan(remaining.value, locale.value)
  return overdue.value
    ? t('tickets.sla.overdue', { time: span })
    : t('tickets.sla.remaining', { time: span })
})

const hint = computed(() => {
  const base = t('tickets.sla.calc', {
    priority: props.ticket.priority,
    hours: SLA_HOURS[props.ticket.priority],
  })
  return dueMs.value === null
    ? base
    : `${base} · ${formatDateTime(new Date(dueMs.value).toISOString(), locale.value)}`
})
</script>

<template>
  <div class="sla" :class="tone" :title="hint">
    <span class="sla-label">{{ label }}</span>
    <span v-if="showBar && !done" class="sla-track" aria-hidden="true">
      <span class="sla-fill" :style="{ width: `${Math.round(ratio * 100)}%` }"></span>
    </span>
  </div>
</template>

<style scoped>
.sla {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 92px;
}

.sla-label {
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 500;
  color: var(--text-2);
  white-space: nowrap;
}

.sla.danger .sla-label {
  color: var(--danger);
  font-weight: 600;
}

.sla.warning .sla-label {
  color: var(--warning);
}

.sla.done .sla-label {
  color: var(--muted);
  font-weight: 400;
}

.sla-track {
  width: 100%;
  height: 3px;
  border-radius: 2px;
  background: var(--surface-3);
  overflow: hidden;
}

.sla-fill {
  display: block;
  height: 100%;
  border-radius: 2px;
  background: var(--info);
}

.sla.warning .sla-fill {
  background: var(--warning);
}

.sla.danger .sla-fill {
  background: var(--danger);
}
</style>