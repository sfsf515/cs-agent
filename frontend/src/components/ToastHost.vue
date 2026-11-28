<script setup lang="ts">
import { useToast } from '@/composables/useToast'
import { useI18n } from '@/i18n'
import Icon from './Icon.vue'

const { toasts, remove } = useToast()
const { t } = useI18n()
</script>

<template>
  <div class="toast-host" role="status" aria-live="polite">
    <div
      v-for="item in toasts"
      :key="item.id"
      class="toast"
      :class="`tone-${item.tone === 'success' ? 'success' : item.tone === 'error' ? 'danger' : 'info'}`"
    >
      <Icon
        :name="item.tone === 'success' ? 'check' : item.tone === 'error' ? 'alert' : 'info'"
        :size="15"
      />
      <span class="toast-text">{{ item.message }}</span>
      <button class="btn icon ghost sm to-close" :aria-label="t('common.close')" @click="remove(item.id)">
        <Icon name="close" :size="13" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.toast-host {
  position: fixed;
  right: 18px;
  bottom: 18px;
  z-index: 200;
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-width: min(360px, calc(100vw - 28px));
  pointer-events: none;
}

.toast {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 9px 10px 9px 12px;
  border-radius: var(--radius);
  border: 1px solid var(--tone-bd, var(--border));
  background: var(--surface);
  color: var(--tone-fg, var(--text));
  box-shadow: var(--shadow-md);
  font-size: 13px;
  pointer-events: auto;
  animation: toast-in 0.16s ease-out;
}

.toast > svg {
  flex: none;
  margin-top: 2px;
}

.toast-text {
  flex: 1;
  min-width: 0;
  word-break: break-word;
}

.to-close {
  flex: none;
  color: var(--muted);
  margin-top: -2px;
}

@keyframes toast-in {
  from {
    opacity: 0;
    transform: translateY(4px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>