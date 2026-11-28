<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import Badge from '@/components/Badge.vue'
import Icon from '@/components/Icon.vue'
import SlaCountdown from './SlaCountdown.vue'
import { useI18n, sentimentLabel, stateLabel } from '@/i18n'
import { ALLOWED_TRANSITIONS, TICKET_STATES } from '@/api/types'
import type { Priority, Sentiment, Ticket, TicketState } from '@/api/types'
import { useToast } from '@/composables/useToast'
import { copyText } from '@/utils/clipboard'
import { formatDateTime } from '@/utils/format'

const props = defineProps<{
  ticket: Ticket
  busy: boolean
  error: string
}>()

const emit = defineEmits<{
  (event: 'close'): void
  (event: 'transition', toState: TicketState, note: string): void
}>()

const { t, locale } = useI18n()
const { push } = useToast()
const note = ref('')
const panel = ref<HTMLElement | null>(null)
let previousOverflow = ''

const allowed = computed<TicketState[]>(() => [...ALLOWED_TRANSITIONS[props.ticket.state]])

const allowedNames = computed(() =>
  allowed.value.length ? allowed.value.map((state) => stateLabel(state)).join(' / ') : '—',
)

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

function isDisabled(state: TicketState): boolean {
  return props.busy || state === props.ticket.state || !allowed.value.includes(state)
}

function tipFor(state: TicketState): string {
  if (state === props.ticket.state) return t('tickets.transition.current')
  if (props.ticket.state === 'closed') return t('tickets.transition.terminal')
  if (!allowed.value.includes(state)) {
    return `${t('tickets.transition.illegal', {
      from: stateLabel(props.ticket.state),
      to: stateLabel(state),
    })}. ${t('tickets.transition.allowedTargets', { targets: allowedNames.value })}`
  }
  return ''
}

function choose(state: TicketState): void {
  if (isDisabled(state)) return
  emit('transition', state, note.value.trim())
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') emit('close')
}

async function copyId(): Promise<void> {
  const ok = await copyText(props.ticket.id)
  push(ok ? t('common.copied') : t('copy.failed'), ok ? 'success' : 'error')
}

watch(
  () => props.ticket.state,
  () => {
    note.value = ''
  },
)

onMounted(() => {
  previousOverflow = document.body.style.overflow
  document.body.style.overflow = 'hidden'
  window.addEventListener('keydown', onKeydown)
  panel.value?.focus()
})

onUnmounted(() => {
  document.body.style.overflow = previousOverflow
  window.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <Teleport to="body">
    <div class="drawer-layer">
      <div class="drawer-overlay" @click="emit('close')"></div>
      <aside
        ref="panel"
        class="drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="ticket-drawer-title"
        tabindex="-1"
      >
        <header class="drawer-head">
          <div class="head-main">
            <span id="ticket-drawer-title" class="head-label">{{ t('tickets.detail.title') }}</span>
            <div class="head-id-line">
              <span class="mono ticket-id">{{ ticket.id }}</span>
              <Badge :tone="stateTone(ticket.state)" dot>{{ stateLabel(ticket.state) }}</Badge>
            </div>
          </div>
          <div class="head-actions">
            <button
              class="btn icon ghost"
              type="button"
              :aria-label="t('tickets.copyId')"
              :title="t('tickets.copyId')"
              @click="copyId"
            >
              <Icon name="copy" :size="14" />
            </button>
            <button
              class="btn icon ghost"
              type="button"
              :aria-label="t('common.close')"
              :title="t('common.close')"
              @click="emit('close')"
            >
              <Icon name="close" :size="16" />
            </button>
          </div>
        </header>

        <div class="drawer-body">
          <section class="detail-section">
            <h3 class="section-title">{{ t('tickets.detail.summary') }}</h3>
            <p class="summary-text">{{ ticket.summary || '—' }}</p>
          </section>

          <section class="detail-section">
            <h3 class="section-title">{{ t('tickets.detail.title') }}</h3>
            <dl class="meta-grid">
              <div class="detail-cell">
                <dt>{{ t('tickets.detail.priority') }}</dt>
                <dd>
                  <Badge :tone="priorityTone(ticket.priority)" mono>{{ ticket.priority }}</Badge>
                </dd>
              </div>
              <div class="detail-cell">
                <dt>{{ t('tickets.detail.sentiment') }}</dt>
                <dd>
                  <span class="sentiment" :class="sentimentTone(ticket.sentiment)">
                    {{ sentimentLabel(ticket.sentiment) }}
                  </span>
                </dd>
              </div>
              <div class="detail-cell">
                <dt>{{ t('tickets.detail.assignee') }}</dt>
                <dd>{{ ticket.assignee || t('tickets.unassigned') }}</dd>
              </div>
              <div class="detail-cell">
                <dt>{{ t('tickets.detail.intent') }}</dt>
                <dd class="mono">{{ ticket.intent }}</dd>
              </div>
              <div class="detail-cell">
                <dt>{{ t('tickets.detail.session') }}</dt>
                <dd class="mono ellipsis" :title="ticket.session_id">{{ ticket.session_id }}</dd>
              </div>
              <div class="detail-cell">
                <dt>{{ t('tickets.detail.order') }}</dt>
                <dd class="mono ellipsis" :title="ticket.order_id || ''">
                  {{ ticket.order_id || '—' }}
                </dd>
              </div>
              <div class="detail-cell">
                <dt>{{ t('tickets.detail.created') }}</dt>
                <dd>{{ formatDateTime(ticket.created_at, locale) }}</dd>
              </div>
              <div class="detail-cell">
                <dt>{{ t('tickets.detail.updated') }}</dt>
                <dd>{{ formatDateTime(ticket.updated_at, locale) }}</dd>
              </div>
              <div class="detail-cell span-2">
                <dt>{{ t('tickets.detail.slaDue') }}</dt>
                <dd class="sla-cell">
                  <SlaCountdown :ticket="ticket" />
                  <span class="sla-due">{{ formatDateTime(ticket.sla_due_at, locale) }}</span>
                </dd>
              </div>
            </dl>
          </section>

          <section class="detail-section">
            <h3 class="section-title">{{ t('tickets.detail.citations') }}</h3>
            <div v-if="ticket.citations.length" class="doc-chips">
              <span v-for="doc in ticket.citations" :key="doc" class="doc-chip mono">{{ doc }}</span>
            </div>
            <p v-else class="empty-line">{{ t('tickets.detail.noCitations') }}</p>
          </section>

          <section class="detail-section flow-section">
            <div class="section-head">
              <h3 class="section-title">{{ t('tickets.transition.title') }}</h3>
              <span class="section-hint">{{ t('tickets.transition.allowed') }}</span>
            </div>

            <div class="flow-grid">
              <span
                v-for="state in TICKET_STATES"
                :key="state"
                class="tip-wrap"
                :data-tip="tipFor(state)"
              >
                <button
                  class="btn sm flow-btn"
                  type="button"
                  :class="{
                    current: state === ticket.state,
                    allowed: state !== ticket.state && allowed.includes(state),
                  }"
                  :disabled="isDisabled(state)"
                  @click="choose(state)"
                >
                  {{ stateLabel(state) }}
                </button>
              </span>
            </div>

            <p class="allowed-line">
              {{ t('tickets.transition.allowedTargets', { targets: allowedNames }) }}
            </p>

            <label class="label note-label" for="transition-note">
              {{ t('tickets.transition.note') }}
            </label>
            <textarea
              id="transition-note"
              v-model="note"
              class="textarea"
              rows="2"
              maxlength="500"
              :placeholder="t('tickets.transition.notePlaceholder')"
              :disabled="busy"
            ></textarea>

            <p v-if="error" class="error-line">
              <Icon name="alert" :size="14" />
              <span>{{ error }}</span>
            </p>
            <p v-if="busy" class="busy-line">
              <span class="spinner"></span>{{ t('tickets.transition.busy') }}
            </p>
          </section>
        </div>
      </aside>
    </div>
  </Teleport>
</template>

<style scoped>
.drawer-layer {
  position: fixed;
  inset: 0;
  z-index: 120;
}

.drawer-overlay {
  position: absolute;
  inset: 0;
  background: rgba(18, 25, 40, 0.34);
}

.drawer {
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  width: min(480px, 100vw);
  display: flex;
  flex-direction: column;
  background: var(--surface);
  border-left: 1px solid var(--border);
  box-shadow: var(--shadow-lg);
  animation: drawer-in 0.16s ease-out;
}

.drawer:focus {
  outline: none;
}

@keyframes drawer-in {
  from {
    transform: translateX(16px);
    opacity: 0.6;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

.drawer-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px 12px;
  border-bottom: 1px solid var(--border);
}

.head-label {
  display: block;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--muted);
}

.head-id-line {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 3px;
}

.ticket-id {
  font-size: 15px;
  font-weight: 600;
  color: var(--text);
}

.head-actions {
  display: flex;
  gap: 2px;
  color: var(--muted);
}

.drawer-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 4px 16px 28px;
}

.detail-section {
  padding: 14px 0;
  border-bottom: 1px dashed var(--border);
}

.detail-section:last-child {
  border-bottom: 0;
}

.section-title {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--muted);
}

.section-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}

.section-hint {
  font-size: 10.5px;
  color: #98a2b3;
}

.summary-text {
  margin-top: 6px;
  font-size: 13px;
  line-height: 1.65;
  color: var(--text);
  overflow-wrap: anywhere;
}

.meta-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 11px 14px;
  margin: 11px 0 0;
}

.detail-cell {
  min-width: 0;
}

.detail-cell dt {
  margin-bottom: 2px;
  font-size: 10.5px;
  color: var(--muted);
}

.detail-cell dd {
  margin: 0;
  font-size: 12px;
  color: var(--text-2);
  overflow-wrap: anywhere;
}

.span-2 {
  grid-column: 1 / -1;
}

.sentiment.success {
  color: var(--success);
}

.sentiment.danger {
  color: var(--danger);
}

.ellipsis {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sla-cell {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}

.sla-due {
  font-size: 11.5px;
  color: var(--muted);
}

.doc-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 7px;
}

.doc-chip {
  padding: 2px 7px;
  border: 1px solid var(--border);
  border-radius: 4px;
  background: var(--surface-2);
  color: var(--text-2);
  font-size: 10.5px;
  overflow-wrap: anywhere;
}

.empty-line {
  margin-top: 6px;
  font-size: 12px;
  color: var(--muted);
}

.flow-section {
  padding-bottom: 8px;
}

.flow-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 9px;
}

.flow-btn {
  min-width: 92px;
  color: var(--text-2);
  background: var(--surface-2);
}

.flow-btn.allowed {
  border-color: var(--primary-border);
  color: var(--primary);
  background: var(--primary-soft);
}

.flow-btn.allowed:hover:not(:disabled) {
  border-color: var(--primary);
  background: #dfe6fb;
}

.flow-btn.current {
  border-color: var(--border-strong);
  background: var(--surface-3);
  color: var(--text);
  font-weight: 600;
}

.flow-btn:disabled {
  opacity: 0.55;
}

.allowed-line {
  margin-top: 7px;
  font-size: 10.5px;
  color: var(--muted);
  line-height: 1.5;
}

.note-label {
  margin-top: 12px;
}

.error-line {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-top: 9px;
  color: var(--danger);
  font-size: 12px;
}

.error-line svg {
  flex: none;
  margin-top: 2px;
}

.busy-line {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-top: 9px;
  font-size: 11.5px;
  color: var(--muted);
}

@media (max-width: 560px) {
  .drawer {
    width: 100vw;
    border-left: 0;
  }

  .drawer-head {
    padding: 12px 12px 10px;
  }

  .drawer-body {
    padding: 2px 12px 24px;
  }

  .flow-btn {
    flex: 1 1 calc(33% - 6px);
    min-width: 84px;
  }
}
</style>