<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import Icon from '@/components/Icon.vue'
import TicketTable from '@/components/tickets/TicketTable.vue'
import TicketCardList from '@/components/tickets/TicketCardList.vue'
import TicketDrawer from '@/components/tickets/TicketDrawer.vue'
import { listTickets, transitionTicket } from '@/api/tickets'
import { PRIORITIES, TICKET_STATES } from '@/api/types'
import type { Priority, Ticket, TicketState } from '@/api/types'
import { useI18n, stateLabel } from '@/i18n'
import { useToast } from '@/composables/useToast'

const { t } = useI18n()
const { push } = useToast()
const route = useRoute()

const stateFilter = ref<TicketState | 'all'>('all')
const priorityFilter = ref<Priority | 'all'>('all')
const tickets = ref<Ticket[]>([])
const loading = ref(false)
const loadError = ref('')
const selectedTicket = ref<Ticket | null>(null)
const drawerBusy = ref(false)
const drawerError = ref('')

async function load(): Promise<void> {
  loading.value = true
  loadError.value = ''
  try {
    tickets.value = await listTickets({
      state: stateFilter.value,
      priority: priorityFilter.value,
    })
  } catch (error) {
    loadError.value = error instanceof Error ? error.message : t('common.loadFailed')
  } finally {
    loading.value = false
  }
}

function resetFilters(): void {
  stateFilter.value = 'all'
  priorityFilter.value = 'all'
}

function openTicket(ticket: Ticket): void {
  selectedTicket.value = ticket
  drawerError.value = ''
}

function closeDrawer(): void {
  selectedTicket.value = null
  drawerError.value = ''
}

function matchesFilters(ticket: Ticket): boolean {
  const stateOk = stateFilter.value === 'all' || ticket.state === stateFilter.value
  const priorityOk = priorityFilter.value === 'all' || ticket.priority === priorityFilter.value
  return stateOk && priorityOk
}

async function applyTransition(toState: TicketState, note: string): Promise<void> {
  const current = selectedTicket.value
  if (!current || drawerBusy.value) return
  drawerBusy.value = true
  drawerError.value = ''
  try {
    const updated = await transitionTicket({
      ticket_id: current.id,
      to_state: toState,
      note,
    })
    selectedTicket.value = updated
    const index = tickets.value.findIndex((item) => item.id === updated.id)
    if (index >= 0) {
      if (matchesFilters(updated)) tickets.value[index] = updated
      else tickets.value.splice(index, 1)
    }
    push(t('tickets.transition.success', { state: stateLabel(updated.state) }), 'success')
  } catch (error) {
    drawerError.value =
      error instanceof Error ? error.message : t('tickets.transition.failed')
    push(drawerError.value, 'error')
  } finally {
    drawerBusy.value = false
  }
}

watch([stateFilter, priorityFilter], () => {
  void load()
})

onMounted(async () => {
  await load()
  const linked = typeof route.query.ticket === 'string' ? route.query.ticket : ''
  if (linked) {
    const match = tickets.value.find((ticket) => ticket.id === linked)
    if (match) openTicket(match)
  }
})
</script>

<template>
  <div class="view tickets-view">
    <header class="view-intro">
      <div>
        <h1>{{ t('tickets.title') }}</h1>
        <p>{{ t('tickets.subtitle') }}</p>
      </div>
    </header>

    <section class="filter-bar card">
      <div class="filter-group">
        <label class="filter-field">
          <span>{{ t('tickets.filter.state') }}</span>
          <select v-model="stateFilter" class="select">
            <option value="all">{{ t('tickets.filter.allStates') }}</option>
            <option v-for="state in TICKET_STATES" :key="state" :value="state">
              {{ stateLabel(state) }}
            </option>
          </select>
        </label>

        <label class="filter-field">
          <span>{{ t('tickets.filter.priority') }}</span>
          <select v-model="priorityFilter" class="select">
            <option value="all">{{ t('tickets.filter.allPriorities') }}</option>
            <option v-for="priority in PRIORITIES" :key="priority" :value="priority">
              {{ priority }}
            </option>
          </select>
        </label>

        <button
          class="btn ghost sm reset-btn"
          type="button"
          :disabled="stateFilter === 'all' && priorityFilter === 'all'"
          @click="resetFilters"
        >
          <Icon name="filter" :size="13" />{{ t('tickets.filter.reset') }}
        </button>
      </div>

      <div class="filter-right">
        <span class="count-text">{{ t('tickets.count', { n: tickets.length }) }}</span>
        <button
          class="btn icon"
          type="button"
          :aria-label="t('common.refresh')"
          :title="t('common.refresh')"
          :disabled="loading"
          @click="load"
        >
          <Icon name="refresh" :size="14" :class="{ spin: loading }" />
        </button>
      </div>
    </section>

    <p v-if="loadError" class="error-banner" role="alert">
      <Icon name="alert" :size="15" />
      <span>{{ loadError }}</span>
      <button class="btn sm" type="button" @click="load">{{ t('common.retry') }}</button>
    </p>

    <section class="list-card card">
      <div class="desktop-list">
        <TicketTable
          v-if="tickets.length || loading"
          :tickets="tickets"
          :loading="loading"
          @open="openTicket"
        />
      </div>
      <div class="mobile-list">
        <TicketCardList
          v-if="tickets.length || loading"
          :tickets="tickets"
          :loading="loading"
          @open="openTicket"
        />
      </div>

      <div v-if="!tickets.length && !loading" class="empty-state">
        <span class="empty-icon"><Icon name="ticket" :size="20" /></span>
        <strong>{{ t('tickets.empty') }}</strong>
        <span>{{ t('tickets.empty.hint') }}</span>
      </div>
    </section>

    <TicketDrawer
      v-if="selectedTicket"
      :ticket="selectedTicket"
      :busy="drawerBusy"
      :error="drawerError"
      @close="closeDrawer"
      @transition="applyTransition"
    />
  </div>
</template>

<style scoped>
.filter-bar {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding: 11px 14px;
  margin-bottom: 12px;
}

.filter-group {
  display: flex;
  align-items: flex-end;
  gap: 10px;
  flex-wrap: wrap;
}

.filter-field {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  color: var(--muted);
}

.filter-field .select {
  width: auto;
  min-width: 132px;
  height: 30px;
  font-size: 12.5px;
}

.reset-btn {
  margin-bottom: 1px;
}

.filter-right {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-left: auto;
}

.count-text {
  font-size: 12px;
  color: var(--muted);
  white-space: nowrap;
}

.spin {
  animation: spin 0.8s linear infinite;
}

.list-card {
  overflow: hidden;
  min-height: 200px;
}

.desktop-list {
  display: block;
}

.mobile-list {
  display: none;
}

.empty-icon {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  margin-bottom: 4px;
  border-radius: 9px;
  border: 1px solid var(--border);
  background: var(--surface-2);
  color: var(--muted);
}

.error-banner {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  padding: 9px 12px;
  border: 1px solid var(--danger-border);
  border-radius: 6px;
  background: var(--danger-soft);
  color: var(--danger);
  font-size: 12px;
}

.error-banner span {
  flex: 1;
  min-width: 0;
  overflow-wrap: anywhere;
}

@media (max-width: 900px) {
  .desktop-list {
    display: none;
  }

  .mobile-list {
    display: block;
    padding: 11px;
  }
}

@media (max-width: 560px) {
  .filter-bar {
    padding: 10px 12px;
  }

  .filter-group {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    width: 100%;
  }

  .filter-field {
    flex-direction: column;
    align-items: stretch;
    gap: 3px;
  }

  .filter-field .select {
    width: 100%;
    min-width: 0;
  }

  .reset-btn {
    grid-column: 1 / -1;
    width: 100%;
  }

  .filter-right {
    margin-left: 0;
    width: 100%;
    justify-content: space-between;
  }
}
</style>