<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  subnets: { type: Array, default: () => [] },
  defaultSubnetId: { type: [Number, String], default: '' },
})
const emit = defineEmits(['submit', 'close'])

const subnetId = ref(props.defaultSubnetId || (props.subnets[0]?.id ?? ''))
const address = ref('')
const hostname = ref('')
const note = ref('')

const canSubmit = computed(() => Boolean(subnetId.value) && Boolean(address.value.trim()))

function submit() {
  if (!canSubmit.value) return
  emit('submit', {
    subnetId: subnetId.value,
    address: address.value.trim(),
    hostname: hostname.value.trim(),
    note: note.value.trim(),
  })
}
</script>

<template>
  <div class="modal-mask" @click.self="$emit('close')">
    <div class="modal">
      <h2>保留 IP</h2>
      <p class="modal-sub">用于 VIP、网关、打印机等固定地址，不会被自动分配。</p>

      <label>
        <span>子网</span>
        <select v-model="subnetId">
          <option v-for="subnet in subnets" :key="subnet.id" :value="subnet.id">
            {{ subnet.zone }} · {{ subnet.cidr }}
          </option>
        </select>
      </label>

      <label>
        <span>IP 地址</span>
        <input v-model="address" placeholder="10.20.1.100" />
      </label>

      <label>
        <span>主机名 / 用途</span>
        <input v-model="hostname" placeholder="核心网关" />
      </label>

      <label>
        <span>备注</span>
        <input v-model="note" placeholder="可选" />
      </label>

      <div class="modal-actions">
        <button type="button" class="btn ghost" @click="$emit('close')">取消</button>
        <button type="button" class="btn primary" :disabled="!canSubmit" @click="submit">
          确认保留
        </button>
      </div>
    </div>
  </div>
</template>
