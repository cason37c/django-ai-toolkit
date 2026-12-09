/**
 * SPA 冒烟测试：在 jsdom 里加载打包产物，跑一遍
 * 「登录 → 列表 → 分配弹窗 → 新建子网」。
 *
 * 跑法：node spa/smoke.mjs
 */
import { JSDOM } from 'jsdom'

const dom = new JSDOM('<!doctype html><html><body><div id="spa-root"></div></body></html>', {
  url: 'http://localhost/app/',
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
globalThis.localStorage = window.localStorage
globalThis.requestAnimationFrame = (cb) => setTimeout(() => cb(Date.now()), 0)

const calls = []

function json(data, status = 200) {
  return { ok: status < 400, status, json: async () => data, body: null, headers: new Map() }
}

const ME = {
  ok: true,
  data: {
    username: 'netadmin',
    is_staff: false,
    can_allocate: true,
    can_manage_zone: true,
    can_manage_subnet: true,
  },
}
const ZONES = { ok: true, data: { count: 1, rows: [{ id: 1, zone: '南方中心', code: 'south' }] } }
const SUBNETS = {
  ok: true,
  data: {
    count: 1,
    rows: [
      {
        id: 2,
        cidr: '10.20.1.0/24',
        zone: '南方中心',
        zone_id: 1,
        vlan: 121,
        gateway: '10.20.1.254',
        purpose: '服务器区',
        used: 2,
        total: 254,
        percent: 0.8,
      },
    ],
  },
}
const IPS = {
  ok: true,
  data: {
    count: 2,
    page: 1,
    pages: 1,
    page_size: 20,
    rows: [
      {
        id: 11,
        address: '10.20.1.1',
        subnet: '10.20.1.0/24',
        zone: '南方中心',
        status: '已分配',
        status_code: 'allocated',
        hostname: 'app-01',
        note: '',
        allocated_at: '2026-12-08T10:00:00+08:00',
      },
      {
        id: 12,
        address: '10.20.1.2',
        subnet: '10.20.1.0/24',
        zone: '南方中心',
        status: '保留',
        status_code: 'reserved',
        hostname: 'vip',
        note: '',
        allocated_at: null,
      },
    ],
  },
}

globalThis.fetch = window.fetch = async (url, options = {}) => {
  const path = String(url)
  const method = options.method || 'GET'
  calls.push({ path, method, body: options.body })

  if (path.startsWith('/api/token/')) return json({ access: 'fake-access', refresh: 'fake-refresh' })
  if (path.startsWith('/api/assets/me/')) return json(ME)
  if (path.startsWith('/api/assets/zones/')) {
    if (method === 'POST') return json({ ok: true, data: { id: 9, zone: '华东中心' } })
    return json(ZONES)
  }
  if (path.startsWith('/api/assets/subnets/')) {
    if (path.includes('/allocate/')) {
      return json({ ok: true, data: { id: 13, ip: '10.20.1.3', hostname: 'printer-01' } })
    }
    if (method === 'POST') return json({ ok: true, data: { id: 10, cidr: '10.20.3.0/24' } })
    return json(SUBNETS)
  }
  if (path.startsWith('/api/assets/ips/')) return json(IPS)
  if (path.startsWith('/api/assets/history/')) {
    return json({
      ok: true,
      data: {
        count: 2,
        rows: [
          {
            id: 1,
            address: '10.20.1.1',
            subnet: '10.20.1.0/24',
            hostname: 'app-01',
            action: '分配',
            action_code: 'allocate',
            user: 'netadmin',
            note: '',
            created_at: '2026-12-08T10:00:00+08:00',
          },
          {
            id: 2,
            address: '10.20.1.2',
            subnet: '10.20.1.0/24',
            hostname: 'vip',
            action: '保留',
            action_code: 'reserve',
            user: 'netadmin',
            note: '',
            created_at: '2026-12-08T09:00:00+08:00',
          },
        ],
      },
    })
  }
  if (path.includes('/reserve/')) {
    return json({ ok: true, data: { id: 20, ip: '10.20.1.100' }, message: '已保留 10.20.1.100' })
  }
  return json({ ok: false }, 404)
}

const sleep = (ms = 80) => new Promise((resolve) => setTimeout(resolve, ms))
const assert = (condition, message) => {
  if (!condition) throw new Error('断言失败：' + message)
  console.log('  ✓ ' + message)
}
const clickByText = (root, text) => {
  const btn = [...root.querySelectorAll('button')].find((b) => b.textContent.includes(text))
  if (!btn) throw new Error(`找不到按钮：${text}`)
  btn.dispatchEvent(new window.MouseEvent('click', { bubbles: true }))
  return btn
}

console.log('加载 SPA…')
await import('../../webapp/static/webapp/app.js')
await sleep(150)

assert(document.querySelector('.login-card'), '未登录时渲染登录页')

const inputs = document.querySelectorAll('.login-card input')
inputs[0].value = 'netadmin'
inputs[0].dispatchEvent(new window.Event('input', { bubbles: true }))
inputs[1].value = 'Net@123456'
inputs[1].dispatchEvent(new window.Event('input', { bubbles: true }))
document.querySelector('.login-card').dispatchEvent(
  new window.Event('submit', { bubbles: true, cancelable: true }),
)
await sleep(400)

assert(document.querySelector('.topbar'), '登录后进入主界面')
assert(document.body.textContent.includes('netadmin'), '显示当前用户')
const rows = document.querySelectorAll('.data-table tbody tr')
assert(rows.length === 2, `IP 列表渲染 ${rows.length} 行`)
assert(document.body.textContent.includes('10.20.1.1'), '表格显示 IP')
assert(document.querySelector('.badge.ok'), '状态徽章有颜色')
assert(document.querySelector('.pager'), '渲染分页条')
assert(document.querySelector('.pager').textContent.includes('1 / 1'), '分页显示 1 / 1')
assert(
  [...document.querySelectorAll('button')].some((b) => b.textContent.includes('分配 IP')),
  '有分配权限时显示「分配 IP」',
)

const aiHost = document.getElementById('ai-admin-root')
assert(aiHost && aiHost.querySelector('.aia-launcher'), 'AI 助手面板已挂载')

aiHost
  .querySelector('.aia-launcher')
  .dispatchEvent(new window.MouseEvent('click', { bubbles: true }))
await sleep(120)
assert(
  aiHost.textContent.includes('系统有哪些功能'),
  '业务端快捷提示用「系统」而不是「后台」',
)
assert(!aiHost.textContent.includes('后台有哪些功能'), '业务端不出现后台口径')

console.log('分配 IP…')
clickByText(document, '分配 IP')
await sleep(120)
assert(document.querySelector('.modal'), '分配弹窗已打开')
const modalInputs = document.querySelectorAll('.modal input')
modalInputs[0].value = 'printer-01'
modalInputs[0].dispatchEvent(new window.Event('input', { bubbles: true }))
clickByText(document.querySelector('.modal'), '确认分配')
await sleep(350)
const allocateCall = calls.find((c) => c.path.includes('/allocate/'))
assert(allocateCall && allocateCall.method === 'POST', '分配请求打到 allocate 接口')
assert(allocateCall.body.includes('printer-01'), '请求体带上主机名')

console.log('新建子网…')
clickByText(document, '子网')
await sleep(120)
assert(document.body.textContent.includes('使用率'), '切到子网页')
clickByText(document, '新建子网')
await sleep(120)
assert(document.querySelector('.modal'), '新建子网弹窗已打开')
const subnetInputs = document.querySelectorAll('.modal input')
subnetInputs[0].value = '10.20.3.0/24'
subnetInputs[0].dispatchEvent(new window.Event('input', { bubbles: true }))
clickByText(document.querySelector('.modal'), '创建')
await sleep(350)
const createCall = calls.find(
  (c) => c.path === '/api/assets/subnets/' && c.method === 'POST',
)
assert(createCall, '创建子网请求已发出')
assert(createCall.body.includes('10.20.3.0/24'), '请求体带上 CIDR')

console.log('编辑子网…')
clickByText(document, '编辑')
await sleep(120)
assert(document.querySelector('.modal'), '编辑弹窗已打开')
const editInputs = document.querySelectorAll('.modal input')
assert(editInputs[0].value === '10.20.1.0/24', '编辑弹窗回填了原网段')
clickByText(document.querySelector('.modal'), '保存')
await sleep(350)
const patchCall = calls.find((c) => c.method === 'PATCH')
assert(patchCall && patchCall.path.includes('/subnets/2/'), '保存走 PATCH 子网接口')

console.log('新建区域…')
clickByText(document, '新建区域')
await sleep(120)
assert(document.querySelector('.modal'), '新建区域弹窗已打开')
const zoneInputs = document.querySelectorAll('.modal input')
zoneInputs[0].value = '华东中心'
zoneInputs[0].dispatchEvent(new window.Event('input', { bubbles: true }))
zoneInputs[1].value = 'east'
zoneInputs[1].dispatchEvent(new window.Event('input', { bubbles: true }))
clickByText(document.querySelector('.modal'), '创建')
await sleep(350)
const zoneCall = calls.find((c) => c.path === '/api/assets/zones/' && c.method === 'POST')
assert(zoneCall && zoneCall.body.includes('华东中心'), '创建区域请求已发出')

console.log('区域筛选…')
const zoneSelect = [...document.querySelectorAll('.filters select')][0]
zoneSelect.value = '1'
zoneSelect.dispatchEvent(new window.Event('change', { bubbles: true }))
await sleep(300)
assert(zoneSelect.value === '1', '选择区域后不会被清空')
const zoneFilterCall = calls.filter((c) => c.path.includes('/api/assets/ips/?')).pop()
assert(zoneFilterCall && zoneFilterCall.path.includes('zone=1'), '按区域发起筛选请求')

console.log('子网筛选…')
clickByText(document, 'IP 资产')
await sleep(150)
const subnetSelect = [...document.querySelectorAll('.filters select')][1]
assert(subnetSelect, '存在子网下拉框')
subnetSelect.value = '2'
subnetSelect.dispatchEvent(new window.Event('change', { bubbles: true }))
await sleep(300)
assert(subnetSelect.value === '2', '选择子网后不会被清空')
const filtered = calls.filter((c) => c.path.includes('/api/assets/ips/?')).pop()
assert(filtered && filtered.path.includes('subnet=2'), '按子网发起筛选请求')

console.log('行内变更记录…')
clickByText(document, '历史')
await sleep(250)
assert(document.querySelector('.modal .timeline'), '历史弹窗已打开')
assert(document.querySelector('.modal').textContent.includes('分配'), '时间线显示动作')
assert(document.querySelector('.modal').textContent.includes('netadmin'), '时间线显示操作人')
const historyCall = calls.filter((c) => c.path.includes('/api/assets/history/')).pop()
assert(historyCall && historyCall.path.includes('address=10.20.1.1'), '按地址查询历史')
clickByText(document.querySelector('.modal'), '关闭')
await sleep(120)

console.log('保留 IP…')
clickByText(document, '保留 IP')
await sleep(120)
assert(document.querySelector('.modal'), '保留弹窗已打开')
const reserveInputs = document.querySelectorAll('.modal input')
reserveInputs[0].value = '10.20.1.100'
reserveInputs[0].dispatchEvent(new window.Event('input', { bubbles: true }))
clickByText(document.querySelector('.modal'), '确认保留')
await sleep(350)
const reserveCall = calls.find((c) => c.path.includes('/reserve/'))
assert(reserveCall && reserveCall.method === 'POST', '保留请求打到 reserve 接口')

console.log('\nSPA 冒烟测试全部通过')