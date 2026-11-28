<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import Icon from '@/components/Icon.vue'
import { useI18n } from '@/i18n'
import type { PendingApproval } from '@/api/types'

const props = defineProps<{
  approval: PendingApproval
  busy: boolean
  error: string
}>()

const emit = defineEmits<{
  (event: 'decide', approved: boolean, note: string): void
  (event: 'close'): void
}>()

const { t } = useI18n()
const note = ref('')
const dialog = ref<HTMLElement | null>(null)
let previousOverflow = ''

function decide(approved: boolean): void {
  if (props.busy) return
  emit('decide', approved, note.value.trim())
}

function close(): void {
  if (props.busy) return
  emit('close')
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    event.preventDefault()
    close()
  }
}

onMounted(() => {
  previousOverflow = document.body.style.overflow
  document.body.style.overflow = 'hidden'
  window.addEventListener('keydown', onKeydown)
  dialog.value?.focus()
})

onUnmounted(() => {
  document.body.style.overflow = previousOverflow
  window.removeEventListener('keydown', onKeydown)
})

function formatArgs(args: Record<string, unknown>): string {
  try {
    return JSON.stringify(args, null, 2)
  } catch {
    return String(args)
  }
}
</script>

<template>
  <Teleport to="body">
    <div class="modal-layer">
      <div class="modal-overlay" @click="close"></div>
      <div
        ref="dialog"
        class="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="approval-title"
        aria-describedby="approval-desc"
        tabindex="-1"
      >
        <header class="modal-head">
          <div class="head-group">
            <span class="warn-icon" aria-hidden="true">
              <Icon name="alert" :size="18" />
            </span>
            <div>
              <h2 id="approval-title">{{ t('chat.approval.title') }}</h2>
              <p id="approval-desc">{{ t('chat.approval.desc') }}</p>
            </div>
          </div>
          <button
            class="btn icon ghost close-btn"
            type="button"
            :aria-label="t('common.close')"
            :disabled="busy"
            @click="close"
          >
            <Icon name="close" :size="15" />
          </button>
        </header>

        <div class="modal-body">
          <div class="meta-grid">
            <div class="meta-cell">
              <span class="k">{{ t('chat.approval.tool') }}</span>
              <span class="mono strong">{{ approval.tool_name }}</span>
            </div>
            <div class="meta-cell">
              <span class="k">{{ t('chat.sessionId') }}</span>
              <span class="mono">{{ approval.session_id }}</span>
            </div>
          </div>

          <div class="args-block">
            <div class="k">{{ t('chat.approval.args') }}</div>
            <pre class="args-pre">{{ formatArgs(approval.arguments) }}</pre>
          </div>

          <p v-if="approval.reason" class="reason">{{ approval.reason }}</p>

          <label class="label note-label" for="approval-note">{{ t('chat.approval.note') }}</label>
          <textarea
            id="approval-note"
            v-model="note"
            class="textarea note-input"
            rows="2"
            maxlength="500"
            :placeholder="t('chat.approval.notePlaceholder')"
            :disabled="busy"
          ></textarea>

          <p v-if="error" class="error-line">
            <Icon name="alert" :size="14" />
            <span>{{ error }}</span>
          </p>
        </div>

        <footer class="modal-foot">
          <button class="btn ghost" type="button" :disabled="busy" @click="close">
            {{ t('chat.approval.dismiss') }}
          </button>
          <div class="foot-actions">
            <button class="btn danger" type="button" :disabled="busy" @click="decide(false)">
              {{ t('chat.approval.reject') }}
            </button>
            <button class="btn primary" type="button" :disabled="busy" @click="decide(true)">
              <span v-if="busy" class="spinner light"></span>
              <Icon v-else name="check" :size="14" />
              {{ busy ? t('chat.approval.approving') : t('chat.approval.approve') }}
            </button>
          </div>
        </footer>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.modal-layer {
  position: fixed;
  inset: 0;
  z-index: 140;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
}

.modal-overlay {
  position: absolute;
  inset: 0;
  background: rgba(18, 25, 40, 0.42);
}

.modal {
  position: relative;
  z-index: 1;
  width: min(520px, 100%);
  max-height: calc(100vh - 40px);
  display: flex;
  flex-direction: column;
  border-radius: var(--radius-lg);
  background: var(--surface);
  box-shadow: var(--shadow-lg);
  overflow: hidden;
}

.modal:focus {
  outline: none;
}

.modal-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 16px 18px 13px;
  border-bottom: 1px solid var(--border);
}

.head-group {
  display: flex;
  gap: 11px;
  min-width: 0;
}

.warn-icon {
  flex: none;
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 8px;
  background: var(--warning-soft);
  color: var(--warning);
  border: 1px solid var(--warning-border);
}

.modal-head h2 {
  font-size: 15px;
  line-height: 1.35;
}

.modal-head p {
  margin-top: 2px;
  font-size: 12px;
  color: var(--muted);
}

.close-btn {
  flex: none;
  color: var(--muted);
}

.modal-body {
  padding: 14px 18px 16px;
  overflow-y: auto;
}

.meta-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr);
  gap: 10px;
}

.meta-cell {
  min-width: 0;
  padding: 7px 9px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--surface-2);
}

.meta-cell .k {
  display: block;
  margin-bottom: 2px;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--muted);
}

.meta-cell .mono {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.strong {
  font-weight: 600;
  color: var(--text);
}

.args-block {
  margin-top: 11px;
}

.args-block .k {
  margin-bottom: 4px;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--muted);
}

.args-pre {
  margin: 0;
  padding: 9px 10px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: #f8fafc;
  color: var(--text-2);
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.55;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.reason {
  margin-top: 11px;
  padding: 8px 10px;
  border-left: 3px solid var(--warning-border);
  border-radius: 0 5px 5px 0;
  background: var(--warning-soft);
  color: #6b4c00;
  font-size: 12px;
  line-height: 1.55;
}

.note-label {
  margin-top: 13px;
}

.note-input {
  min-height: 56px;
  resize: vertical;
}

.error-line {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin-top: 10px;
  color: var(--danger);
  font-size: 12px;
}

.error-line svg {
  flex: none;
  margin-top: 2px;
}

.modal-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 12px 18px;
  border-top: 1px solid var(--border);
  background: var(--surface-2);
}

.foot-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.spinner.light {
  width: 12px;
  height: 12px;
  border-color: rgba(255, 255, 255, 0.35);
  border-top-color: #ffffff;
}

@media (max-width: 560px) {
  .modal-layer {
    padding: 10px;
    align-items: flex-end;
  }

  .modal {
    max-height: calc(100dvh - 20px);
    border-radius: 12px 12px 6px 6px;
  }

  .meta-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .modal-foot {
    flex-wrap: wrap;
  }

  .foot-actions {
    margin-left: auto;
  }
}
</style>