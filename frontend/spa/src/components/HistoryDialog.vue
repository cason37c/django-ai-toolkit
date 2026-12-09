<script setup>
defineProps({
  address: { type: String, default: '' },
  rows: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
})
defineEmits(['close'])

const TONES = {
  allocate: 'ok',
  release: 'muted',
  reserve: 'warn',
  update: 'info',
}

function tone(row) {
  return TONES[row.action_code] || 'muted'
}

function when(value) {
  return value ? value.slice(0, 16).replace('T', ' ') : '—'
}
</script>

<template>
  <div class="modal-mask" @click.self="$emit('close')">
    <div class="modal modal-wide">
      <h2>变更记录</h2>
      <p class="modal-sub"><span class="mono">{{ address }}</span> 的分配 / 回收 / 保留轨迹</p>

      <div class="timeline">
        <div v-for="row in rows" :key="row.id" class="timeline__item">
          <span :class="['badge', tone(row)]">{{ row.action }}</span>
          <div class="timeline__body">
            <div class="timeline__head">
              <strong>{{ row.hostname || '未命名' }}</strong>
              <span class="muted">{{ when(row.created_at) }}</span>
            </div>
            <p class="timeline__meta">
              操作人：{{ row.user }}
              <template v-if="row.note"> · {{ row.note }}</template>
              <template v-if="row.subnet"> · {{ row.subnet }}</template>
            </p>
          </div>
        </div>

        <p v-if="!rows.length" class="empty">
          {{ loading ? '加载中…' : '这个地址还没有变更记录' }}
        </p>
      </div>

      <div class="modal-actions">
        <button type="button" class="btn ghost" @click="$emit('close')">关闭</button>
      </div>
    </div>
  </div>
</template>
