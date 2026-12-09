<script setup>
import { ref } from 'vue'

const emit = defineEmits(['submit'])
const username = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  if (busy.value) return
  error.value = ''
  busy.value = true
  try {
    emit('submit', { username: username.value.trim(), password: password.value })
  } finally {
    busy.value = false
  }
}

function showError(message) {
  error.value = message
}

defineExpose({ showError })
</script>

<template>
  <div class="login-wrap">
    <form class="login-card" @submit.prevent="submit">
      <h1>网络资产管理</h1>
      <p class="login-sub">IP 分配 · 子网规划 · 区域管理</p>

      <label>
        <span>用户名</span>
        <input v-model="username" autocomplete="username" required />
      </label>
      <label>
        <span>密码</span>
        <input v-model="password" type="password" autocomplete="current-password" required />
      </label>

      <p v-if="error" class="login-error">{{ error }}</p>

      <button type="submit" :disabled="busy">
        {{ busy ? '登录中…' : '登录' }}
      </button>
    </form>
  </div>
</template>
