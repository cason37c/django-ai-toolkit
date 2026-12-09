<script setup>
defineProps({
  title: { type: String, default: '' },
  model: { type: String, default: '' },
  count: { type: Number, default: 0 },
  page: { type: Number, default: 1 },
  pages: { type: Number, default: 1 },
  columns: { type: Array, default: () => [] },
  rows: { type: Array, default: () => [] },
  admin_url: { type: String, default: '' },
})
</script>

<template>
  <div class="aia-card">
    <header class="aia-card__head">
      <span>
        <strong>{{ title }}</strong>
        <span class="aia-card__meta">{{ model }} · 共 {{ count }} 条</span>
      </span>
      <a v-if="admin_url" class="aia-card__link" :href="admin_url" target="_blank" rel="noopener">
        在后台打开 ↗
      </a>
    </header>

    <div v-if="rows.length" class="aia-card__scroll">
      <table class="aia-table">
        <thead>
          <tr>
            <th v-for="col in columns" :key="col.key">{{ col.label }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="row.id">
            <td v-for="col in columns" :key="col.key">{{ row.cells[col.key] }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-else class="aia-card__empty">没有匹配的记录</div>

    <footer v-if="pages > 1" class="aia-card__foot">第 {{ page }} / {{ pages }} 页</footer>
  </div>
</template>
