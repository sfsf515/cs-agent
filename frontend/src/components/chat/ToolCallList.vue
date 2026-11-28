<script setup lang="ts">
import { computed, ref } from 'vue'
import Badge from '@/components/Badge.vue'
import Icon from '@/components/Icon.vue'
import { useI18n } from '@/i18n'
import type { ToolCallRecord } from '@/api/types'
import { formatDurationMs } from '@/utils/format'

const props = defineProps<{ calls: ToolCallRecord[] }>()
const { t } = useI18n()
const open = ref(false)

const totals = computed(() => {
  const latency = props.calls.reduce((sum, call) => sum + (call.latency_ms || 0), 0)
  const failures = props.calls.filter((call) => !call.ok).length
  return { latency, failures }
})

function pretty(value: Record<string, unknown>): string {
  try {
    return JSON.stringify(value, null, 2)
  } catch {
    return String(value)
  }
}
</script>

<template>
  <section class="tool-strip" :aria-label="t('chat.tools.title')">
    <button
      class="tool-head"
      type="button"
      :aria-expanded="open"
      @click="open = !open"
    >
      <span class="tool-head-main">
        <Icon name="terminal" :size="13" />
        <span class="tool-title">{{ t('chat.tools.title') }}</span>
        <span class="count">{{ calls.length }}</span>
        <span v-if="totals.failures" class="fail-note">
          {{ totals.failures }} {{ t('chat.tools.fail') }}
        </span>
        <span class="ms">{{ formatDurationMs(totals.latency) }}</span>
      </span>
      <Icon class="tool-chevron" :class="{ open }" name="chevron-down" :size="14" />
    </button>

    <div v-if="open" class="tool-body">
      <article
        v-for="(call, index) in calls"
        :key="`${call.name}-${index}`"
        class="tool-row"
        :class="{ failed: !call.ok }"
      >
        <header class="tool-row-head">
          <span class="tool-name mono">{{ call.name }}</span>
          <Badge :tone="call.ok ? 'success' : 'danger'" dot>
            {{ call.ok ? t('chat.tools.ok') : t('chat.tools.fail') }}
          </Badge>
          <Badge v-if="call.requires_approval" tone="warning">
            {{ t('chat.tools.write') }}
          </Badge>
          <span class="tool-ms mono">{{ formatDurationMs(call.latency_ms) }}</span>
        </header>

        <div class="tool-grid">
          <div class="tool-block">
            <div class="tool-k">{{ t('chat.tools.args') }}</div>
            <pre class="tool-pre">{{ pretty(call.arguments) }}</pre>
          </div>
          <div class="tool-block">
            <div class="tool-k">{{ t('chat.tools.result') }}</div>
            <p class="tool-result">{{ call.result_summary || '—' }}</p>
          </div>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
.tool-strip {
  margin-top: 8px;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: var(--surface);
  overflow: hidden;
}

.tool-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  padding: 7px 10px;
  border: 0;
  background: transparent;
  text-align: left;
}

.tool-head:hover {
  background: var(--surface-2);
}

.tool-head-main {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--text-2);
}

.tool-head-main svg {
  flex: none;
  color: var(--muted);
}

.tool-title {
  white-space: nowrap;
}

.count {
  display: inline-grid;
  place-items: center;
  min-width: 17px;
  height: 17px;
  padding: 0 4px;
  border-radius: 9px;
  background: var(--surface-3);
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 500;
}

.fail-note {
  color: var(--danger);
  font-size: 10.5px;
  font-weight: 500;
}

.ms {
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 400;
}

.tool-chevron {
  flex: none;
  color: var(--muted);
  transition: transform 0.12s ease;
}

.tool-chevron.open {
  transform: rotate(180deg);
}

.tool-body {
  border-top: 1px solid var(--border);
  background: var(--surface-2);
}

.tool-row {
  padding: 9px 10px;
  border-top: 1px solid var(--border);
  background: var(--surface);
}

.tool-row:first-child {
  border-top: 0;
}

.tool-row.failed {
  box-shadow: inset 2px 0 0 var(--danger-border);
}

.tool-row-head {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
}

.tool-name {
  font-size: 12px;
  font-weight: 600;
  color: var(--text);
}

.tool-ms {
  margin-left: auto;
  color: var(--muted);
  font-size: 10.5px;
}

.tool-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 10px;
  margin-top: 7px;
}

.tool-k {
  margin-bottom: 3px;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--muted);
}

.tool-pre {
  margin: 0;
  padding: 6px 8px;
  border: 1px solid var(--border);
  border-radius: 5px;
  background: var(--surface-2);
  color: var(--text-2);
  font-family: var(--font-mono);
  font-size: 11px;
  line-height: 1.5;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.tool-result {
  color: var(--text-2);
  font-size: 11.5px;
  line-height: 1.55;
  overflow-wrap: anywhere;
}

@media (max-width: 560px) {
  .tool-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>