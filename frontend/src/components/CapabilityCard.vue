<script setup>
defineProps({
  groups: { type: Array, required: true },
  scope: { type: String, default: 'assistant' },
})
</script>

<template>
  <div class="aia-caps">
    <div class="aia-caps__head">
      {{ scope === 'assistant' ? '我可以帮你执行这些操作' : '后台现有功能' }}
    </div>
    <div v-for="group in groups" :key="group.module" class="aia-caps__group">
      <div class="aia-caps__module">{{ group.module }}</div>
      <ul>
        <li v-for="tool in group.tools" :key="tool.name">
          <span :class="['aia-tag', tool.kind === 'query' ? 'is-query' : 'is-action']">
            {{ tool.kind_label }}
          </span>
          <span class="aia-caps__title">{{ tool.title }}</span>
        </li>
      </ul>
    </div>
  </div>
</template>
