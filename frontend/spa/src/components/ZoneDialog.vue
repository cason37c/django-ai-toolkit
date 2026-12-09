<script setup>
import { computed, ref } from 'vue'

const emit = defineEmits(['submit', 'close'])

const name = ref('')
const code = ref('')
const kind = ref('physical')
const description = ref('')

const canSubmit = computed(() => Boolean(name.value.trim()) && Boolean(code.value.trim()))

function submit() {
  if (!canSubmit.value) return
  emit('submit', {
    name: name.value.trim(),
    code: code.value.trim(),
    kind: kind.value,
    description: description.value.trim(),
  })
}
</script>

<template>
  <div class="modal-mask" @click.self="$emit('close')">
    <div class="modal">
      <h2>新建网络区域</h2>
      <p class="modal-sub">例如「南方中心」「北方中心」，代表一个隔离域。</p>

      <label>
        <span>区域名称</span>
        <input v-model="name" placeholder="南方中心" />
      </label>

      <label>
        <span>区域编码</span>
        <input v-model="code" placeholder="south（英文或拼音）" />
      </label>

      <label>
        <span>类型</span>
        <select v-model="kind">
          <option value="physical">物理隔离域</option>
          <option value="logical">逻辑隔离域</option>
        </select>
      </label>

      <label>
        <span>说明</span>
        <input v-model="description" placeholder="可选" />
      </label>

      <div class="modal-actions">
        <button type="button" class="btn ghost" @click="$emit('close')">取消</button>
        <button type="button" class="btn primary" :disabled="!canSubmit" @click="submit">
          创建
        </button>
      </div>
    </div>
  </div>
</template>
