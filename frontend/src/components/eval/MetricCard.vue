<script setup lang="ts">
import Icon from '@/components/Icon.vue'

withDefaults(
  defineProps<{
    label: string
    value: string
    valueLabel?: string
    secondary?: { label: string; value: string }
    note?: string
  }>(),
  { valueLabel: '', note: '' },
)
</script>

<template>
  <article class="metric card">
    <div class="metric-head">
      <span class="metric-label">{{ label }}</span>
      <span
        v-if="note"
        class="tip-wrap info-dot"
        tabindex="0"
        :data-tip="note"
        :aria-label="note"
      >
        <Icon name="info" :size="12" />
      </span>
    </div>

    <div class="metric-value-row">
      <span v-if="valueLabel" class="value-label">{{ valueLabel }}</span>
      <span class="metric-value mono">{{ value }}</span>
    </div>

    <div v-if="secondary" class="metric-secondary">
      <span class="value-label">{{ secondary.label }}</span>
      <span class="secondary-value mono">{{ secondary.value }}</span>
    </div>
  </article>
</template>

<style scoped>
.metric {
  padding: 11px 12px 12px;
  min-width: 0;
}

.metric-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}

.metric-label {
  min-width: 0;
  overflow: hidden;
  color: var(--muted);
  font-size: 11px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.info-dot {
  flex: none;
  color: #a5aec0;
  cursor: help;
}

.metric-value-row {
  display: flex;
  align-items: baseline;
  gap: 7px;
  margin-top: 7px;
}

.value-label {
  font-size: 10px;
  color: var(--muted);
  white-space: nowrap;
}

.metric-value {
  font-size: 23px;
  font-weight: 600;
  line-height: 1.15;
  letter-spacing: -0.03em;
  color: var(--text);
}

.metric-secondary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  margin-top: 5px;
  padding-top: 5px;
  border-top: 1px dashed var(--border);
}

.secondary-value {
  color: var(--text-2);
  font-size: 13px;
  font-weight: 600;
}

@media (max-width: 380px) {
  .metric {
    padding: 10px;
  }

  .metric-value {
    font-size: 21px;
  }
}
</style>