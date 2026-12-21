<script setup>
import { computed } from 'vue'

import ActionCard from './ActionCard.vue'
import CapabilityCard from './CapabilityCard.vue'
import { renderMarkdown } from '../markdown'
import { RawJsonCard, uiRegistry } from '../ui/registry'

const props = defineProps({
  message: { type: Object, required: true },
})
defineEmits(['decide'])

const rendered = computed(() => renderMarkdown(props.message.content))

const meta = computed(() => {
  const parts = []
  const tools = props.message.tools || []
  if (tools.length) parts.push(`${tools.length} 次调用`)
  if (props.message.elapsed) parts.push(`${props.message.elapsed.toFixed(1)}s`)
  return parts.join(' · ')
})

function toggleArgs(tool) {
  tool.expanded = !tool.expanded
}

function fieldLabel(tool, key) {
  const field = (tool.fields || []).find((item) => item.key === key)
  return field?.label || key
}

function formatValue(value) {
  if (value === null || value === undefined || value === '') return '（空）'
  if (typeof value === 'object') return JSON.stringify(value, null, 2)
  return String(value)
}

function argRows(tool) {
  return Object.entries(tool.args || {}).map(([key, value]) => ({
    key,
    label: fieldLabel(tool, key),
    value: formatValue(value),
  }))
}
</script>

<template>
  <div :class="['aia-msg', `aia-msg--${message.role}`]">
    <div v-if="message.role === 'user'" class="aia-bubble aia-bubble--user">
      {{ message.content }}
    </div>

    <div v-else class="aia-bubble aia-bubble--bot">
      <div
        v-for="tool in message.tools"
        :key="tool.callId"
        :class="['aia-tool', tool.status === 'failed' ? 'is-failed' : '']"
      >
        <div class="aia-tool__row" @click="toggleArgs(tool)">
          <span :class="['aia-tool__dot', `is-${tool.status}`]"></span>
          <span class="aia-tool__title">{{ tool.title }}</span>
          <span class="aia-tool__summary">{{ tool.summary || '执行中…' }}</span>
          <span v-if="tool.latencyMs" class="aia-tool__ms">{{ tool.latencyMs }}ms</span>
        </div>
        <div v-if="tool.expanded" class="aia-tool__args">
          <div v-for="arg in argRows(tool)" :key="arg.key" class="aia-tool__arg">
            <span class="aia-tool__arg-label">{{ arg.label }}</span>
            <span class="aia-tool__arg-value">{{ arg.value }}</span>
          </div>
          <span v-if="!argRows(tool).length">这次调用没有额外参数</span>
        </div>
      </div>

      <template v-for="(ui, index) in message.uis" :key="index">
        <component v-if="uiRegistry[ui.type]" :is="uiRegistry[ui.type]" v-bind="ui.props" />
        <RawJsonCard v-else :data="ui" />
      </template>

      <div v-if="message.content" class="aia-text" v-html="rendered"></div>
      <span v-if="message.streaming" class="aia-cursor"></span>

      <CapabilityCard
        v-if="message.capabilities && message.capabilities.length"
        :groups="message.capabilities"
        :scope="message.capabilityScope"
      />

      <ActionCard
        v-if="message.action"
        :action="message.action"
        :disabled="message.action.resolved"
        @decide="$emit('decide', $event)"
      />

      <div v-if="message.error" class="aia-inline-error">{{ message.error }}</div>

      <div v-if="meta" class="aia-msg__meta">{{ meta }}</div>
    </div>
  </div>
</template>
