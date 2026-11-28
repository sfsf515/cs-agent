<script setup lang="ts">
withDefaults(
  defineProps<{
    tone?: 'neutral' | 'primary' | 'success' | 'warning' | 'danger' | 'info'
    mono?: boolean
    dot?: boolean
  }>(),
  { tone: 'neutral', mono: false, dot: false },
)
</script>

<template>
  <span class="badge" :class="[`tone-${tone}`, { mono }]">
    <span v-if="dot" class="badge-dot" aria-hidden="true"></span>
    <slot />
  </span>
</template>

<style scoped>
.badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 21px;
  padding: 0 7px;
  border-radius: 999px;
  border: 1px solid var(--tone-bd, var(--border));
  background: var(--tone-bg, var(--surface-3));
  color: var(--tone-fg, var(--text-2));
  font-size: 11px;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
}

.badge.mono {
  font-family: var(--font-mono);
  font-weight: 500;
  letter-spacing: -0.01em;
}

.badge-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: currentColor;
}
</style>