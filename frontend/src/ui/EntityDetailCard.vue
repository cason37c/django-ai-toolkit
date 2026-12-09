<script setup>
defineProps({
  title: { type: String, default: '' },
  subtitle: { type: String, default: '' },
  fields: { type: Array, default: () => [] },
  admin_url: { type: String, default: '' },
})
</script>

<template>
  <div class="aia-card">
    <header class="aia-card__head">
      <span>
        <strong>{{ title }}</strong>
        <span v-if="subtitle" class="aia-card__meta">{{ subtitle }}</span>
      </span>
      <a v-if="admin_url" class="aia-card__link" :href="admin_url" target="_blank" rel="noopener">
        在后台打开 ↗
      </a>
    </header>
    <dl class="aia-fields">
      <template v-for="field in fields" :key="field.key">
        <dt>{{ field.label }}</dt>
        <dd>{{ field.value }}</dd>
      </template>
    </dl>
  </div>
</template>
