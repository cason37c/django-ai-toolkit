<script setup>
defineProps({
  title: { type: String, default: '' },
  subtitle: { type: String, default: '' },
  changes: { type: Array, default: () => [] },
  admin_url: { type: String, default: '' },
})
</script>

<template>
  <div class="aia-card">
    <header class="aia-card__head">
      <span>
        <strong>{{ title }}</strong>
        <span class="aia-card__meta">{{ subtitle }} · 已修改 {{ changes.length }} 个字段</span>
      </span>
      <a v-if="admin_url" class="aia-card__link" :href="admin_url" target="_blank" rel="noopener">
        在后台查看 ↗
      </a>
    </header>
    <table v-if="changes.length" class="aia-diff">
      <tbody>
        <tr v-for="change in changes" :key="change.label">
          <th>{{ change.label }}</th>
          <td class="old">{{ change.before }}</td>
          <td class="arrow">→</td>
          <td class="new">{{ change.after }}</td>
        </tr>
      </tbody>
    </table>
    <div v-else class="aia-card__empty">没有字段发生变化</div>
  </div>
</template>
