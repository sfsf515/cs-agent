<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import Icon from '@/components/Icon.vue'
import CitationList from './CitationList.vue'
import ToolCallList from './ToolCallList.vue'
import type { ChatTurn } from './types'
import { useI18n } from '@/i18n'
import { useToast } from '@/composables/useToast'
import { copyText } from '@/utils/clipboard'
import { formatDurationMs, formatShortDateTime } from '@/utils/format'

const props = defineProps<{ turn: ChatTurn }>()
defineEmits<{ (event: 'review-approval'): void }>()

const { t, locale } = useI18n()
const { push } = useToast()

const isAssistant = computed(() => props.turn.role === 'assistant')
const response = computed(() => props.turn.response)
const roleLabel = computed(() =>
  isAssistant.value ? t('chat.role.agent') : t('chat.role.user'),
)
const timeLabel = computed(() =>
  formatShortDateTime(new Date(props.turn.createdAt).toISOString(), locale.value),
)

const approvalTone = computed(() => {
  const status = props.turn.approval?.status
  if (status === 'approved') return 'success'
  if (status === 'rejected') return 'danger'
  return 'warning'
})

const approvalIcon = computed(() => {
  const status = props.turn.approval?.status
  if (status === 'approved') return 'check' as const
  if (status === 'rejected') return 'close' as const
  return 'clock' as const
})

const approvalLabel = computed(() => {
  const status = props.turn.approval?.status
  if (status === 'approved') return t('chat.approval.approved')
  if (status === 'rejected') return t('chat.approval.rejected')
  return t('chat.approval.pending')
})

async function copyReply(): Promise<void> {
  const ok = await copyText(props.turn.text)
  push(ok ? t('common.copied') : t('copy.failed'), ok ? 'success' : 'error')
}

async function copyTicket(): Promise<void> {
  if (!response.value?.ticket_id) return
  const ok = await copyText(response.value.ticket_id)
  push(ok ? t('common.copied') : t('copy.failed'), ok ? 'success' : 'error')
}
</script>

<template>
  <article class="msg" :class="turn.role">
    <div class="avatar" :class="turn.role" aria-hidden="true">
      <Icon v-if="!isAssistant" name="user" :size="14" />
      <span v-else class="avatar-mark">CS</span>
    </div>

    <div class="msg-main">
      <div class="meta">
        <span class="role">{{ roleLabel }}</span>
        <span class="time">{{ timeLabel }}</span>
        <template v-if="response">
          <span class="meta-sep" aria-hidden="true"></span>
          <span class="intent mono" :title="t('chat.intent')">{{ response.intent }}</span>
          <span class="chip mono" :title="t('chat.promptVersion')">
            {{ response.prompt_version }}
          </span>
          <span class="chip latency">
            <Icon name="clock" :size="11" />{{ formatDurationMs(response.latency_ms) }}
          </span>
        </template>
        <button
          v-if="isAssistant"
          class="btn icon ghost sm copy-btn"
          type="button"
          :aria-label="t('chat.copyReply')"
          :title="t('chat.copyReply')"
          @click="copyReply"
        >
          <Icon name="copy" :size="13" />
        </button>
      </div>

      <div v-if="!isAssistant" class="bubble user-bubble">
        <p class="text">{{ turn.text }}</p>
      </div>

      <template v-else>
        <div
          class="bubble assistant-bubble"
          :class="{ 'clarify-bubble': response?.needs_clarification }"
        >
          <div v-if="response?.needs_clarification" class="clarify-band">
            <Icon name="info" :size="15" />
            <div class="clarify-copy">
              <strong>{{ t('chat.clarify.title') }}</strong>
              <p>{{ t('chat.clarify.note') }}</p>
            </div>
          </div>
          <p class="text">{{ turn.text }}</p>
        </div>

        <div v-if="turn.approval" class="approval-state" :class="approvalTone">
          <Icon :name="approvalIcon" :size="14" />
          <span class="as-label">{{ approvalLabel }}</span>
          <span v-if="turn.approval.note" class="as-note">
            {{ turn.approval.note }}
          </span>
          <button
            v-if="turn.approval.status === 'pending'"
            class="btn sm"
            type="button"
            @click="$emit('review-approval')"
          >
            {{ t('chat.approval.open') }}
          </button>
        </div>

        <div v-if="response?.handoff" class="handoff-card">
          <div class="handoff-head">
            <span class="handoff-icon"><Icon name="user" :size="15" /></span>
            <strong>{{ t('chat.handoff.title') }}</strong>
          </div>
          <div class="handoff-grid">
            <span class="k">{{ t('chat.handoff.ticket') }}</span>
            <span class="v ticket-value">
              <RouterLink
                v-if="response.ticket_id"
                class="mono ticket-link"
                :to="{ path: '/tickets', query: { ticket: response.ticket_id } }"
              >
                {{ response.ticket_id }}
              </RouterLink>
              <span v-else>—</span>
              <button
                v-if="response.ticket_id"
                class="btn icon ghost sm"
                type="button"
                :aria-label="t('tickets.copyId')"
                @click="copyTicket"
              >
                <Icon name="copy" :size="12" />
              </button>
            </span>
            <span class="k">{{ t('chat.handoff.reason') }}</span>
            <span class="v">{{ response.handoff_reason || '—' }}</span>
          </div>
        </div>

        <CitationList v-if="response" :citations="response.citations" />
        <ToolCallList v-if="response && response.tool_calls.length" :calls="response.tool_calls" />
      </template>
    </div>
  </article>
</template>

<style scoped>
.msg {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.avatar {
  flex: none;
  width: 28px;
  height: 28px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--muted);
  margin-top: 2px;
}

.avatar.assistant {
  border-radius: 7px;
  border-color: var(--primary);
  background: var(--primary);
}

.avatar-mark {
  color: #ffffff;
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.msg-main {
  min-width: 0;
  max-width: min(780px, calc(100% - 40px));
}

.msg.user {
  flex-direction: row-reverse;
}

.msg.user .msg-main {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  max-width: min(560px, calc(100% - 40px));
}

.meta {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 5px;
  min-height: 22px;
  font-size: 11px;
  color: var(--muted);
}

.role {
  font-weight: 600;
  color: var(--text-2);
}

.time {
  font-family: var(--font-mono);
  font-size: 10px;
  color: #98a2b3;
}

.meta-sep {
  width: 1px;
  height: 11px;
  background: var(--border-strong);
  margin: 0 1px;
}

.intent {
  padding: 1px 6px;
  border-radius: 4px;
  border: 1px solid var(--primary-border);
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 10px;
  font-weight: 500;
  line-height: 1.55;
}

.chip {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 1px 6px;
  border-radius: 4px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--muted);
  font-size: 10px;
  line-height: 1.55;
}

.chip.latency {
  font-family: var(--font-mono);
}

.copy-btn {
  margin-left: auto;
  color: var(--muted);
  opacity: 0.65;
}

.copy-btn:hover {
  opacity: 1;
}

.bubble {
  padding: 10px 12px;
  border-radius: 9px;
  border: 1px solid var(--border);
  background: var(--surface);
  box-shadow: var(--shadow-sm);
}

.msg.user .bubble {
  border-radius: 9px 4px 9px 9px;
}

.user-bubble {
  background: var(--primary-soft);
  border-color: var(--primary-border);
}

.assistant-bubble {
  border-radius: 4px 9px 9px 9px;
}

.clarify-bubble {
  border-color: var(--warning-border);
  background: var(--warning-soft);
  box-shadow: inset 3px 0 0 var(--warning);
}

.text {
  font-size: 13.5px;
  line-height: 1.65;
  color: var(--text);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.clarify-band {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  margin-bottom: 8px;
  padding-bottom: 7px;
  border-bottom: 1px dashed var(--warning-border);
  color: var(--warning);
}

.clarify-band > svg {
  flex: none;
  margin-top: 2px;
}

.clarify-copy strong {
  display: block;
  font-size: 11.5px;
}

.clarify-copy p {
  font-size: 10.5px;
  color: #7a5a12;
  line-height: 1.45;
}

.approval-state {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
  margin-top: 8px;
  padding: 5px 9px;
  border-radius: 5px;
  border: 1px solid var(--tone-bd, var(--border));
  background: var(--tone-bg, var(--surface-2));
  color: var(--tone-fg, var(--text-2));
  font-size: 11.5px;
}

.approval-state > svg {
  flex: none;
}

.as-label {
  font-weight: 600;
}

.as-note {
  max-width: 100%;
  color: var(--text-2);
  overflow-wrap: anywhere;
}

.approval-state .btn {
  margin-left: auto;
}

.handoff-card {
  margin-top: 8px;
  padding: 9px 11px;
  border: 1px solid var(--info-border);
  border-left: 3px solid var(--info);
  border-radius: 0 6px 6px 0;
  background: var(--info-soft);
}

.handoff-head {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 5px;
  color: var(--info);
  font-size: 12px;
}

.handoff-icon {
  display: inline-flex;
}

.handoff-grid {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 3px 9px;
  font-size: 11.5px;
}

.handoff-grid .k {
  color: #4b7ba3;
}

.handoff-grid .v {
  color: var(--text-2);
  overflow-wrap: anywhere;
}

.ticket-value {
  display: flex;
  align-items: center;
  gap: 4px;
}

.ticket-link {
  color: var(--info);
  font-size: 11.5px;
  font-weight: 600;
  text-decoration: underline;
  text-underline-offset: 2px;
}

.handoff-grid .btn {
  color: #4b7ba3;
}

@media (max-width: 560px) {
  .avatar {
    display: none;
  }

  .msg-main,
  .msg.user .msg-main {
    max-width: 100%;
    width: 100%;
  }

  .meta {
    font-size: 10.5px;
  }

  .text {
    font-size: 13.5px;
  }
}
</style>