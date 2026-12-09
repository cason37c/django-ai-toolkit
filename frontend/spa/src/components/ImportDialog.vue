<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  subnets: { type: Array, default: () => [] },
  defaultSubnetId: { type: [Number, String], default: '' },
})
const emit = defineEmits(['submit', 'close'])

const subnetId = ref(props.defaultSubnetId || (props.subnets[0]?.id ?? ''))
const csv = ref('')
const fileName = ref('')

const canSubmit = computed(() => Boolean(subnetId.value) && Boolean(csv.value.trim()))

function pickFile(event) {
  const file = event.target.files?.[0]
  if (!file) return
  fileName.value = file.name
  const reader = new FileReader()
  reader.onload = () => {
    csv.value = String(reader.result || '')
  }
  reader.readAsText(file, 'utf-8')
}

function submit() {
  if (!canSubmit.value) return
  emit('submit', { subnetId: subnetId.value, csv: csv.value })
}
</script>

<template>
  <div class="modal-mask" @click.self="$emit('close')">
    <div class="modal modal-wide">
      <h2>批量导入 IP</h2>
      <p class="modal-sub">
        每行 <code>地址,主机名,备注</code>；空行和 # 开头的行会跳过，表头可有可无。
      </p>

      <label>
        <span>子网</span>
        <select v-model="subnetId">
          <option v-for="subnet in subnets" :key="subnet.id" :value="subnet.id">
            {{ subnet.zone }} · {{ subnet.cidr }}
          </option>
        </select>
      </label>

      <label>
        <span>CSV 文件</span>
        <input type="file" accept=".csv,.txt" @change="pickFile" />
        <small v-if="fileName" class="muted">已读取 {{ fileName }}</small>
      </label>

      <label>
        <span>或直接粘贴</span>
        <textarea v-model="csv" rows="6" placeholder="10.20.1.10,app-10,业务应用&#10;10.20.1.11,app-11"></textarea>
      </label>

      <div class="modal-actions">
        <button type="button" class="btn ghost" @click="$emit('close')">取消</button>
        <button type="button" class="btn primary" :disabled="!canSubmit" @click="submit">
          开始导入
        </button>
      </div>
    </div>
  </div>
</template>
