<template>
  <div class="new-check">
    <h2>新建安全检查</h2>
    <div class="form-card">
      <div class="form-group">
        <label>配置文本</label>
        <textarea v-model="configText" rows="15" placeholder="粘贴设备配置文本..."></textarea>
      </div>
      <div class="form-row">
        <div class="form-group">
          <label>设备类型</label>
          <select v-model="deviceType">
            <option value="">自动识别</option>
            <option v-for="(label, val) in deviceTypes" :key="val" :value="val">{{ label }}</option>
          </select>
          <span v-if="detectedType" class="detect-hint">识别为: {{ deviceTypes[detectedType] }}</span>
        </div>
        <div class="form-group">
          <label>设备名称</label>
          <input v-model="deviceName" placeholder="如: 核心交换机-01">
        </div>
        <div class="form-group">
          <label>检查规范</label>
          <select v-model="standard">
            <option v-for="(label, val) in standards" :key="val" :value="val">{{ label }}</option>
          </select>
        </div>
      </div>
      <button @click="startCheck" :disabled="loading" class="btn-primary">
        {{ loading ? '检查中...' : '开始检查' }}
      </button>
      <div v-if="error" class="error-msg">{{ error }}</div>
    </div>
  </div>
</template>

<script>
import { getDeviceTypes, getStandards, detectDevice, createCheck } from '../api'

export default {
  data() {
    return {
      configText: '',
      deviceType: '',
      deviceName: '',
      standard: 'dengbao_2_3',
      deviceTypes: {},
      standards: {},
      detectedType: null,
      loading: false,
      error: '',
    }
  },
  watch: {
    async configText() {
      if (this.configText.length > 20) {
        try {
          const result = await detectDevice(this.configText)
          this.detectedType = result.device_type
        } catch { /* ignore */ }
      }
    }
  },
  methods: {
    async startCheck() {
      this.loading = true
      this.error = ''
      try {
        const result = await createCheck({
          device_type: this.deviceType || this.detectedType,
          device_name: this.deviceName,
          standard: this.standard,
          config_text: this.configText,
        })
        this.$router.push(`/check/${result.id}`)
      } catch (e) {
        this.error = e.response?.data?.error || '检查执行失败，请重试'
      } finally {
        this.loading = false
      }
    }
  },
  async mounted() {
    this.deviceTypes = await getDeviceTypes()
    this.standards = await getStandards()
  }
}
</script>

<style scoped>
.form-card { background: #fff; padding: 24px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
.form-group { margin-bottom: 16px; }
.form-group label { display: block; font-size: 14px; font-weight: 600; margin-bottom: 4px; }
.form-row { display: flex; gap: 16px; }
.form-row .form-group { flex: 1; }
textarea, select, input { width: 100%; padding: 8px 12px; border: 1px solid #ddd; border-radius: 4px; font-size: 14px; }
textarea { font-family: 'Consolas', monospace; font-size: 13px; }
.detect-hint { font-size: 12px; color: #1a237e; margin-left: 8px; }
.btn-primary { background: #1a237e; color: #fff; border: none; padding: 10px 32px; border-radius: 4px; font-size: 15px; cursor: pointer; }
.btn-primary:disabled { opacity: 0.6; cursor: not-allowed; }
.error-msg { color: #c62828; margin-top: 8px; }
</style>
