<script setup lang="ts">
import { computed, watchEffect } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'
import Icon from '@/components/Icon.vue'
import ToastHost from '@/components/ToastHost.vue'
import { USE_MOCK } from '@/api/config'
import { useI18n } from '@/i18n'
import type { Locale } from '@/i18n'

const { t, locale, setLocale } = useI18n()
const route = useRoute()

const navItems = computed(() => [
  { to: '/chat', key: 'chat', icon: 'chat' as const, label: t('nav.chat') },
  { to: '/tickets', key: 'tickets', icon: 'ticket' as const, label: t('nav.tickets') },
  { to: '/eval', key: 'eval', icon: 'chart' as const, label: t('nav.eval') },
])

const pageLabel = computed(() => {
  const page = String(route.meta.page ?? 'chat')
  return t(`nav.${page}`)
})

watchEffect(() => {
  document.title = `${t('app.name')} · ${pageLabel.value}`
})
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark" aria-hidden="true">CS</div>
        <div class="brand-text">
          <strong>{{ t('app.name') }}</strong>
          <span>{{ t('app.subtitle') }}</span>
        </div>
      </div>

      <nav class="nav" :aria-label="t('nav.label')">
        <RouterLink
          v-for="item in navItems"
          :key="item.key"
          :to="item.to"
          class="nav-item"
          :class="{ 'is-current': String(route.meta.page ?? 'chat') === item.key }"
        >
          <Icon :name="item.icon" :size="17" />
          <span class="nav-text">{{ item.label }}</span>
        </RouterLink>
      </nav>

      <div class="sidebar-footer">
        <div class="mode-row" :title="USE_MOCK ? t('app.modeMock') : t('app.modeLive')">
          <span class="mode-dot" :class="{ mock: USE_MOCK }" aria-hidden="true"></span>
          <span class="mode-text">{{ USE_MOCK ? t('app.modeMock') : t('app.modeLive') }}</span>
        </div>
        <div class="lang-switch" role="group" :aria-label="t('app.uiLang')">
          <button
            v-for="item in (['zh', 'en'] as Locale[])"
            :key="item"
            type="button"
            class="lang-btn"
            :class="{ active: locale === item }"
            :aria-pressed="locale === item"
            @click="setLocale(item)"
          >
            {{ item === 'zh' ? '中文' : 'EN' }}
          </button>
        </div>
        <div class="sidebar-meta">v0.1 · contract v1</div>
      </div>
    </aside>

    <main class="app-main">
      <RouterView />
    </main>

    <ToastHost />
  </div>
</template>

<style scoped>
.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
  min-height: 100vh;
}

.sidebar {
  position: sticky;
  top: 0;
  z-index: 30;
  display: flex;
  flex-direction: column;
  height: 100vh;
  padding: 16px 12px 14px;
  background: var(--surface);
  border-right: 1px solid var(--border);
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 2px 6px 18px;
}

.brand-mark {
  flex: none;
  width: 34px;
  height: 34px;
  display: grid;
  place-items: center;
  border-radius: 8px;
  background: var(--primary);
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  line-height: 1.25;
}

.brand-text strong {
  font-size: 14px;
  letter-spacing: 0.01em;
}

.brand-text span {
  font-size: 11px;
  color: var(--muted);
  white-space: nowrap;
}

.nav {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  height: 36px;
  padding: 0 10px;
  border-radius: 6px;
  color: var(--text-2);
  font-size: 13px;
  font-weight: 500;
  text-decoration: none;
  transition: background-color 0.12s ease, color 0.12s ease;
}

.nav-item:hover {
  background: var(--surface-2);
  color: var(--text);
  text-decoration: none;
}

.nav-item.is-current {
  background: var(--primary-soft);
  color: var(--primary);
}

.nav-item.is-current::before {
  content: '';
  position: absolute;
  left: -12px;
  top: 8px;
  bottom: 8px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--primary);
}

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-top: auto;
  padding: 14px 6px 0;
  border-top: 1px solid var(--border);
}

.mode-row {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 11px;
  color: var(--muted);
}

.mode-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--success);
  box-shadow: 0 0 0 3px var(--success-soft);
}

.mode-dot.mock {
  background: var(--warning);
  box-shadow: 0 0 0 3px var(--warning-soft);
}

.lang-switch {
  display: inline-flex;
  width: fit-content;
  padding: 2px;
  border-radius: 6px;
  background: var(--surface-3);
  border: 1px solid var(--border);
}

.lang-btn {
  height: 22px;
  padding: 0 9px;
  border: 0;
  border-radius: 4px;
  background: transparent;
  color: var(--muted);
  font-size: 11px;
  font-weight: 600;
}

.lang-btn.active {
  background: var(--surface);
  color: var(--text);
  box-shadow: var(--shadow-sm);
}

.sidebar-meta {
  font-family: var(--font-mono);
  font-size: 10px;
  color: #9aa4b5;
  letter-spacing: 0.02em;
}

.app-main {
  min-width: 0;
}

@media (max-width: 860px) {
  .app-shell {
    grid-template-columns: 1fr;
  }

  .sidebar {
    position: sticky;
    height: auto;
    flex-direction: row;
    align-items: center;
    gap: 12px;
    padding: 8px 12px;
    border-right: 0;
    border-bottom: 1px solid var(--border);
  }

  .brand {
    padding: 0;
    flex: none;
  }

  .brand-mark {
    width: 30px;
    height: 30px;
    font-size: 11px;
  }

  .brand-text,
  .sidebar-meta {
    display: none;
  }

  .nav {
    flex: 1;
    flex-direction: row;
    gap: 2px;
    min-width: 0;
    overflow-x: auto;
    scrollbar-width: none;
  }

  .nav::-webkit-scrollbar {
    display: none;
  }

  .nav-item {
    height: 32px;
    padding: 0 10px;
    white-space: nowrap;
  }

  .nav-item.is-current::before {
    display: none;
  }

  .sidebar-footer {
    flex-direction: row;
    align-items: center;
    gap: 10px;
    margin: 0;
    padding: 0;
    border-top: 0;
  }

  .mode-text {
    display: none;
  }
}

@media (max-width: 520px) {
  .nav-item {
    padding: 0 8px;
    gap: 0;
  }

  .nav-text {
    display: none;
  }
}
</style>