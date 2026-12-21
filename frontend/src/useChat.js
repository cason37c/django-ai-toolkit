import { computed, nextTick, ref } from 'vue'
import { act, chat, resolveActionUrl } from './api'

let seq = 0
const nextId = () => ++seq

export function useChat(cfg) {
  const messages = ref([])
  const busy = ref(false)
  const conversationId = ref(null)
  const errorText = ref('')
  const scrollHost = ref(null)

  const canSend = computed(() => !busy.value)

  function scrollToBottom() {
    nextTick(() => {
      const host = scrollHost.value
      if (host) host.scrollTop = host.scrollHeight
    })
  }

  function addMessage(role, content = '') {
    messages.value.push({
      id: nextId(),
      role,
      content,
      tools: [],
      uis: [],
      action: null,
      capabilities: null,
      capabilityScope: '',
      streaming: role === 'assistant',
      startedAt: role === 'assistant' ? Date.now() : null,
      elapsed: 0,
      error: '',
    })
    const item = messages.value[messages.value.length - 1]
    scrollToBottom()
    return item
  }

  function findTool(callId) {
    if (!callId) return null
    for (let index = messages.value.length - 1; index >= 0; index -= 1) {
      const tool = (messages.value[index].tools || []).find((item) => item.callId === callId)
      if (tool) return tool
    }
    return null
  }

  function handleEvent(item, event, data) {
    switch (event) {
      case 'meta':
        conversationId.value = data.conversation_id
        break
      case 'token':
        item.content += data.text || ''
        scrollToBottom()
        break
      case 'tool_start':
        item.tools.push({
          callId: data.call_id,
          name: data.name,
          title: data.title,
          kind: data.kind,
          args: data.args || {},
          fields: data.fields || [],
          status: 'running',
          summary: '',
        })
        scrollToBottom()
        break
      case 'tool_result': {
        const tool = item.tools.find((t) => t.callId === data.call_id)
        if (tool) {
          tool.status = data.ok ? 'done' : 'failed'
          tool.summary = data.summary
          tool.latencyMs = data.latency_ms
        }
        if (data.ui && data.ui.type) item.uis.push(data.ui)
        scrollToBottom()
        break
      }
      case 'action_proposal': {
        item.action = {
          id: data.action_id,
          title: data.title,
          toolName: data.tool_name,
          args: data.args || {},
          fields: data.fields || [],
          context: data.context || null,
          risk: data.risk,
        }
        const tool = findTool(data.call_id)
        if (tool) {
          tool.status = 'waiting'
          tool.summary = '等待确认'
        }
        break
      }
      case 'action_result': {
        if (data.ui && data.ui.type) item.uis.push(data.ui)
        const tool = findTool(data.call_id)
        if (tool) {
          tool.status = data.ok ? 'done' : 'failed'
          tool.summary = data.ok ? '已执行' : '执行失败'
        }
        break
      }
      case 'capabilities':
        item.capabilities = data.groups || []
        item.capabilityScope = data.scope
        break
      case 'error':
        item.error = data.trace_id
          ? `${data.message || '出错了'}（trace ${data.trace_id}）`
          : data.message || '出错了'
        errorText.value = item.error
        break
      case 'done':
        item.streaming = false
        if (item.startedAt) {
          item.elapsed = (Date.now() - item.startedAt) / 1000
        }
        break
      default:
        break
    }
  }

  async function runStream(item, promise) {
    busy.value = true
    errorText.value = ''
    try {
      await promise((event, data) => handleEvent(item, event, data))
    } catch (err) {
      item.error = err.message || String(err)
      errorText.value = item.error
    } finally {
      item.streaming = false
      busy.value = false
      scrollToBottom()
    }
  }

  async function send(text, pageContext) {
    const content = (text || '').trim()
    if (!content || busy.value) return
    addMessage('user', content)
    const assistant = addMessage('assistant')
    await runStream(assistant, (onEvent) =>
      chat(
        cfg,
        {
          message: content,
          conversation_id: conversationId.value,
          page_context: pageContext || {},
        },
        onEvent,
      ),
    )
  }

  async function decide(action, approved) {
    if (!action || busy.value) return
    const assistant = addMessage('assistant')
    const key = approved ? 'confirmUrlTemplate' : 'rejectUrlTemplate'
    const url = resolveActionUrl(cfg, key, action.id)
    await runStream(assistant, (onEvent) => act(cfg, url, onEvent))
  }

  async function askCapabilities(scope = 'assistant') {
    if (busy.value) return
    await send(scope === 'platform' ? '这个后台有哪些功能？' : '你能做什么？', {})
  }

  return {
    messages,
    busy,
    canSend,
    errorText,
    conversationId,
    scrollHost,
    send,
    decide,
    askCapabilities,
  }
}
