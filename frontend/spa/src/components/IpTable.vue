<script setup>
defineProps({
  rows: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  canRelease: { type: Boolean, default: false },
})
defineEmits(['release', 'history'])

const COLORS = {
  allocated: 'ok',
  reserved: 'warn',
  conflict: 'danger',
  available: 'muted',
}

function tone(row) {
  return COLORS[row.status_code] || 'muted'
}
</script>

<template>
  <div class="table-wrap">
    <table class="data-table">
      <thead>
        <tr>
          <th>IP 地址</th>
          <th>子网</th>
          <th>区域</th>
          <th>状态</th>
          <th>主机名</th>
          <th>分配时间</th>
          <th>操作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="row.id">
          <td class="mono">{{ row.address }}</td>
          <td class="mono">{{ row.subnet }}</td>
          <td>{{ row.zone }}</td>
          <td><span :class="['badge', tone(row)]">{{ row.status }}</span></td>
          <td>{{ row.hostname || '—' }}</td>
          <td class="muted">{{ row.allocated_at ? row.allocated_at.slice(0, 16).replace('T', ' ') : '—' }}</td>
          <td>
            <button class="link-btn" type="button" @click="$emit('history', row)">历史</button>
            <button
              v-if="canRelease"
              class="link-btn danger"
              type="button"
              @click="$emit('release', row)"
            >
              回收
            </button>
          </td>
        </tr>
        <tr v-if="!rows.length">
          <td colspan="7" class="empty">{{ loading ? '加载中…' : '没有匹配的 IP' }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
