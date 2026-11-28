<script setup lang="ts">
import Icon from '@/components/Icon.vue'
import { useI18n, suiteLabel } from '@/i18n'
import { RUN_SUITES } from '@/api/types'
import type { EvalRunParams, Lang, RunSuite } from '@/api/types'
import { USE_MOCK } from '@/api/config'

const model = defineModel<EvalRunParams>({ required: true })
const props = defineProps<{ busy: boolean }>()
const emit = defineEmits<{ (event: 'run'): void }>()

const { t } = useI18n()
const versions = ['v1', 'v2']

function patch<K extends keyof EvalRunParams>(key: K, value: EvalRunParams[K]): void {
  model.value = { ...model.value, [key]: value }
}

function onSuiteChange(event: Event): void {
  patch('suite', (event.target as HTMLSelectElement).value as RunSuite)
}

function onLangChange(event: Event): void {
  patch('lang', (event.target as HTMLSelectElement).value as Lang)
}

function onPromptChange(event: Event): void {
  patch('prompt_version', (event.target as HTMLSelectElement).value)
}

function onLimitChange(event: Event): void {
  const input = event.target as HTMLInputElement
  const raw = Number(input.value)
  const limit = Math.min(100, Math.max(1, Number.isFinite(raw) ? Math.round(raw) : 20))
  input.value = String(limit)
  patch('limit', limit)
}
</script>

<template>
  <section class="card run-card">
    <div class="card-head">
      <span class="card-title">{{ t('eval.form.title') }}</span>
      <span class="head-note">{{ t('eval.form.limitHint') }}</span>
    </div>

    <form class="run-body" @submit.prevent="emit('run')">
      <label class="field">
        <span class="label">{{ t('eval.form.suite') }}</span>
        <select class="select" :value="model.suite" @change="onSuiteChange">
          <option v-for="suite in RUN_SUITES" :key="suite" :value="suite">
            {{ suiteLabel(suite) }}
          </option>
        </select>
      </label>

      <label class="field">
        <span class="label">{{ t('eval.form.lang') }}</span>
        <select class="select" :value="model.lang" @change="onLangChange">
          <option value="zh">中文</option>
          <option value="en">English</option>
        </select>
      </label>

      <label class="field">
        <span class="label">{{ t('eval.form.prompt') }}</span>
        <select class="select" :value="model.prompt_version" @change="onPromptChange">
          <option v-for="version in versions" :key="version" :value="version">
            {{ version }}
          </option>
        </select>
      </label>

      <label class="field limit-field">
        <span class="label">{{ t('eval.form.limit') }}</span>
        <input
          class="input"
          type="number"
          min="1"
          max="100"
          step="1"
          :value="model.limit"
          @change="onLimitChange"
        />
      </label>

      <div class="run-action">
        <button class="btn primary lg" type="submit" :disabled="props.busy">
          <span v-if="props.busy" class="spinner light"></span>
          <Icon v-else name="chart" :size="15" />
          {{ props.busy ? t('eval.form.running') : t('eval.form.run') }}
        </button>
      </div>
    </form>

    <p v-if="USE_MOCK" class="mock-hint">
      <Icon name="info" :size="12" />
      <span>{{ t('eval.form.mockHint') }}</span>
    </p>
  </section>
</template>

<style scoped>
.run-card {
  margin-bottom: 14px;
  overflow: hidden;
}

.head-note {
  font-size: 11px;
  color: var(--muted);
}

.run-body {
  display: grid;
  grid-template-columns: repeat(4, minmax(120px, 1fr)) auto;
  align-items: end;
  gap: 12px;
  padding: 13px 16px 14px;
}

.field {
  min-width: 0;
}

.limit-field {
  max-width: 140px;
}

.run-action {
  display: flex;
  justify-content: flex-end;
}

.run-action .btn {
  min-width: 128px;
}

.spinner.light {
  width: 13px;
  height: 13px;
  border-color: rgba(255, 255, 255, 0.35);
  border-top-color: #fff;
}

.mock-hint {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 7px 16px 11px;
  color: #98a2b3;
  font-size: 10.5px;
  line-height: 1.5;
}

.mock-hint svg {
  flex: none;
  margin-top: 1px;
}

@media (max-width: 900px) {
  .run-body {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .run-action {
    grid-column: 1 / -1;
  }

  .run-action .btn {
    width: 100%;
  }

  .limit-field {
    max-width: none;
  }
}

@media (max-width: 420px) {
  .run-body {
    grid-template-columns: minmax(0, 1fr);
    gap: 9px;
    padding: 11px 12px 12px;
  }

  .mock-hint {
    padding: 6px 12px 10px;
  }
}
</style>