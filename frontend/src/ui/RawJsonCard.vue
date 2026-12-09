<script setup>
import { computed } from 'vue'

const props = defineProps({
  data: { type: Object, default: () => ({}) },
})

const text = computed(() => JSON.stringify(props.data, null, 2))
</script>

<template>
  <details class="aia-raw">
    <summary>原始数据</summary>
    <pre>{{ text }}</pre>
  </details>
</template>
