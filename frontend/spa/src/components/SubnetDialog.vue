<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  zones: { type: Array, default: () => [] },
  subnet: { type: Object, default: null },
})
const emit = defineEmits(['submit', 'close'])

const editing = computed(() => Boolean(props.subnet))

const zoneId = ref(props.subnet?.zone_id ?? props.zones[0]?.id ?? '')
const cidr = ref(props.subnet?.cidr ?? '')
const gateway = ref(props.subnet?.gateway ?? '')
const vlan = ref(props.subnet?.vlan ?? '')
const purpose = ref(props.subnet?.purpose ?? '')

const canSubmit = computed(() => Boolean(zoneId.value) && Boolean(cidr.value.trim()))

function submit() {
  if (!canSubmit.value) return
  const body = {
    zone_id: zoneId.value,
    cidr: cidr.value.trim(),
    gateway: gateway.value.trim(),
    vlan_id: vlan.value,
    purpose: purpose.value.trim(),
  }
  if (props.subnet) body.id = props.subnet.id
  emit('submit', body)
}
</script>

<template>
  <div class="modal-mask" @click.self="$emit('close')">
    <div class="modal">
      <h2>{{ editing ? '编辑子网' : '新建子网' }}</h2>
      <p class="modal-sub">网段必须落在所选区域，且不能与同区域已有网段重叠。</p>

      <label>
        <span>网络区域</span>
        <select v-model="zoneId">
          <option v-for="zone in zones" :key="zone.id" :value="zone.id">{{ zone.zone }}</option>
        </select>
      </label>

      <label>
        <span>网段（CIDR）</span>
        <input v-model="cidr" placeholder="10.20.3.0/24" />
      </label>

      <label>
        <span>网关</span>
        <input v-model="gateway" placeholder="10.20.3.254（可选）" />
      </label>

      <label>
        <span>VLAN</span>
        <input v-model="vlan" placeholder="可选" />
      </label>

      <label>
        <span>用途</span>
        <input v-model="purpose" placeholder="办公网 / 服务器区" />
      </label>

      <div class="modal-actions">
        <button type="button" class="btn ghost" @click="$emit('close')">取消</button>
        <button type="button" class="btn primary" :disabled="!canSubmit" @click="submit">
          {{ editing ? '保存' : '创建' }}
        </button>
      </div>
    </div>
  </div>
</template>
