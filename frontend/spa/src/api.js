const ACCESS_KEY = 'spa_access'
const REFRESH_KEY = 'spa_refresh'
const USER_KEY = 'spa_user'

export function getToken() {
  return localStorage.getItem(ACCESS_KEY) || ''
}

export function getRefresh() {
  return localStorage.getItem(REFRESH_KEY) || ''
}

export function getUser() {
  return localStorage.getItem(USER_KEY) || ''
}

export function saveSession(username, data) {
  localStorage.setItem(ACCESS_KEY, data.access)
  if (data.refresh) localStorage.setItem(REFRESH_KEY, data.refresh)
  localStorage.setItem(USER_KEY, username)
}

export function clearSession() {
  localStorage.removeItem(ACCESS_KEY)
  localStorage.removeItem(REFRESH_KEY)
  localStorage.removeItem(USER_KEY)
}

async function refreshToken() {
  const refresh = getRefresh()
  if (!refresh) return false
  const response = await fetch('/api/token/refresh/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh }),
  })
  if (!response.ok) return false
  const data = await response.json()
  localStorage.setItem(ACCESS_KEY, data.access)
  return true
}

/** 给 AI 面板用：401 时换新 token。 */
export async function refreshSession() {
  try {
    return await refreshToken()
  } catch {
    return false
  }
}

export async function login(username, password) {
  const response = await fetch('/api/token/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(data.detail || '用户名或密码不正确')
  }
  saveSession(username, data)
  return data
}

export async function api(path, options = {}, retried = false) {
  const response = await fetch(path, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${getToken()}`,
      'X-AI-Surface': 'app',
      ...(options.headers || {}),
    },
  })

  if (response.status === 401 && !retried) {
    const ok = await refreshToken()
    if (ok) return api(path, options, true)
    clearSession()
    throw new Error('登录已过期，请重新登录')
  }

  const payload = await response.json().catch(() => ({}))
  if (!response.ok) {
    const message =
      payload?.error?.message || payload?.detail || `请求失败（${response.status}）`
    throw new Error(message)
  }
  return payload
}

export const assetsApi = {
  me: () => api('/api/assets/me/'),
  zones: () => api('/api/assets/zones/'),
  subnets: () => api('/api/assets/subnets/'),
  createZone: (body) =>
    api('/api/assets/zones/', { method: 'POST', body: JSON.stringify(body) }),
  createSubnet: (body) =>
    api('/api/assets/subnets/', { method: 'POST', body: JSON.stringify(body) }),
  ips: (params = {}) => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) query.set(key, value)
    })
    const suffix = query.toString() ? `?${query}` : ''
    return api(`/api/assets/ips/${suffix}`)
  },
  reserve: (subnetId, body) =>
    api(`/api/assets/subnets/${subnetId}/reserve/`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  importIps: (subnetId, csv) =>
    api(`/api/assets/subnets/${subnetId}/import/`, {
      method: 'POST',
      body: JSON.stringify({ csv }),
    }),
  history: (params = {}) => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) query.set(key, value)
    })
    const suffix = query.toString() ? `?${query}` : ''
    return api(`/api/assets/history/${suffix}`)
  },
  allocate: (subnetId, body) =>
    api(`/api/assets/subnets/${subnetId}/allocate/`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  updateSubnet: (id, body) =>
    api(`/api/assets/subnets/${id}/`, { method: 'PATCH', body: JSON.stringify(body) }),
  deleteSubnet: (id) => api(`/api/assets/subnets/${id}/`, { method: 'DELETE', body: '{}' }),
  release: (ipId) =>
    api(`/api/assets/ips/${ipId}/release/`, { method: 'POST', body: '{}' }),
}
