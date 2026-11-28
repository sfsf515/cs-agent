<script setup lang="ts">
import { ref, watch } from 'vue'
import Icon from '@/components/Icon.vue'
import { useI18n } from '@/i18n'
import type { Lang, Market, Platform } from '@/api/types'

const props = defineProps<{
  sessionId: string
  sessions: string[]
  replyLang: Lang | null
  platform: Platform
  market: Market
  busy: boolean
}>()

const emit = defineEmits<{
  (event: 'switch-session', id: string): void
  (event: 'new-session'): void
  (event: 'update:replyLang', value: Lang | null): void
  (event: 'update:platform', value: Platform): void
  (event: 'update:market', value: Market): void
  (event: 'handoff'): void
}>()

const { t } = useI18n()
const draft = ref(props.sessionId)

watch(
  () => props.sessionId,
  (value) => {
    draft.value = value
  },
)

function loadDraft(): void {
  const value = draft.value.trim()
  if (value) emit('switch-session', value)
}

function onRecentChange(event: Event): void {
  const value = (event.target as HTMLSelectElement).value
  if (value) emit('switch-session', value)
}

function onReplyLangChange(event: Event): void {
  const value = (event.target as HTMLSelectElement).value
  emit('update:replyLang', value === 'auto' ? null : (value as Lang))
}

function onPlatformChange(event: Event): void {
  emit('update:platform', (event.target as HTMLSelectElement).value as Platform)
}

function onMarketChange(event: Event): void {
  emit('update:market', (event.target as HTMLSelectElement).value as Market)
}

const platforms: Platform[] = ['amazon', 'tiktok', 'walmart', 'internal']
const markets: Market[] = ['US', 'UK', 'DE', 'FR', 'ES', 'JP', 'NA']
</script>

<template>
  <section class="session-bar card">
    <div class="row-main">
      <div class="session-field">
        <label class="label" for="chat-session-id">{{ t('chat.sessionId') }}</label>
        <div class="id-line">
          <input
            id="chat-session-id"
            v-model="draft"
            class="input mono"
            spellcheck="false"
            autocomplete="off"
            @keydown.enter.prevent="loadDraft"
          />
          <button class="btn sm" type="button" @click="loadDraft">{{ t('chat.switch') }}</button>
          <button class="btn sm" type="button" @click="emit('new-session')">
            <Icon name="plus" :size="13" />{{ t('chat.newSession') }}
          </button>
        </div>
      </div>

      <div v-if="sessions.length > 1" class="recent-field">
        <label class="label" for="chat-recent">{{ t('chat.recent') }}</label>
        <select
          id="chat-recent"
          class="select session-select"
          :value="sessionId"
          @change="onRecentChange"
        >
          <option v-for="id in sessions" :key="id" :value="id">{{ id }}</option>
        </select>
      </div>

      <div class="handoff-slot">
        <button
          class="btn"
          type="button"
          :disabled="busy"
          :title="t('chat.handoffHint')"
          @click="emit('handoff')"
        >
          <Icon name="user" :size="15" />{{ t('chat.handoff') }}
        </button>
      </div>
    </div>

    <div class="row-meta">
      <label class="inline-field">
        <span>{{ t('chat.replyLang') }}</span>
        <select class="select" :value="replyLang ?? 'auto'" @change="onReplyLangChange">
          <option value="auto">{{ t('chat.replyLang.auto') }}</option>
          <option value="zh">中文</option>
          <option value="en">English</option>
        </select>
      </label>
      <label class="inline-field">
        <span>{{ t('chat.platform') }}</span>
        <select class="select" :value="platform" @change="onPlatformChange">
          <option v-for="item in platforms" :key="item" :value="item">{{ item }}</option>
        </select>
      </label>
      <label class="inline-field">
        <span>{{ t('chat.market') }}</span>
        <select class="select" :value="market" @change="onMarketChange">
          <option v-for="item in markets" :key="item" :value="item">{{ item }}</option>
        </select>
      </label>
      <span class="meta-note">{{ t('chat.composer.hint') }}</span>
    </div>
  </section>
</template>

<style scoped>
.session-bar {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px 14px;
}

.row-main {
  display: flex;
  align-items: flex-end;
  gap: 10px;
  flex-wrap: wrap;
}

.session-field {
  flex: 1 1 300px;
  min-width: 230px;
}

.id-line {
  display: flex;
  align-items: center;
  gap: 6px;
}

.id-line .input {
  flex: 1;
  min-width: 0;
  font-size: 12px;
}

.recent-field {
  flex: 0 1 170px;
  min-width: 140px;
}

.session-select {
  font-family: var(--font-mono);
  font-size: 11.5px;
}

.handoff-slot {
  margin-left: auto;
  padding-bottom: 1px;
}

.row-meta {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  padding-top: 9px;
  border-top: 1px dashed var(--border);
}

.inline-field {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--muted);
}

.inline-field .select {
  width: auto;
  min-width: 78px;
  height: 27px;
  font-size: 12px;
  padding-left: 8px;
}

.meta-note {
  margin-left: auto;
  font-size: 11px;
  color: #98a2b3;
}

@media (max-width: 720px) {
  .handoff-slot {
    margin-left: 0;
    flex: 1 1 100%;
  }

  .handoff-slot .btn {
    width: 100%;
  }

  .meta-note {
    display: none;
  }
}
</style>