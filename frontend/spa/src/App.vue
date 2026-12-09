<script setup>
import { nextTick, onMounted, ref, watch } from 'vue'

import { mountAiAssistant } from '../../src/main.js'
import { assetsApi, clearSession, getToken, getUser, login, refreshSession } from './api'
import AllocateDialog from './components/AllocateDialog.vue'
import HistoryDialog from './components/HistoryDialog.vue'
import ImportDialog from './components/ImportDialog.vue'
import IpTable from './components/IpTable.vue'
import LoginPanel from './components/LoginPanel.vue'
import ReserveDialog from './components/ReserveDialog.vue'
import SubnetDialog from './components/SubnetDialog.vue'
import SubnetTable from './components/SubnetTable.vue'
import ZoneDialog from './components/ZoneDialog.vue'

const authed = ref(Boolean(getToken()))
const user = ref(getUser())
const tab = ref('ip')

const zones = ref([])
const subnets = ref([])
const ips = ref([])
const zoneId = ref('')
const subnetId = ref('')
const keyword = ref('')

const caps = ref({
  can_allocate: false,
  can_manage_zone: false,
  can_manage_subnet: false,
})

const loading = ref(false)
const error = ref('')
const toast = ref('')
const showAllocate = ref(false)
const showReserve = ref(false)
const showImport = ref(false)
const showZone = ref(false)
const showHistory = ref(false)
const historyAddress = ref('')
const historyRows = ref([])
const historyLoading = ref(false)
const showSubnet = ref(false)
const editingSubnet = ref(null)

const page = ref(1)
const pages = ref(1)
const total = ref(0)
const pageSize = 20

const loginPanel = ref(null)
const aiHost = ref(null)
let aiMounted = false

// ---------------------------------------------------------------------------
function flash(message) {
  toast.value = message
  setTimeout(() => {
    if (toast.value === message) toast.value = ''
  }, 3200)
}

async function guard(task) {
  error.value = ''
  loading.value = true
  try {
    await task()
  } catch (err) {
    error.value = err.message || String(err)
    if (String(err.message).includes('登录已过期')) {
      authed.value = false
    }
  } finally {
    loading.value = false
  }
}

async function loadZones() {
  const payload = await assetsApi.zones()
  zones.value = payload.data.rows
}

async function loadSubnets() {
  const payload = await assetsApi.subnets()
  subnets.value = payload.data.rows
}

async function loadIps() {
  const payload = await assetsApi.ips({
    zone: zoneId.value,
    subnet: subnetId.value,
    q: keyword.value,
    page: page.value,
    page_size: pageSize,
  })
  ips.value = payload.data.rows
  total.value = payload.data.count
  pages.value = payload.data.pages
}

async function openHistory(row) {
  historyAddress.value = row.address
  historyRows.value = []
  showHistory.value = true
  historyLoading.value = true
  try {
    const payload = await assetsApi.history({ address: row.address, limit: 50 })
    historyRows.value = payload.data.rows
  } catch (err) {
    error.value = err.message || String(err)
  } finally {
    historyLoading.value = false
  }
}

async function loadMe() {
  const payload = await assetsApi.me()
  caps.value = payload.data
  if (payload.data.username) user.value = payload.data.username
}

async function loadAll() {
  await guard(async () => {
    await Promise.all([loadMe(), loadZones(), loadSubnets()])
    await loadIps()
  })
}

// ---------------------------------------------------------------------------
async function onLogin({ username, password }) {
  try {
    await login(username, password)
    user.value = username
    authed.value = true
    await loadAll()
  } catch (err) {
    loginPanel.value?.showError(err.message)
  }
}

function logout() {
  clearSession()
  authed.value = false
  zoneId.value = ''
  subnetId.value = ''
  keyword.value = ''
  zones.value = []
  subnets.value = []
  ips.value = []
  caps.value = { can_allocate: false, can_manage_zone: false, can_manage_subnet: false }
}

async function createZone(form) {
  await guard(async () => {
    const payload = await assetsApi.createZone(form)
    showZone.value = false
    flash(`已创建区域 ${payload.data.zone}`)
    await Promise.all([loadZones(), loadSubnets()])
  })
}

async function createSubnet(form) {
  await guard(async () => {
    const payload = form.id
      ? await assetsApi.updateSubnet(form.id, form)
      : await assetsApi.createSubnet(form)
    showSubnet.value = false
    editingSubnet.value = null
    flash(payload.message || `已保存 ${payload.data.cidr}`)
    await Promise.all([loadZones(), loadSubnets(), loadIps()])
  })
}

function openCreateSubnet() {
  editingSubnet.value = null
  showSubnet.value = true
}

function openEditSubnet(subnet) {
  editingSubnet.value = subnet
  showSubnet.value = true
}

function closeSubnetDialog() {
  showSubnet.value = false
  editingSubnet.value = null
}

async function removeSubnet(subnet) {
  if (!window.confirm(`确定删除子网 ${subnet.cidr}？`)) return
  await guard(async () => {
    await assetsApi.deleteSubnet(subnet.id)
    flash(`已删除子网 ${subnet.cidr}`)
    await Promise.all([loadZones(), loadSubnets(), loadIps()])
  })
}

async function gotoPage(target) {
  if (target < 1 || target > pages.value || target === page.value) return
  page.value = target
  await guard(loadIps)
}

function openAllocate() {
  showAllocate.value = true
}

async function submitReserve({ subnetId: target, address, hostname, note }) {
  await guard(async () => {
    const payload = await assetsApi.reserve(target, { address, hostname, note })
    showReserve.value = false
    flash(payload.message || `已保留 ${payload.data.ip}`)
    await Promise.all([loadSubnets(), loadIps()])
  })
}

async function submitImport({ subnetId: target, csv }) {
  await guard(async () => {
    const payload = await assetsApi.importIps(target, csv)
    showImport.value = false
    const data = payload.data
    flash(`导入 ${data.imported} 条${data.skipped.length ? `，跳过 ${data.skipped.length} 条` : ''}`)
    await Promise.all([loadSubnets(), loadIps()])
  })
}

function contextSummary() {
  const zoneName = zones.value.find((z) => String(z.id) === String(zoneId.value))?.zone
  const subnetCidr = subnets.value.find((s) => String(s.id) === String(subnetId.value))?.cidr
  const parts = []
  if (tab.value === 'ip') parts.push('正在看 IP 资产列表')
  if (tab.value === 'subnet') parts.push('正在看子网列表')
  if (tab.value === 'history') parts.push('正在看变更记录')
  if (zoneName) parts.push(`区域：${zoneName}`)
  if (subnetCidr) parts.push(`子网：${subnetCidr}`)
  if (keyword.value) parts.push(`关键词：${keyword.value}`)
  return parts.join('；')
}

async function submitAllocate({ subnetId: target, hostname, note }) {
  await guard(async () => {
    const payload = await assetsApi.allocate(target, { hostname, note })
    showAllocate.value = false
    flash(`已分配 ${payload.data.ip} 给 ${payload.data.hostname || '未命名主机'}`)
    await Promise.all([loadSubnets(), loadIps()])
  })
}

async function release(row) {
  if (!window.confirm(`确定回收 ${row.address}${row.hostname ? '（' + row.hostname + '）' : ''}？`)) {
    return
  }
  await guard(async () => {
    await assetsApi.release(row.id)
    flash(`已回收 ${row.address}`)
    await Promise.all([loadSubnets(), loadIps()])
  })
}

// ---------------------------------------------------------------------------
function mountAi() {
  if (aiMounted || !aiHost.value) return
  aiMounted = true
  mountAiAssistant(aiHost.value, {
    apiBase: '/api/ai',
    surface: 'app',
    title: 'AI 助手',
    chatUrl: '/api/ai/chat/',
    capabilitiesUrl: '/api/ai/capabilities/',
    confirmUrlTemplate: '/api/ai/actions/{id}/confirm/',
    rejectUrlTemplate: '/api/ai/actions/{id}/reject/',
    getToken: () => getToken(),
    refresh: refreshSession,
    getPageContext: () => ({ page: 'ipam', summary: contextSummary() }),
    user: { username: user.value },
  })
}

watch(authed, async (value) => {
  if (value) {
    await nextTick()
    mountAi()
  }
})

watch(zoneId, async () => {
  if (!authed.value) return
  await guard(async () => {
    if (!zoneId.value) {
      await loadSubnets()
    } else {
      const payload = await assetsApi.subnets()
      subnets.value = payload.data.rows.filter((s) => String(s.zone_id) === String(zoneId.value))
    }
    // 换区域后原来的子网可能不在列表里了，清空选择
    subnetId.value = ''
    page.value = 1
    await loadIps()
  })
})

// 单独监听子网：只刷新列表，绝不能反过来清空 subnetId
watch(subnetId, async () => {
  if (!authed.value) return
  page.value = 1
  await guard(loadIps)
})

async function searchIps() {
  page.value = 1
  await guard(loadIps)
}

onMounted(async () => {
  if (authed.value) {
    await loadAll()
    await nextTick()
    mountAi()
  }
})
</script>

<template>
  <div v-if="!authed" class="app-shell">
    <LoginPanel ref="loginPanel" @submit="onLogin" />
  </div>

  <div v-else class="app-shell">
    <header class="topbar">
      <div class="brand">
        <span class="brand-mark">IP</span>
        <div>
          <h1>网络资产管理</h1>
          <p>IP 分配 · 子网规划 · 区域概览</p>
        </div>
      </div>
      <div class="topbar-right">
        <span class="who">{{ user }}</span>
        <button class="btn ghost small" type="button" @click="logout">退出</button>
      </div>
    </header>

    <div class="toolbar">
      <div class="tabs">
        <button :class="['tab', tab === 'ip' ? 'active' : '']" @click="tab = 'ip'">IP 资产</button>
        <button :class="['tab', tab === 'subnet' ? 'active' : '']" @click="tab = 'subnet'">子网</button>
      </div>

      <div class="filters">
        <select v-model="zoneId">
          <option value="">全部区域</option>
          <option v-for="zone in zones" :key="zone.id" :value="zone.id">{{ zone.zone }}</option>
        </select>

        <select v-if="tab === 'ip'" v-model="subnetId">
          <option value="">全部子网</option>
          <option v-for="subnet in subnets" :key="subnet.id" :value="subnet.id">
            {{ subnet.cidr }}
          </option>
        </select>

        <input
          v-if="tab === 'ip'"
          v-model="keyword"
          placeholder="搜索 IP / 主机名"
          @keyup.enter="searchIps"
        />

        <button
          v-if="tab === 'ip' && caps.can_allocate"
          class="btn primary"
          type="button"
          @click="openAllocate"
        >
          分配 IP
        </button>

        <button
          v-if="tab === 'ip' && caps.can_allocate"
          class="btn"
          type="button"
          @click="showReserve = true"
        >
          保留 IP
        </button>

        <button
          v-if="tab === 'ip' && caps.can_allocate"
          class="btn"
          type="button"
          @click="showImport = true"
        >
          批量导入
        </button>

        <template v-if="tab === 'subnet'">
          <button
            v-if="caps.can_manage_zone"
            class="btn"
            type="button"
            @click="showZone = true"
          >
            新建区域
          </button>
          <button
            v-if="caps.can_manage_subnet"
            class="btn primary"
            type="button"
            @click="openCreateSubnet"
          >
            新建子网
          </button>
        </template>
      </div>
    </div>

    <p v-if="error" class="banner error">{{ error }}</p>
    <p v-if="toast" class="banner ok">{{ toast }}</p>

    <main class="content">
      <IpTable
        v-if="tab === 'ip'"
        :rows="ips"
        :loading="loading"
        :can-release="caps.can_allocate"
        @release="release"
        @history="openHistory"
      />
      <SubnetTable
        v-else-if="tab === 'subnet'"
        :rows="subnets"
        :loading="loading"
        :can-manage="caps.can_manage_subnet"
        @edit="openEditSubnet"
        @delete="removeSubnet"
      />


      <div v-if="tab === 'ip' && total > 0" class="pager">
        <span class="muted">共 {{ total }} 条</span>
        <div class="pager-actions">
          <button class="btn ghost small" :disabled="page <= 1" @click="gotoPage(page - 1)">
            上一页
          </button>
          <span class="pager-text">{{ page }} / {{ pages }}</span>
          <button
            class="btn ghost small"
            :disabled="page >= pages"
            @click="gotoPage(page + 1)"
          >
            下一页
          </button>
        </div>
      </div>
    </main>

    <AllocateDialog
      v-if="showAllocate"
      :subnets="subnets"
      :default-subnet-id="subnetId"
      @submit="submitAllocate"
      @close="showAllocate = false"
    />

    <ZoneDialog v-if="showZone" @submit="createZone" @close="showZone = false" />

    <ReserveDialog
      v-if="showReserve"
      :subnets="subnets"
      :default-subnet-id="subnetId"
      @submit="submitReserve"
      @close="showReserve = false"
    />

    <ImportDialog
      v-if="showImport"
      :subnets="subnets"
      :default-subnet-id="subnetId"
      @submit="submitImport"
      @close="showImport = false"
    />

    <HistoryDialog
      v-if="showHistory"
      :address="historyAddress"
      :rows="historyRows"
      :loading="historyLoading"
      @close="showHistory = false"
    />

    <SubnetDialog
      v-if="showSubnet"
      :zones="zones"
      :subnet="editingSubnet"
      @submit="createSubnet"
      @close="closeSubnetDialog"
    />

    <div id="ai-admin-root" ref="aiHost"></div>
  </div>
</template>
