import { createApp } from 'vue'

import App from './App.vue'

/** 给业务端 SPA 直接 import 用 */
export { default as AiAssistant } from './App.vue'
export { useChat } from './useChat'
export { uiRegistry } from './ui/registry'

/**
 * 把助手挂到指定元素上。
 *
 * 后台由中间件注入 #ai-admin-root 后自动调用；业务端 SPA 自己 import 调用：
 *   mountAiAssistant(el, { surface: 'app', chatUrl: '/api/ai/chat/', getToken })
 */
export function mountAiAssistant(element, config = {}) {
  if (!element) return null
  if (element.dataset.mounted) return null
  element.dataset.mounted = '1'
  return createApp(App, { config }).mount(element)
}

// 自动挂载：只在"中间件注入"的场景发生，SPA 里 import 不会触发
const mountPoint =
  typeof document !== 'undefined' ? document.getElementById('ai-admin-root') : null

if (mountPoint && window.__AI_ASSISTANT_CONFIG__) {
  mountAiAssistant(mountPoint, window.__AI_ASSISTANT_CONFIG__)
}
