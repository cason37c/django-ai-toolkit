<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  subnets: { type: Array, default: () => [] },
  defaultSubnetId: { type: [Number, String], default: '' },
})
const emit = defineEmits(['submit', 'close'])

const subnetId = ref(props.defaultSubnetId || (props.subnets[0]?.id ?? ''))
const hostname = ref('')
const note = ref('')
const busy = ref(false)

watch(
  () => props.subnets,
  (rows) => {
    if (!subnetId.value && rows.length) subnetId.value = rows[0].id
  },
)

const current = computed(() => props.subnets.find((s) => String(s.id) === String(subnetId.value)))

function submit() {
  if (busy.value || !subnetId.value) return
  busy.value = true
  emit('submit', {
    subnetId: subnetId.value,
    hostname: hostname.value.trim(),
    note: note.value.trim(),
  })
  setTimeout(() => (busy.value = false), 400)
}
</script>

<template>
  <div class="modal-mask" @click.self="$emit('close')">
    <div class="modal">
      <h2>分配 IP</h2>
      <p class="modal-sub">地址由服务端从子网中挑选，避免冲突。</p>

      <label>
        <span>子网</span>
        <select v-model="subnetId">
          <option v-for="subnet in subnets" :key="subnet.id" :value="subnet.id">
            {{ subnet.zone }} · {{ subnet.cidr }}
            {{ subnet.purpose ? '（' + subnet.purpose + '）' : '' }}
          </option>
        </select>
      </label>

      <p v-if="current" class="modal-hint">
        已用 {{ current.used }} / {{ current.total }}，剩余 {{ current.total - current.used }}
      </p>

      <label>
        <span>主机名</span>
        <input v-model="hostname" placeholder="例如 printer-01" />
      </label>

      <label>
        <span>备注</span>
        <input v-model="note" placeholder="可选" />
      </label>

      <div class="modal-actions">
        <button type="button" class="btn ghost" @click="$emit('close')">取消</button>
        <button type="button" class="btn primary" :disabled="busy" @click="submit">
          {{ busy ? '分配中…' : '确认分配' }}
        </button>
      </div>
    </div>
  </div>
</template>
