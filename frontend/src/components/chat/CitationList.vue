<script setup lang="ts">
import { ref } from 'vue'
import Badge from '@/components/Badge.vue'
import Icon from '@/components/Icon.vue'
import { useI18n, sourceTypeLabel } from '@/i18n'
import type { Citation, SourceType } from '@/api/types'

const props = defineProps<{ citations: Citation[] }>()
const { t } = useI18n()

const allOpen = ref(false)
const openMap = ref<Record<string, boolean>>({})

function keyFor(citation: Citation, index: number): string {
  return `${citation.doc_id}-${index}`
}

function isOpen(key: string): boolean {
  return openMap.value[key] ?? allOpen.value
}

function toggle(key: string): void {
  openMap.value = { ...openMap.value, [key]: !isOpen(key) }
}

function toggleAll(): void {
  allOpen.value = !allOpen.value
  openMap.value = {}
}

function toneFor(type: SourceType): 'primary' | 'info' | 'neutral' | 'warning' {
  if (type === 'product') return 'primary'
  if (type === 'policy') return 'info'
  if (type === 'ticket') return 'warning'
  return 'neutral'
}
</script>

<template>
  <section class="citations" :aria-label="t('chat.citations.title')">
    <header class="citations-head">
      <div class="head-title">
        <Icon name="list" :size="13" />
        <span>{{ t('chat.citations.title') }}</span>
        <span class="count">{{ props.citations.length }}</span>
      </div>
      <button
        v-if="props.citations.length > 1"
        class="btn ghost sm"
        type="button"
        @click="toggleAll"
      >
        {{ allOpen ? t('common.collapseAll') : t('common.expandAll') }}
      </button>
    </header>

    <p v-if="!props.citations.length" class="cite-empty">{{ t('chat.citations.empty') }}</p>

    <ul v-else class="cite-list">
      <li
        v-for="(citation, index) in props.citations"
        :key="keyFor(citation, index)"
        class="cite-card"
        :class="{ open: isOpen(keyFor(citation, index)) }"
      >
        <div
          class="cite-head"
          role="button"
          tabindex="0"
          :aria-expanded="isOpen(keyFor(citation, index))"
          @click="toggle(keyFor(citation, index))"
          @keydown.enter.prevent="toggle(keyFor(citation, index))"
          @keydown.space.prevent="toggle(keyFor(citation, index))"
        >
          <Badge class="cite-type" :tone="toneFor(citation.source_type)">
            {{ sourceTypeLabel(citation.source_type) }}
          </Badge>
          <div class="cite-main">
            <div class="cite-title-line">
              <span class="cite-title-text" :title="citation.title">{{ citation.title }}</span>
              <a
                v-if="citation.source_url"
                class="cite-link"
                :href="citation.source_url"
                target="_blank"
                rel="noopener noreferrer"
                :aria-label="t('chat.citations.open')"
                :title="t('chat.citations.open')"
                @click.stop
              >
                <Icon name="external" :size="13" />
              </a>
              <Icon
                class="cite-chevron"
                name="chevron-down"
                :size="14"
              />
            </div>
            <div class="cite-id mono" :title="citation.doc_id">{{ citation.doc_id }}</div>
          </div>
        </div>

        <div class="cite-body">
          <p class="cite-snippet">{{ citation.snippet }}</p>
          <div v-if="isOpen(keyFor(citation, index))" class="cite-detail">
            <span class="detail-label">{{ t('chat.citations.section') }}</span>
            <span>{{ citation.section || '—' }}</span>
          </div>
        </div>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.citations {
  margin-top: 10px;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: var(--surface-2);
  overflow: hidden;
}

.citations-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6px 10px;
  border-bottom: 1px solid var(--border);
}

.head-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--text-2);
}

.head-title svg {
  color: var(--muted);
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

.cite-empty {
  padding: 9px 10px;
  font-size: 12px;
  color: var(--muted);
}

.cite-list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.cite-card {
  background: var(--surface);
  border-top: 1px solid var(--border);
}

.cite-card:first-child {
  border-top: 0;
}

.cite-head {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  padding: 8px 10px 6px;
  cursor: pointer;
}

.cite-head:hover {
  background: #fbfcfe;
}

.cite-type {
  flex: none;
  margin-top: 1px;
}

.cite-main {
  flex: 1;
  min-width: 0;
}

.cite-title-line {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.cite-title-text {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cite-card.open .cite-title-text {
  white-space: normal;
  overflow-wrap: anywhere;
}

.cite-link {
  flex: none;
  display: inline-flex;
  align-items: center;
  color: var(--muted);
}

.cite-link:hover {
  color: var(--primary);
}

.cite-chevron {
  flex: none;
  color: var(--muted);
  transition: transform 0.12s ease;
}

.cite-card.open .cite-chevron {
  transform: rotate(180deg);
}

.cite-id {
  margin-top: 1px;
  overflow: hidden;
  color: var(--muted);
  font-size: 10.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cite-body {
  padding: 0 10px 8px 10px;
}

.cite-snippet {
  display: -webkit-box;
  overflow: hidden;
  color: var(--text-2);
  font-size: 12px;
  line-height: 1.55;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow-wrap: anywhere;
}

.cite-card.open .cite-snippet {
  display: block;
  overflow: visible;
  -webkit-line-clamp: unset;
}

.cite-detail {
  display: flex;
  gap: 6px;
  margin-top: 6px;
  padding-top: 6px;
  border-top: 1px dashed var(--border);
  color: var(--text-2);
  font-size: 11.5px;
  overflow-wrap: anywhere;
}

.detail-label {
  flex: none;
  color: var(--muted);
}
</style>