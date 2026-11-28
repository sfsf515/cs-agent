<script setup lang="ts">
import { computed, ref } from 'vue'
import Badge from '@/components/Badge.vue'
import SlaCountdown from './SlaCountdown.vue'
import { useI18n, sentimentLabel, stateLabel } from '@/i18n'
import type { Priority, Sentiment, Ticket, TicketState } from '@/api/types'
import { formatRelative, formatShortDateTime } from '@/utils/format'

const props = defineProps<{
  tickets: Ticket[]
  loading: boolean
}>()

const emit = defineEmits<{ (event: 'open', ticket: Ticket): void }>()
const { t, locale } = useI18n()

function stateTone(state: TicketState): 'primary' | 'info' | 'warning' | 'success' | 'neutral' {
  if (state === 'new') return 'primary'
  if (state === 'triaged') return 'info'
  if (state === 'in_progress') return 'warning'
  if (state === 'resolved') return 'success'
  return 'neutral'
}

function priorityTone(priority: Priority): 'danger' | 'warning' | 'info' | 'neutral' {
  if (priority === 'P0') return 'danger'
  if (priority === 'P1') return 'warning'
  if (priority === 'P2') return 'info'
  return 'neutral'
}

function sentimentTone(sentiment: Sentiment): 'success' | 'neutral' | 'danger' {
  if (sentiment === 'positive') return 'success'
  if (sentiment === 'negative') return 'danger'
  return 'neutral'
}

const showSkeleton = computed(() => props.loading && props.tickets.length === 0)
const skeletonRows = ref([0, 1, 2, 3, 4])
</script>

<template>
  <div class="table-wrap">
    <table class="data-table">
      <thead>
        <tr>
          <th>{{ t('tickets.col.id') }}</th>
          <th>{{ t('tickets.col.state') }}</th>
          <th>{{ t('tickets.col.priority') }}</th>
          <th>{{ t('tickets.col.sentiment') }}</th>
          <th>{{ t('tickets.col.intent') }}</th>
          <th>{{ t('tickets.col.assignee') }}</th>
          <th>{{ t('tickets.col.sla') }}</th>
          <th>{{ t('tickets.col.created') }}</th>
        </tr>
      </thead>
      <tbody v-if="showSkeleton">
        <tr v-for="row in skeletonRows" :key="row" class="skeleton-row">
          <td colspan="8">
            <span class="skeleton-line" :style="{ width: `${56 + row * 7}%` }"></span>
          </td>
        </tr>
      </tbody>
      <tbody v-else>
        <tr
          v-for="ticket in props.tickets"
          :key="ticket.id"
          class="ticket-row"
          tabindex="0"
          @click="emit('open', ticket)"
          @keydown.enter.prevent="emit('open', ticket)"
          @keydown.space.prevent="emit('open', ticket)"
        >
          <td class="ticket-cell">
            <button class="id-button mono" type="button" @click.stop="emit('open', ticket)">
              {{ ticket.id }}
            </button>
            <p class="ticket-summary" :title="ticket.summary">{{ ticket.summary }}</p>
          </td>
          <td>
            <Badge :tone="stateTone(ticket.state)" dot>{{ stateLabel(ticket.state) }}</Badge>
          </td>
          <td>
            <Badge :tone="priorityTone(ticket.priority)" mono>{{ ticket.priority }}</Badge>
          </td>
          <td>
            <span class="sentiment" :class="sentimentTone(ticket.sentiment)">
              {{ sentimentLabel(ticket.sentiment) }}
            </span>
          </td>
          <td class="mono intent-cell">{{ ticket.intent }}</td>
          <td>
            <span v-if="ticket.assignee" class="assignee">{{ ticket.assignee }}</span>
            <span v-else class="unassigned">{{ t('tickets.unassigned') }}</span>
          </td>
          <td>
            <SlaCountdown :ticket="ticket" />
          </td>
          <td class="created-cell">
            <span :title="formatShortDateTime(ticket.created_at, locale)">
              {{ formatRelative(ticket.created_at, locale) }}
            </span>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.table-wrap {
  width: 100%;
  overflow-x: hidden;
}

.data-table {
  min-width: 0;
}

.ticket-row {
  cursor: pointer;
  transition: background-color 0.1s ease;
}

.ticket-row:hover {
  background: #fbfcfe;
}

.ticket-row:focus-visible {
  outline: 2px solid rgba(43, 74, 203, 0.35);
  outline-offset: -2px;
}

.ticket-cell {
  min-width: 180px;
  max-width: 320px;
}

.id-button {
  display: inline-block;
  max-width: 100%;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--primary);
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 600;
  text-align: left;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.id-button:hover {
  text-decoration: underline;
}

.ticket-summary {
  margin-top: 1px;
  overflow: hidden;
  color: var(--muted);
  font-size: 11.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sentiment {
  font-size: 12px;
}

.sentiment.success {
  color: var(--success);
}

.sentiment.danger {
  color: var(--danger);
}

.sentiment.neutral {
  color: var(--text-2);
}

.intent-cell {
  max-width: 150px;
  overflow: hidden;
  color: var(--text-2);
  font-size: 11px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.assignee {
  font-size: 12px;
  color: var(--text-2);
}

.unassigned {
  font-size: 11.5px;
  color: var(--muted);
}

.created-cell {
  color: var(--muted);
  font-size: 11.5px;
  white-space: nowrap;
}

.skeleton-row td {
  padding: 12px;
}

.skeleton-line {
  display: block;
  height: 10px;
  border-radius: 4px;
  background: linear-gradient(90deg, var(--surface-3), #f6f8fb, var(--surface-3));
  background-size: 200% 100%;
  animation: shimmer 1.2s linear infinite;
}

@keyframes shimmer {
  to {
    background-position: -200% 0;
  }
}
</style>