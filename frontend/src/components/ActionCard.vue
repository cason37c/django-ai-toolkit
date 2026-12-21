<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  action: { type: Object, required: true },
  disabled: { type: Boolean, default: false },
})
const emit = defineEmits(['decide'])

const decided = ref(false)

const labelMap = computed(() => {
  const map = {}
  for (const field of props.action.fields || []) {
    map[field.key] = field.label || field.key
  }
  return map
})

const rows = computed(() =>
  Object.entries(props.action.args || {}).map(([key, value]) => [
    labelMap.value[key] || key,
    value,
  ]),
)

const riskLabel = computed(() => {
  if (props.action.risk === 'high') return '高危'
  if (props.action.risk === 'medium') return '写操作'
  return '低风险'
})

function formatValue(value) {
  if (value === null || value === undefined || value === '') return '（空）'
  if (typeof value === 'object') return JSON.stringify(value, null, 2)
  return String(value)
}

function choose(approved) {
  if (decided.value) return
  decided.value = true
  emit('decide', { action: props.action, approved })
}
</script>

<template>
  <div :class="['aia-action', action.risk === 'high' ? 'is-danger' : '']">
    <div class="aia-action__head">
      <span class="aia-action__badge">{{ riskLabel }}</span>
      <strong>{{ action.title }}</strong>
    </div>
    <div v-if="action.context" class="aia-action__context">
      <div v-if="action.context.title" class="aia-action__target">{{ action.context.title }}</div>
      <div v-if="action.context.subtitle" class="aia-action__subtitle">{{ action.context.subtitle }}</div>
      <table v-if="action.context.fields && action.context.fields.length" class="aia-action__args aia-action__context-fields">
        <tbody>
          <tr v-for="field in action.context.fields" :key="field.key">
            <th>{{ field.label }}</th>
            <td><pre>{{ formatValue(field.value) }}</pre></td>
          </tr>
        </tbody>
      </table>
    </div>
    <p class="aia-action__hint">请核对要执行的操作，确认后才会真正执行：</p>
    <table v-if="rows.length" class="aia-action__args">
      <tbody>
        <tr v-for="[label, value] in rows" :key="label">
          <th>{{ label }}</th>
          <td><pre>{{ formatValue(value) }}</pre></td>
        </tr>
      </tbody>
    </table>
    <div class="aia-action__buttons">
      <button class="aia-btn aia-btn--primary" type="button" :disabled="decided || disabled" @click="choose(true)">
        确认执行
      </button>
      <button class="aia-btn" type="button" :disabled="decided || disabled" @click="choose(false)">
        取消
      </button>
    </div>
  </div>
</template>
