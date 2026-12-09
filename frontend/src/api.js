/** 与后端交互：会话 bootstrap 拿 JWT，然后走 SSE。 */

let cachedToken = null
let expiresAt = 0

function csrfToken() {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/)
  return match ? decodeURIComponent(match[1]) : ''
}

export async function ensureToken(cfg) {
  // 业务端 SPA：直接用自己的 JWT，不走 bootstrap
  if (typeof cfg.getToken === 'function') {
    const token = await cfg.getToken()
    if (token) return token
  }
  if (cfg.token) return cfg.token

  if (cachedToken && Date.now() < expiresAt) return cachedToken
  if (!cfg.bootstrapUrl) {
    throw new Error('未提供 token / getToken，也没有配置 bootstrapUrl')
  }

  const response = await fetch(cfg.bootstrapUrl, {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'X-CSRFToken': csrfToken(), 'Content-Type': 'application/json' },
    body: '{}',
  })
  if (!response.ok) {
    throw new Error(`后台登录态校验失败（HTTP ${response.status}），请刷新页面后重试`)
  }
  const data = await response.json()
  cachedToken = data.access
  const ttl = Math.max((data.expires_in || 600) - 120, 30)
  expiresAt = Date.now() + ttl * 1000
  return cachedToken
}

export function resetToken() {
  cachedToken = null
  expiresAt = 0
}

function dispatch(block, onEvent) {
  let event = 'message'
  const dataLines = []
  for (const line of block.split('\n')) {
    if (line.startsWith('event:')) event = line.slice(6).trim()
    else if (line.startsWith('data:')) dataLines.push(line.slice(5).trim())
  }
  if (!dataLines.length) return
  const raw = dataLines.join('\n')
  let payload
  try {
    payload = JSON.parse(raw)
  } catch {
    payload = { text: raw }
  }
  onEvent(event, payload)
}

async function openStream(url, body, cfg, onEvent, retried) {
  const token = await ensureToken(cfg)
  const response = await fetch(url, {
    method: 'POST',
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
      'X-AI-Surface': cfg.surface || 'admin',
    },
    body: JSON.stringify(body),
  })

  if (response.status === 401 && !retried) {
    resetToken()
    // 业务端 SPA 会传 refresh：用它换新 token 再试一次
    if (typeof cfg.refresh === 'function') {
      const ok = await cfg.refresh()
      if (!ok) throw new Error('登录已过期，请重新登录')
    }
    return openStream(url, body, cfg, onEvent, true)
  }
  if (!response.ok) {
    let detail = ''
    try {
      detail = (await response.json()).detail || ''
    } catch {
      /* ignore */
    }
    throw new Error(detail || `请求失败（HTTP ${response.status}）`)
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    let index = buffer.indexOf('\n\n')
    while (index >= 0) {
      const block = buffer.slice(0, index)
      buffer = buffer.slice(index + 2)
      dispatch(block, onEvent)
      index = buffer.indexOf('\n\n')
    }
  }
  if (buffer.trim()) dispatch(buffer, onEvent)
}

export function chat(cfg, body, onEvent) {
  return openStream(cfg.chatUrl, body, cfg, onEvent, false)
}

export function resolveActionUrl(cfg, templateKey, id) {
  return (cfg[templateKey] || '').replace('{id}', String(id))
}

export function act(cfg, url, onEvent) {
  return openStream(url, {}, cfg, onEvent, false)
}
