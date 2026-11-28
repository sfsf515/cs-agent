<script setup lang="ts">
import { computed, ref } from 'vue'
import Icon from '@/components/Icon.vue'
import { useI18n } from '@/i18n'

const props = defineProps<{
  disabled: boolean
  sending: boolean
}>()

const emit = defineEmits<{ (event: 'send', text: string): void }>()
const { t } = useI18n()
const draft = ref('')

const canSend = computed(() => draft.value.trim().length > 0 && !props.disabled)

function submit(): void {
  if (!canSend.value) return
  const text = draft.value.trim()
  draft.value = ''
  emit('send', text)
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key !== 'Enter' || event.shiftKey || event.isComposing) return
  event.preventDefault()
  submit()
}

function autosize(event: Event): void {
  const element = event.target as HTMLTextAreaElement
  element.style.height = 'auto'
  element.style.height = `${Math.min(element.scrollHeight, 140)}px`
}
</script>

<template>
  <div class="composer">
    <div class="composer-box">
      <textarea
        v-model="draft"
        class="composer-input"
        rows="2"
        maxlength="2000"
        :placeholder="t('chat.composer.placeholder')"
        :aria-label="t('chat.composer.placeholder')"
        :disabled="disabled"
        @keydown="onKeydown"
        @input="autosize"
      ></textarea>
      <div class="composer-bar">
        <span class="hint">{{ t('chat.composer.hint') }}</span>
        <button
          class="btn primary"
          type="button"
          :disabled="!canSend"
          @click="submit"
        >
          <span v-if="sending" class="spinner light"></span>
          <Icon v-else name="send" :size="14" />
          {{ sending ? t('chat.sending') : t('chat.send') }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.composer {
  padding: 10px 14px 12px;
  border-top: 1px solid var(--border);
  background: var(--surface);
  border-radius: 0 0 var(--radius) var(--radius);
}

.composer-box {
  padding: 8px 10px 6px;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: var(--surface);
  transition: border-color 0.12s ease, box-shadow 0.12s ease;
}

.composer-box:focus-within {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(43, 74, 203, 0.1);
}

.composer-input {
  display: block;
  width: 100%;
  min-height: 42px;
  max-height: 140px;
  padding: 0;
  border: 0;
  outline: none;
  background: transparent;
  font-size: 14px;
  line-height: 1.55;
  resize: none;
}

.composer-input::placeholder {
  color: #9aa4b5;
}

.composer-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: 5px;
}

.hint {
  font-size: 11px;
  color: #98a2b3;
}

.spinner.light {
  border-color: rgba(255, 255, 255, 0.35);
  border-top-color: #ffffff;
  width: 12px;
  height: 12px;
}

@media (max-width: 480px) {
  .hint {
    display: none;
  }

  .composer-bar {
    justify-content: flex-end;
  }
}
</style>