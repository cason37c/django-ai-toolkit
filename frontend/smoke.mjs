/**
 * 前端冒烟测试：在 jsdom 里真实挂载打包产物 app.js，模拟一轮
 * 「用户提问 → 流式回答 → 工具调用 → 写操作确认卡片 → 点确认」。
 *
 * 跑法：node smoke.mjs
 */
import { JSDOM } from 'jsdom'

const dom = new JSDOM('<!doctype html><html><body><div id="ai-admin-root"></div></body></html>', {
  url: 'http://localhost/admin/',
  pretendToBeVisual: true,
})

const { window } = dom
globalThis.window = window
globalThis.document = window.document
globalThis.navigator = window.navigator
globalThis.HTMLElement = window.HTMLElement
globalThis.Element = window.Element
globalThis.SVGElement = window.SVGElement
globalThis.Node = window.Node
globalThis.Document = window.Document
globalThis.ShadowRoot = window.ShadowRoot
globalThis.Text = window.Text
globalThis.Comment = window.Comment
globalThis.Event = window.Event
globalThis.MouseEvent = window.MouseEvent
globalThis.CustomEvent = window.CustomEvent
globalThis.getComputedStyle = window.getComputedStyle
globalThis.requestAnimationFrame = (cb) => setTimeout(() => cb(Date.now()), 0)

window.__AI_ASSISTANT_CONFIG__ = {
  apiBase: '/api/ai',
  title: 'AI 助手',
  bootstrapUrl: '/api/ai/bootstrap/',
  capabilitiesUrl: '/api/ai/capabilities/',
  chatUrl: '/api/ai/chat/',
  confirmUrlTemplate: '/api/ai/actions/{id}/confirm/',
  rejectUrlTemplate: '/api/ai/actions/{id}/reject/',
  pageContext: { app_label: 'auth', model_name: 'user', object_id: '1' },
  user: { username: 'admin', isSuperuser: true },
}

const encoder = new TextEncoder()

function sseResponse(blocks) {
  const stream = new ReadableStream({
    start(controller) {
      for (const block of blocks) controller.enqueue(encoder.encode(block))
      controller.close()
    },
  })
  return { ok: true, status: 200, body: stream, headers: new Map() }
}

const calls = []

function jsonResponse(data) {
  return { ok: true, status: 200, json: async () => data, body: null, headers: new Map() }
}

globalThis.fetch = window.fetch = async (url, options = {}) => {
  const body = options.body ? JSON.parse(options.body) : null
  calls.push({ url: String(url), body })
  if (String(url).includes('bootstrap')) {
    return jsonResponse({ access: 'fake-token', expires_in: 3600, user: { username: 'admin' } })
  }
  if (String(url).includes('/confirm/')) {
    const confirmCalls = calls.filter((call) => call.url.includes('/confirm/'))
    if (confirmCalls.length === 1) {
      return sseResponse([
        'event: token\ndata: {"text":"目标记录在等待确认期间发生了变化，已按最新数据重新生成确认，请检查后再次确认。"}\n\n',
        'event: action_proposal\ndata: {"action_id":8,"call_id":"c2","tool_name":"auth_user_update","title":"修改用户","args":{"id":1,"first_name":"张三"},"fields":[{"key":"id","label":"用户 ID"},{"key":"first_name","label":"名字"}],"context":{"title":"用户 #1","subtitle":"zhangsan","fields":[{"key":"username","label":"用户名","value":"zhangsan"}]},"risk":"medium","expires_at":"2026-01-01T00:00:00Z","rebased":true}\n\n',
        'event: done\ndata: {"conversation_id":1,"paused":true}\n\n',
      ])
    }
    return sseResponse([
      'event: action_result\ndata: {"call_id":"c2","action_id":8,"ok":true,"payload":{"ok":true,"data":{}}}\n\n',
      'event: token\ndata: {"text":"已经按最新记录改好了。"}\n\n',
      'event: done\ndata: {"conversation_id":1}\n\n',
    ])
  }
  return sseResponse([
    'event: meta\ndata: {"conversation_id":1,"model":"deepseek-chat"}\n\n',
    'event: token\ndata: {"text":"我先查一下这个用户。"}\n\n',
    'event: token\ndata: {"text":"\\n- 用户名是 **zhangsan**\\n- 属于 `运维组`"}\n\n',
    'event: tool_start\ndata: {"call_id":"c1","name":"auth_user_get","title":"查看用户详情","kind":"query","args":{"id":1},"fields":[{"key":"id","label":"用户 ID"}]}\n\n',
    'event: tool_result\ndata: {"call_id":"c1","name":"auth_user_get","title":"查看用户详情","ok":true,"latency_ms":12,"summary":"张三","ui":{"type":"entity.detail","props":{"title":"张三","subtitle":"用户","fields":[{"key":"username","label":"用户名","value":"zhangsan"},{"key":"is_staff","label":"工作人员状态","value":"是"}],"admin_url":"/admin/auth/user/1/change/"}}}\n\n',
    'event: tool_start\ndata: {"call_id":"c2","name":"auth_user_update","title":"修改用户","kind":"action","args":{"id":1}}\n\n',
    'event: action_proposal\ndata: {"action_id":7,"call_id":"c2","tool_name":"auth_user_update","title":"修改用户","args":{"id":1,"first_name":"张三"},"fields":[{"key":"id","label":"用户 ID"},{"key":"first_name","label":"名字"}],"context":{"title":"用户 #1","subtitle":"zhangsan","fields":[{"key":"username","label":"用户名","value":"zhangsan"}]},"risk":"medium","expires_at":"2026-01-01T00:00:00Z"}\n\n',
    'event: done\ndata: {"conversation_id":1,"paused":true}\n\n',
  ])
}

const sleep = (ms = 60) => new Promise((resolve) => setTimeout(resolve, ms))
const assert = (condition, message) => {
  if (!condition) throw new Error('断言失败：' + message)
  console.log('  ✓ ' + message)
}

console.log('挂载面板…')
await import('../ai_assistant/static/ai_assistant/panel/app.js')
await sleep(120)

const root = document.getElementById('ai-admin-root')
assert(root.innerHTML.includes('aia-launcher'), '启动按钮已渲染')

const launcher = document.querySelector('.aia-launcher')
launcher.dispatchEvent(new window.MouseEvent('click', { bubbles: true }))
await sleep(80)
assert(document.querySelector('.aia-panel'), '点击后面板打开')
assert(document.querySelectorAll('.aia-suggestions button').length === 2, '欢迎语与快捷提问存在')

console.log('发送消息…')
const textarea = document.querySelector('.aia-input')
textarea.value = '帮我把张三的名字改一下'
textarea.dispatchEvent(new window.Event('input', { bubbles: true }))
await sleep(20)
document.querySelector('.aia-composer').dispatchEvent(new window.Event('submit', { bubbles: true, cancelable: true }))
await sleep(250)

const text = document.querySelector('.aia-body').textContent
assert(text.includes('我先查一下这个用户'), '流式文本已渲染')
assert(document.querySelector('.aia-tool'), '工具调用条目已渲染')
assert(text.includes('12ms'), '工具条目显示耗时')
assert(text.includes('查看用户详情'), '工具标题正确')
assert(document.querySelector('.aia-card'), '结构化详情卡片已渲染')
assert(document.querySelector('.aia-text strong'), '回答里的 **粗体** 渲染成 strong')
assert(document.querySelectorAll('.aia-text ul li').length === 2, '回答里的列表渲染成 2 个 li')
assert(document.querySelector('.aia-text code'), '行内代码渲染成 code')
assert(text.includes('用户名'), '卡片渲染了字段标签')
assert(text.includes('zhangsan'), '卡片渲染了字段值')
assert(text.includes('在后台打开'), '卡片带后台跳转链接')
document.querySelector('.aia-tool__row').dispatchEvent(new window.MouseEvent('click', { bubbles: true }))
await sleep(20)
const expandedTool = document.querySelector('.aia-tool').textContent
assert(expandedTool.includes('用户 ID'), '展开工具调用时用中文参数标签')
assert(!expandedTool.includes('"id"'), '展开工具调用不显示原始 JSON 键')
assert(document.querySelector('.aia-action'), '写操作确认卡片已渲染')
assert(text.includes('修改用户'), '确认卡片标题正确')
assert(document.querySelector('.aia-action').textContent.includes('用户 #1'), '确认卡片展示业务对象标题')
assert(document.querySelector('.aia-action').textContent.includes('用户名'), '确认卡片展示对象摘要字段')
assert(document.querySelector('.aia-action').textContent.includes('张三'), '确认卡片展示了参数')
assert(document.querySelector('.aia-action').textContent.includes('用户 ID'), '参数标签用中文（用户 ID 而非 id）')
assert(!document.querySelector('.aia-action').textContent.includes('first_name'), '不显示原始字段名')
assert(document.body.textContent.includes('等待确认'), '挂起时工具状态变为等待确认')

const chatCall = calls.find((c) => c.url.includes('/chat/'))
assert(chatCall && chatCall.body.message === '帮我把张三的名字改一下', '聊天请求参数正确')
assert(chatCall.body.page_context.app_label === 'auth', '页面上下文已透传')

console.log('点击确认执行…')
const confirmBtn = document.querySelector('.aia-action .aia-btn--primary')
confirmBtn.dispatchEvent(new window.MouseEvent('click', { bubbles: true }))
await sleep(250)

const confirmCalls = calls.filter((c) => c.url.includes('/confirm/'))
assert(confirmCalls.length === 1 && confirmCalls[0].url.includes('/actions/7/confirm/'), '第一次确认打到旧 action')
let bodyText = document.querySelector('.aia-body').textContent
let actionCards = document.querySelectorAll('.aia-action')
assert(actionCards.length === 2, '旧确认后出现两张确认卡片')
assert(bodyText.includes('目标记录在等待确认期间发生了变化'), '显示记录变化提示')
assert(actionCards[0].querySelector('.aia-btn--primary').disabled, '旧卡片的确认按钮已禁用')
const newConfirmBtn = actionCards[1].querySelector('.aia-btn--primary')
assert(newConfirmBtn && !newConfirmBtn.disabled, '新卡片的确认按钮可点击')
assert(actionCards[1].textContent.includes('张三'), '新卡片仍展示最新参数')
assert(!bodyText.includes('已经按最新记录改好了'), '旧确认没有返回执行结果')

console.log('点击新卡片的确认执行…')
newConfirmBtn.dispatchEvent(new window.MouseEvent('click', { bubbles: true }))
await sleep(250)

const allConfirmCalls = calls.filter((c) => c.url.includes('/confirm/'))
assert(allConfirmCalls.length === 2 && allConfirmCalls[1].url.includes('/actions/8/confirm/'), '第二次确认打到新 action')
bodyText = document.querySelector('.aia-body').textContent
assert(bodyText.includes('已经按最新记录改好了'), '第二次确认后执行结果回显到对话')

console.log('\n前端冒烟测试全部通过')
