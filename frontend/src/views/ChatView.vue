<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import Badge from '@/components/Badge.vue'
import Icon from '@/components/Icon.vue'
import SessionBar from '@/components/chat/SessionBar.vue'
import ChatComposer from '@/components/chat/ChatComposer.vue'
import ChatMessage from '@/components/chat/ChatMessage.vue'
import ApprovalDialog from '@/components/chat/ApprovalDialog.vue'
import type { ChatSession, ChatTurn } from '@/components/chat/types'
import { approvalFromResponse, resumeChat, sendChat } from '@/api/chat'
import { USE_MOCK } from '@/api/config'
import type { ChatResponse, Lang, Market, PendingApproval, Platform } from '@/api/types'
import { useI18n } from '@/i18n'
import { useToast } from '@/composables/useToast'
import { copyText } from '@/utils/clipboard'
import { newSessionId, uid } from '@/utils/id'
import { formatCny, formatNumber } from '@/utils/format'

interface StoredState {
  sessions: Record<string, ChatSession>
  current: string
}

const STORAGE_KEY = 'cs_agent_chat_v1'
const MAX_SESSIONS = 8

const { t, locale } = useI18n()
const { push } = useToast()

function createSession(id: string = newSessionId()): ChatSession {
  return {
    id,
    replyLang: null,
    platform: 'amazon',
    market: 'US',
    turns: [],
    updatedAt: Date.now(),
  }
}

function normalizeSession(value: unknown): ChatSession | null {
  if (!value || typeof value !== 'object') return null
  const candidate = value as Partial<ChatSession>
  if (typeof candidate.id !== 'string' || !Array.isArray(candidate.turns)) return null
  return {
    id: candidate.id,
    replyLang: candidate.replyLang ?? null,
    platform: candidate.platform ?? 'amazon',
    market: candidate.market ?? 'US',
    turns: candidate.turns as ChatTurn[],
    updatedAt: typeof candidate.updatedAt === 'number' ? candidate.updatedAt : Date.now(),
  }
}

function loadState(): StoredState {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<StoredState>
      const sessions: Record<string, ChatSession> = {}
      for (const [key, value] of Object.entries(parsed.sessions ?? {})) {
        const session = normalizeSession(value)
        if (session) sessions[key] = session
      }
      const ids = Object.keys(sessions)
      if (ids.length) {
        const current =
          typeof parsed.current === 'string' && sessions[parsed.current]
            ? parsed.current
            : ids.sort(
                (a, b) => (sessions[b]?.updatedAt ?? 0) - (sessions[a]?.updatedAt ?? 0),
              )[0]
        return { sessions, current }
      }
    }
  } catch {
    // corrupted storage falls through to a fresh session
  }
  const fresh = createSession()
  return { sessions: { [fresh.id]: fresh }, current: fresh.id }
}

const initial = loadState()
const state = reactive<StoredState>(initial)

const currentSession = computed<ChatSession>(() => state.sessions[state.current])
const sessionId = computed(() => currentSession.value.id)
const turns = computed(() => currentSession.value.turns)
const sessions = computed(() =>
  Object.values(state.sessions)
    .sort((a, b) => b.updatedAt - a.updatedAt)
    .map((session) => session.id),
)

const sending = ref(false)
const sendError = ref('')
const failedMessage = ref('')
const resumeBusy = ref(false)
const approvalError = ref('')
const showApproval = ref(false)
const messagesEl = ref<HTMLElement | null>(null)

const pendingTurn = computed<ChatTurn | null>(
  () => turns.value.find((turn) => turn.approval?.status === 'pending') ?? null,
)
const pendingApproval = computed<PendingApproval | null>(
  () => pendingTurn.value?.approval?.approval ?? null,
)

const stats = computed(() => {
  let tokens = 0
  let cost = 0
  let userTurns = 0
  let lastIntent = '—'
  let promptVersion = '—'
  for (const turn of turns.value) {
    if (turn.role === 'user') userTurns += 1
    if (turn.response) {
      tokens += turn.response.usage.total_tokens
      cost += turn.response.usage.cost_cny
      lastIntent = turn.response.intent
      promptVersion = turn.response.prompt_version
    }
  }
  return { tokens, cost, userTurns, lastIntent, promptVersion }
})

const replyLangLabel = computed(() => {
  const value = currentSession.value.replyLang
  if (value === 'zh') return '中文'
  if (value === 'en') return 'English'
  return t('chat.replyLang.auto')
})

const suggestions = computed(() =>
  locale.value === 'zh'
    ? [
        '这件加绒白牛还有货吗？',
        '我腰围 68，SF-1001 选什么码？',
        '订单 AMZ-88231 物流到哪了？',
        '发货延迟了，能补一张优惠券吗？',
      ]
    : [
        'Is the white fleece jeans restocked in size 30?',
        "I'm 5'6\", which size of SF-1001 should I take?",
        'Where is my order AMZ-88231?',
        'My delivery is late — can I get a coupon?',
      ],
)

function persist(): void {
  try {
    const sorted = Object.values(state.sessions).sort((a, b) => b.updatedAt - a.updatedAt)
    for (const extra of sorted.slice(MAX_SESSIONS)) {
      if (extra.id !== state.current) delete state.sessions[extra.id]
    }
    const payload: StoredState = {
      sessions: state.sessions,
      current: state.sessions[state.current] ? state.current : sorted[0].id,
    }
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(payload))
  } catch {
    // storage quota failures should not break the console
  }
}

function scrollToBottom(): void {
  const element = messagesEl.value
  if (element) element.scrollTop = element.scrollHeight
}

function ensureSession(id: string): ChatSession {
  const existing = state.sessions[id]
  if (existing) return existing
  const session = createSession(id)
  state.sessions[id] = session
  return session
}

function switchSession(id: string): void {
  const session = ensureSession(id.trim())
  session.updatedAt = Date.now()
  state.current = session.id
  sendError.value = ''
  failedMessage.value = ''
  persist()
  void nextTick(scrollToBottom)
}

function newSession(): void {
  const session = ensureSession(newSessionId())
  state.current = session.id
  sendError.value = ''
  failedMessage.value = ''
  persist()
  void nextTick(scrollToBottom)
}

function setReplyLang(value: Lang | null): void {
  currentSession.value.replyLang = value
  persist()
}

function setPlatform(value: Platform): void {
  currentSession.value.platform = value
  persist()
}

function setMarket(value: Market): void {
  currentSession.value.market = value
  persist()
}

function appendAssistant(
  session: ChatSession,
  response: ChatResponse,
  allowDerivedApproval = true,
): void {
  const turn: ChatTurn = {
    id: uid('turn'),
    role: 'assistant',
    text: response.reply,
    createdAt: Date.now(),
    response,
  }
  // An explicit pending_approval field is always trusted; the heuristic
  // (derived from an awaiting write tool) is skipped right after /chat/resume,
  // because an executed write keeps requires_approval=true and would loop.
  const approval = response.pending_approval
    ? response.pending_approval
    : allowDerivedApproval
      ? approvalFromResponse(response)
      : null
  if (approval) {
    turn.approval = { approval, status: 'pending', note: '' }
  }
  session.turns.push(turn)
  session.updatedAt = Date.now()
}

async function sendMessage(text: string, options: { appendUser?: boolean } = {}): Promise<void> {
  const content = text.trim()
  if (!content || sending.value || resumeBusy.value) return
  const session = currentSession.value
  const appendUser = options.appendUser !== false

  if (appendUser) {
    session.turns.push({
      id: uid('turn'),
      role: 'user',
      text: content,
      createdAt: Date.now(),
    })
    session.updatedAt = Date.now()
    persist()
    await nextTick()
    scrollToBottom()
  }

  sending.value = true
  sendError.value = ''
  try {
    const response = await sendChat({
      session_id: session.id,
      message: content,
      lang: session.replyLang,
      platform: session.platform,
      market: session.market,
    })
    appendAssistant(session, response)
    failedMessage.value = ''
  } catch (error) {
    sendError.value = error instanceof Error ? error.message : t('common.requestFailed')
    failedMessage.value = content
  } finally {
    sending.value = false
    persist()
    await nextTick()
    scrollToBottom()
  }
}

function retryLast(): void {
  if (!failedMessage.value) return
  void sendMessage(failedMessage.value, { appendUser: false })
}

function handoff(): void {
  const message = locale.value === 'en' ? 'I need a human agent, please.' : '我要转人工客服。'
  void sendMessage(message)
}

async function decideApproval(approved: boolean, note: string): Promise<void> {
  const turn = pendingTurn.value
  if (!turn?.approval || resumeBusy.value) return
  const session = currentSession.value
  resumeBusy.value = true
  approvalError.value = ''
  try {
    const response = await resumeChat({ session_id: session.id, approved, note })
    if (turn.approval) {
      turn.approval.status = approved ? 'approved' : 'rejected'
      turn.approval.note = note
    }
    appendAssistant(session, response, false)
    showApproval.value = false
    push(
      approved ? t('chat.approval.toastApproved') : t('chat.approval.toastRejected'),
      approved ? 'success' : 'info',
    )
  } catch (error) {
    approvalError.value =
      error instanceof Error ? error.message : t('chat.approval.error')
  } finally {
    resumeBusy.value = false
    persist()
    await nextTick()
    scrollToBottom()
  }
}

function openApproval(): void {
  approvalError.value = ''
  showApproval.value = true
}

async function copySession(): Promise<void> {
  const ok = await copyText(sessionId.value)
  push(ok ? t('common.copied') : t('copy.failed'), ok ? 'success' : 'error')
}

watch(pendingTurn, (turn) => {
  if (turn) {
    approvalError.value = ''
    showApproval.value = true
  } else {
    showApproval.value = false
  }
}, { immediate: true })

watch(
  () => state.current,
  () => {
    sendError.value = ''
    failedMessage.value = ''
    void nextTick(scrollToBottom)
  },
)

onMounted(() => {
  void nextTick(scrollToBottom)
})
</script>

<template>
  <div class="view chat-view">
    <header class="view-intro">
      <div>
        <h1>{{ t('chat.title') }}</h1>
        <p>{{ t('chat.subtitle') }}</p>
      </div>
      <Badge :tone="USE_MOCK ? 'warning' : 'success'" dot>
        {{ USE_MOCK ? t('app.modeMock') : t('app.modeLive') }}
      </Badge>
    </header>

    <div class="chat-layout">
      <div class="chat-main">
        <SessionBar
          :session-id="sessionId"
          :sessions="sessions"
          :reply-lang="currentSession.replyLang"
          :platform="currentSession.platform"
          :market="currentSession.market"
          :busy="sending || resumeBusy"
          @switch-session="switchSession"
          @new-session="newSession"
          @update:reply-lang="setReplyLang"
          @update:platform="setPlatform"
          @update:market="setMarket"
          @handoff="handoff"
        />

        <section class="thread card" :aria-label="t('chat.title')">
          <div ref="messagesEl" class="messages" role="log" aria-live="polite">
            <div v-if="!turns.length" class="chat-empty">
              <div class="empty-mark" aria-hidden="true">
                <Icon name="chat" :size="22" />
              </div>
              <h2>{{ t('chat.empty.title') }}</h2>
              <p>{{ t('chat.empty.desc') }}</p>
              <div class="suggestions" role="group" :aria-label="t('chat.suggestionsLabel')">
                <button
                  v-for="prompt in suggestions"
                  :key="prompt"
                  class="suggestion"
                  type="button"
                  :disabled="sending"
                  @click="sendMessage(prompt)"
                >
                  {{ prompt }}
                </button>
              </div>
            </div>

            <div v-else class="turn-list">
              <ChatMessage
                v-for="turn in turns"
                :key="turn.id"
                :turn="turn"
                @review-approval="openApproval"
              />

              <div v-if="sending" class="typing">
                <div class="typing-avatar" aria-hidden="true">CS</div>
                <div class="typing-bubble">
                  <span class="spinner"></span>
                  <span>{{ t('chat.thinking') }}</span>
                </div>
              </div>

              <div v-if="sendError" class="error-banner" role="alert">
                <Icon name="alert" :size="16" />
                <div class="error-copy">
                  <strong>{{ t('chat.error') }}</strong>
                  <p>{{ sendError }}</p>
                </div>
                <button class="btn sm" type="button" @click="retryLast">
                  <Icon name="refresh" :size="12" />{{ t('common.retry') }}
                </button>
              </div>
            </div>
          </div>

          <ChatComposer
            :disabled="sending || resumeBusy"
            :sending="sending"
            @send="sendMessage"
          />
        </section>
      </div>

      <aside class="chat-side">
        <section class="card side-card">
          <div class="card-head">
            <span class="card-title">{{ t('chat.context.title') }}</span>
            <Badge :tone="USE_MOCK ? 'warning' : 'success'">
              {{ USE_MOCK ? t('app.modeMock') : t('app.modeLive') }}
            </Badge>
          </div>

          <dl class="kv-list">
            <div class="kv-row">
              <dt>{{ t('chat.sessionId') }}</dt>
              <dd class="kv-value">
                <span class="mono ellipsis">{{ sessionId }}</span>
                <button
                  class="btn icon ghost sm"
                  type="button"
                  :aria-label="t('chat.context.copySession')"
                  :title="t('chat.context.copySession')"
                  @click="copySession"
                >
                  <Icon name="copy" :size="12" />
                </button>
              </dd>
            </div>
            <div class="kv-row">
              <dt>{{ t('chat.platform') }}</dt>
              <dd class="mono">{{ currentSession.platform }}</dd>
            </div>
            <div class="kv-row">
              <dt>{{ t('chat.market') }}</dt>
              <dd class="mono">{{ currentSession.market }}</dd>
            </div>
            <div class="kv-row">
              <dt>{{ t('chat.context.replyLang') }}</dt>
              <dd>{{ replyLangLabel }}</dd>
            </div>
            <div class="kv-row">
              <dt>{{ t('chat.context.turns') }}</dt>
              <dd class="mono">{{ formatNumber(stats.userTurns, locale) }}</dd>
            </div>
            <div class="kv-row">
              <dt>{{ t('chat.context.tokens') }}</dt>
              <dd class="mono">{{ formatNumber(stats.tokens, locale) }}</dd>
            </div>
            <div class="kv-row">
              <dt>{{ t('chat.context.cost') }}</dt>
              <dd class="mono">{{ formatCny(stats.cost, 4) }}</dd>
            </div>
            <div class="kv-row">
              <dt>{{ t('chat.context.intent') }}</dt>
              <dd class="mono ellipsis" :title="stats.lastIntent">{{ stats.lastIntent }}</dd>
            </div>
            <div class="kv-row">
              <dt>{{ t('chat.promptVersion') }}</dt>
              <dd class="mono">{{ stats.promptVersion }}</dd>
            </div>
          </dl>

          <p v-if="USE_MOCK" class="side-note">
            <Icon name="info" :size="13" />
            <span>{{ t('chat.context.mockNote') }}</span>
          </p>
        </section>
      </aside>
    </div>

    <ApprovalDialog
      v-if="pendingApproval && showApproval"
      :approval="pendingApproval"
      :busy="resumeBusy"
      :error="approvalError"
      @decide="decideApproval"
      @close="showApproval = false"
    />
  </div>
</template>

<style scoped>
.chat-main {
  display: flex;
  flex-direction: column;
  gap: 12px;
  height: calc(100dvh - 128px);
  min-height: 540px;
}

.thread {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.messages {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
  padding: 18px;
  background: var(--surface-2);
}

.chat-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 296px;
  gap: 16px;
  align-items: start;
}

.turn-list {
  display: flex;
  flex-direction: column;
  gap: 18px;
  max-width: 960px;
  margin: 0 auto;
}

.chat-empty {
  max-width: 560px;
  margin: auto;
  padding: 24px 14px;
  text-align: center;
}

.empty-mark {
  width: 46px;
  height: 46px;
  margin: 0 auto 12px;
  display: grid;
  place-items: center;
  border-radius: 10px;
  border: 1px solid var(--primary-border);
  background: var(--primary-soft);
  color: var(--primary);
}

.chat-empty h2 {
  font-size: 15px;
}

.chat-empty > p {
  margin-top: 4px;
  font-size: 12.5px;
  color: var(--muted);
  line-height: 1.6;
}

.suggestions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-top: 18px;
}

.suggestion {
  padding: 9px 11px;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: var(--surface);
  color: var(--text-2);
  font-size: 12px;
  line-height: 1.45;
  text-align: left;
  transition: border-color 0.12s ease, background-color 0.12s ease;
}

.suggestion:hover:not(:disabled) {
  border-color: var(--primary-border);
  background: var(--primary-soft);
  color: var(--primary);
}

.suggestion:disabled {
  opacity: 0.5;
}

.typing {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.typing-avatar {
  flex: none;
  width: 28px;
  height: 28px;
  display: grid;
  place-items: center;
  border-radius: 7px;
  background: var(--primary);
  color: #ffffff;
  font-size: 9px;
  font-weight: 700;
}

.typing-bubble {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border: 1px solid var(--border);
  border-radius: 4px 9px 9px 9px;
  background: var(--surface);
  color: var(--muted);
  font-size: 12px;
}

.error-banner {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  padding: 10px 12px;
  border: 1px solid var(--danger-border);
  border-radius: 7px;
  background: var(--danger-soft);
  color: var(--danger);
}

.error-banner > svg {
  flex: none;
  margin-top: 2px;
}

.error-copy {
  flex: 1;
  min-width: 0;
}

.error-copy strong {
  display: block;
  font-size: 12.5px;
}

.error-copy p {
  margin-top: 2px;
  font-size: 11.5px;
  color: #7a2a23;
  overflow-wrap: anywhere;
}

.error-banner .btn {
  flex: none;
}

.chat-side {
  position: sticky;
  top: 16px;
}

.side-card {
  overflow: hidden;
}

.kv-list {
  margin: 0;
  padding: 4px 14px 10px;
}

.kv-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 7px 0;
  border-bottom: 1px dashed var(--border);
  font-size: 12px;
}

.kv-row:last-child {
  border-bottom: 0;
}

.kv-row dt {
  flex: none;
  color: var(--muted);
}

.kv-row dd {
  margin: 0;
  min-width: 0;
  color: var(--text-2);
  text-align: right;
}

.kv-value {
  display: flex;
  align-items: center;
  gap: 3px;
  justify-content: flex-end;
}

.ellipsis {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.side-note {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin: 0 14px 14px;
  padding: 8px 9px;
  border-radius: 5px;
  background: var(--warning-soft);
  color: #7a5a12;
  font-size: 10.5px;
  line-height: 1.5;
}

.side-note svg {
  flex: none;
  margin-top: 1px;
}

@media (max-width: 1180px) {
  .chat-layout {
    grid-template-columns: minmax(0, 1fr);
  }

  .chat-side {
    display: none;
  }
}

@media (max-width: 720px) {
  .chat-main {
    height: calc(100dvh - 96px);
    min-height: 520px;
  }

  .messages {
    padding: 14px 12px;
  }

  .suggestions {
    grid-template-columns: minmax(0, 1fr);
  }

  .chat-empty {
    padding: 16px 6px;
  }

  .typing-avatar {
    display: none;
  }
}
</style>