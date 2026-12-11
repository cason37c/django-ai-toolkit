<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import MessageItem from './components/MessageItem.vue'
import { useChat } from './useChat'

const props = defineProps({
  config: { type: Object, default: () => ({}) },
})

const cfg = {
  apiBase: '/api/ai',
  title: 'AI 助手',
  bootstrapUrl: '/api/ai/bootstrap/',
  chatUrl: '/api/ai/chat/',
  capabilitiesUrl: '/api/ai/capabilities/',
  confirmUrlTemplate: '/api/ai/actions/{id}/confirm/',
  rejectUrlTemplate: '/api/ai/actions/{id}/reject/',
  pageContext: {},
  ...props.config,
}

// 浮窗位置：可拖拽，记在 localStorage
const POS_KEY = 'aia.position'
const pos = ref(
  (() => {
    try {
      const saved = JSON.parse(localStorage.getItem(POS_KEY) || 'null')
      if (saved && typeof saved.right === 'number') return saved
    } catch (err) {
      /* 忽略损坏的缓存 */
    }
    return { right: 24, bottom: 24 }
  })(),
)

let dragState = null
let dragged = false

const isAppSurface = computed(() => cfg.surface === 'app')

const platformQuestion = computed(() =>
  isAppSurface.value ? '这个系统有哪些功能？' : '这个后台有哪些功能？',
)
const platformLabel = computed(() => (isAppSurface.value ? '系统有哪些功能' : '后台有哪些功能'))
const emptyTitle = computed(() => {
  if (cfg.emptyTitle) return cfg.emptyTitle
  return isAppSurface.value
    ? '可以帮你查数据，也能代你完成操作'
    : '可以帮你查数据，也能代你操作后台'
})

// 页面可以通过 cfg.suggestions 指定「这句页面该问什么」
const suggestions = computed(() => {
  const custom = Array.isArray(cfg.suggestions) ? cfg.suggestions : []
  if (custom.length) {
    return custom.slice(0, 4).map((item) =>
      typeof item === 'string' ? { label: item, question: item } : item,
    )
  }
  return [
    { label: platformLabel.value, question: platformQuestion.value },
    { label: '你能做什么', question: '你能做什么？' },
  ]
})

const open = ref(false)
const draft = ref('')
const { messages, busy, errorText, scrollHost, send, decide } = useChat(cfg)

function startDrag(event) {
  if (event.button !== undefined && event.button !== 0) return
  dragState = {
    x: event.clientX,
    y: event.clientY,
    right: pos.value.right,
    bottom: pos.value.bottom,
    moved: 0,
  }
  dragged = false
  window.addEventListener('pointermove', onDrag)
  window.addEventListener('pointerup', endDrag)
}

function onDrag(event) {
  if (!dragState) return
  const dx = event.clientX - dragState.x
  const dy = event.clientY - dragState.y
  dragState.moved = Math.max(dragState.moved, Math.abs(dx) + Math.abs(dy))
  if (dragState.moved > 4) dragged = true
  pos.value = {
    right: Math.max(8, Math.min(window.innerWidth - 80, dragState.right - dx)),
    bottom: Math.max(8, Math.min(window.innerHeight - 80, dragState.bottom - dy)),
  }
}

function endDrag() {
  window.removeEventListener('pointermove', onDrag)
  window.removeEventListener('pointerup', endDrag)
  if (dragState) {
    localStorage.setItem(POS_KEY, JSON.stringify(pos.value))
  }
  dragState = null
}

function toggle() {
  if (dragged) {
    dragged = false
    return
  }
  open.value = !open.value
  if (open.value) nextTick(() => textarea.value?.focus())
}

const textarea = ref(null)

function currentContext() {
  if (typeof cfg.getPageContext === 'function') return cfg.getPageContext()
  return cfg.pageContext || {}
}

function submit() {
  const text = draft.value.trim()
  if (!text || busy.value) return
  draft.value = ''
  send(text, currentContext())
}

function quickAsk(question) {
  if (busy.value) return
  send(question, currentContext())
}

function onDecide({ action, approved }) {
  decide(action, approved)
}

watch(
  () => messages.value.length,
  () => {
    nextTick(() => {
      if (scrollHost.value) scrollHost.value.scrollTop = scrollHost.value.scrollHeight
    })
  },
)
</script>

<template>
  <div class="aia-shell">
    <button
      v-if="!open"
      class="aia-launcher"
      type="button"
      title="拖动可移动，点击打开"
      :style="{ right: pos.right + 'px', bottom: pos.bottom + 'px' }"
      @pointerdown="startDrag"
      @click="toggle"
    >
      <span class="aia-launcher__icon">AI</span>
      <span class="aia-launcher__label">{{ cfg.title }}</span>
    </button>

    <section v-else class="aia-panel" role="dialog" aria-label="AI 助手">
      <header class="aia-header">
        <div class="aia-header__title">
          <span class="aia-dot"></span>
          {{ cfg.title }}
          <small v-if="cfg.user?.username">· {{ cfg.user.username }}</small>
        </div>
        <button class="aia-icon-btn" type="button" title="关闭" @click="toggle">×</button>
      </header>

      <div ref="scrollHost" class="aia-body">
        <div v-if="!messages.length" class="aia-empty">
          <p class="aia-empty__title">{{ emptyTitle }}</p>
          <p class="aia-empty__hint">写操作会先弹确认卡片，你点确认后才会执行。</p>
          <div class="aia-suggestions">
            <button
              v-for="(item, index) in suggestions"
              :key="index"
              type="button"
              @click="quickAsk(item.question)"
            >{{ item.label }}</button>
          </div>
        </div>

        <MessageItem v-for="item in messages" :key="item.id" :message="item" @decide="onDecide" />
      </div>

      <div v-if="errorText" class="aia-banner">{{ errorText }}</div>

      <form class="aia-composer" @submit.prevent="submit">
        <textarea
          ref="textarea"
          v-model="draft"
          class="aia-input"
          rows="1"
          placeholder="问点什么，或者让它帮你改数据…"
          :disabled="busy"
          @keydown.enter.exact.prevent="submit"
        ></textarea>
        <button class="aia-send" type="submit" :disabled="busy || !draft.trim()">
          <span v-if="busy" class="aia-spinner"></span>
          <span v-else>发送</span>
        </button>
      </form>
    </section>
  </div>
</template>
