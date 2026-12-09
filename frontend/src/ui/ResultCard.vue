<script setup>
import { computed } from 'vue'

const props = defineProps({
  title: { type: String, default: '' },
  object_label: { type: String, default: '' },
  model: { type: String, default: '' },
  affected: { type: Number, default: null },
  admin_url: { type: String, default: '' },
  tone: { type: String, default: 'action' },
})

const icon = computed(() => {
  if (props.tone === 'created') return '✓'
  if (props.tone === 'deleted') return '🗑'
  return '⚡'
})

const hint = computed(() => {
  if (props.tone === 'created') return `已创建${props.model || '记录'}`
  if (props.tone === 'deleted') return `已删除${props.model || '记录'}`
  return props.affected != null ? `影响 ${props.affected} 条记录` : '已执行'
})
</script>

<template>
  <div :class="['aia-result', `is-${tone}`]">
    <span class="aia-result__icon">{{ icon }}</span>
    <div class="aia-result__body">
      <div class="aia-result__title">{{ object_label || title }}</div>
      <div class="aia-result__hint">{{ hint }}</div>
    </div>
    <a v-if="admin_url" class="aia-card__link" :href="admin_url" target="_blank" rel="noopener">
      查看 ↗
    </a>
  </div>
</template>
