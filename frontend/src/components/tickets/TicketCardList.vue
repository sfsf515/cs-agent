<script setup lang="ts">
import Badge from '@/components/Badge.vue'
import Icon from '@/components/Icon.vue'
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
</script>

<template>
  <div v-if="props.loading && !props.tickets.length" class="card-list">
    <div v-for="index in [0, 1, 2]" :key="index" class="ticket-card skeleton">
      <span class="skeleton-line" :style="{ width: `${50 + index * 12}%` }"></span>
      <span class="skeleton-line short" :style="{ width: `${74 - index * 8}%` }"></span>
      <span class="skeleton-line tiny"></span>
    </div>
  </div>

  <ul v-else class="card-list">
    <li v-for="ticket in props.tickets" :key="ticket.id">
      <article
        class="ticket-card"
        role="button"
        tabindex="0"
        :aria-label="`${ticket.id} · ${stateLabel(ticket.state)}`"
        @click="emit('open', ticket)"
        @keydown.enter.prevent="emit('open', ticket)"
        @keydown.space.prevent="emit('open', ticket)"
      >
        <div class="card-top">
          <span class="ticket-id mono">{{ ticket.id }}</span>
          <span class="card-flags">
            <Badge :tone="priorityTone(ticket.priority)" mono>{{ ticket.priority }}</Badge>
            <Badge :tone="stateTone(ticket.state)" dot>{{ stateLabel(ticket.state) }}</Badge>
          </span>
        </div>

        <p class="card-summary">{{ ticket.summary }}</p>

        <div class="card-meta">
          <div class="meta-item">
            <span class="k">{{ t('tickets.col.sentiment') }}</span>
            <span class="v" :class="`tone-text-${sentimentTone(ticket.sentiment)}`">
              {{ sentimentLabel(ticket.sentiment) }}
            </span>
          </div>
          <div class="meta-item">
            <span class="k">{{ t('tickets.col.assignee') }}</span>
            <span v-if="ticket.assignee" class="v">{{ ticket.assignee }}</span>
            <span v-else class="v muted">{{ t('tickets.unassigned') }}</span>
          </div>
          <div class="meta-item">
            <span class="k">{{ t('tickets.col.sla') }}</span>
            <SlaCountdown :ticket="ticket" />
          </div>
          <div class="meta-item">
            <span class="k">{{ t('tickets.col.created') }}</span>
            <span class="v muted" :title="formatShortDateTime(ticket.created_at, locale)">
              {{ formatRelative(ticket.created_at, locale) }}
            </span>
          </div>
        </div>

        <div class="card-footer">
          <span class="intent mono">{{ ticket.intent }}</span>
          <Icon name="chevron-right" :size="14" />
        </div>
      </article>
    </li>
  </ul>
</template>

<style scoped>
.card-list {
  display: flex;
  flex-direction: column;
  gap: 9px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.ticket-card {
  padding: 11px 12px;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: var(--surface);
}

article.ticket-card {
  cursor: pointer;
  transition: border-color 0.12s ease, box-shadow 0.12s ease;
}

article.ticket-card:hover {
  border-color: var(--border-strong);
  box-shadow: var(--shadow-sm);
}

article.ticket-card:focus-visible {
  outline: 2px solid rgba(43, 74, 203, 0.35);
  outline-offset: 1px;
}

.card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}

.ticket-id {
  font-size: 12px;
  font-weight: 600;
  color: var(--primary);
}

.card-flags {
  display: flex;
  align-items: center;
  gap: 5px;
}

.card-summary {
  margin-top: 4px;
  color: var(--text-2);
  font-size: 12.5px;
  line-height: 1.5;
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.card-meta {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px 12px;
  margin-top: 9px;
  padding-top: 8px;
  border-top: 1px dashed var(--border);
}

.meta-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.meta-item .k {
  color: var(--muted);
  font-size: 10px;
  letter-spacing: 0.03em;
  text-transform: uppercase;
}

.meta-item .v {
  font-size: 11.5px;
  color: var(--text-2);
  overflow-wrap: anywhere;
}

.tone-text-success {
  color: var(--success);
}

.tone-text-danger {
  color: var(--danger);
}

.card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: 8px;
  color: var(--muted);
}

.intent {
  font-size: 10.5px;
  color: var(--muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ticket-card.skeleton {
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.skeleton-line {
  display: block;
  height: 10px;
  border-radius: 4px;
  background: linear-gradient(90deg, var(--surface-3), #f6f8fb, var(--surface-3));
  background-size: 200% 100%;
  animation: shimmer 1.2s linear infinite;
}

.skeleton-line.short {
  height: 8px;
}

.skeleton-line.tiny {
  width: 38%;
  height: 8px;
}

@keyframes shimmer {
  to {
    background-position: -200% 0;
  }
}
</style>