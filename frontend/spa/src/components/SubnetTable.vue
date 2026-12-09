<script setup>
defineProps({
  rows: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  canManage: { type: Boolean, default: false },
})
defineEmits(['edit', 'delete'])

function barColor(percent) {
  if (percent >= 90) return '#dc2626'
  if (percent >= 70) return '#d97706'
  return '#2563eb'
}
</script>

<template>
  <div class="table-wrap">
    <table class="data-table">
      <thead>
        <tr>
          <th>网段</th>
          <th>区域</th>
          <th>VLAN</th>
          <th>网关</th>
          <th>用途</th>
          <th>使用率</th>
          <th v-if="canManage">操作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="row.id">
          <td class="mono">{{ row.cidr }}</td>
          <td>{{ row.zone }}</td>
          <td>{{ row.vlan || '—' }}</td>
          <td class="mono">{{ row.gateway || '—' }}</td>
          <td>{{ row.purpose || '—' }}</td>
          <td>
            <div class="usage">
              <div class="usage-bar">
                <div
                  class="usage-fill"
                  :style="{ width: row.percent + '%', background: barColor(row.percent) }"
                ></div>
              </div>
              <span class="usage-text">{{ row.used }} / {{ row.total }}（{{ row.percent }}%）</span>
            </div>
          </td>
          <td v-if="canManage">
            <button class="link-btn" type="button" @click="$emit('edit', row)">编辑</button>
            <button class="link-btn danger" type="button" @click="$emit('delete', row)">删除</button>
          </td>
        </tr>
        <tr v-if="!rows.length">
          <td :colspan="canManage ? 7 : 6" class="empty">
            {{ loading ? '加载中…' : '还没有子网' }}
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
