<template>
  <div class="new-check">
    <h2>新建安全检查</h2>
    <div class="form-card">
      <div class="form-group">
        <label>上传配置文件</label>
        <div
          class="upload-zone"
          :class="{ 'drag-over': dragOver }"
          @click="$refs.fileInput.click()"
          @dragover.prevent="dragOver = true"
          @dragleave="dragOver = false"
          @drop.prevent="handleDrop"
        >
          <input
            ref="fileInput"
            type="file"
            :accept="acceptFormats"
            @change="handleFile"
            hidden
          />
          <div v-if="!fileName" class="upload-placeholder">
            <span class="upload-icon">📂</span>
            <span>点击选择文件或将文件拖拽到这里</span>
            <span class="upload-hint">支持 {{ acceptFormats }} 格式</span>
          </div>
          <div v-else class="upload-file-info">
            <span class="upload-icon">📄</span>
            <span class="file-name">{{ fileName }}</span>
            <span class="file-size">{{ fileSize }}</span>
            <button class="btn-icon" @click.stop="removeFile">✕</button>
          </div>
        </div>
      </div>

      <div class="form-group" v-if="configText">
        <label>配置内容预览</label>
        <textarea v-model="configText" rows="10" readonly class="preview-area"></textarea>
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
      <button @click="startCheck" :disabled="loading || !configText" class="btn-primary">
        {{ loading ? '检查中...' : '开始检查' }}
      </button>
      <div v-if="error" class="error-msg">{{ error }}</div>
    </div>
  </div>
</template>

<script>
import { getDeviceTypes, getStandards, detectDevice, createCheck } from '../api'

const ACCEPT_FORMATS = '.txt,.cfg,.conf,.yaml,.yml,.xml,.json,.ini,.cnf,.properties,.env,.toml'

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
      dragOver: false,
      fileName: '',
      fileSize: '',
      acceptFormats: ACCEPT_FORMATS,
    }
  },
  watch: {
    async configText(val) {
      if (val.length > 20) {
        try {
          const result = await detectDevice(val)
          this.detectedType = result.device_type
        } catch { /* ignore */ }
      } else {
        this.detectedType = null
      }
    }
  },
  methods: {
    handleFile(e) {
      const file = e.target.files[0]
      if (file) this.readFile(file)
    },
    handleDrop(e) {
      this.dragOver = false
      const file = e.dataTransfer.files[0]
      if (file) this.readFile(file)
    },
    readFile(file) {
      const ext = '.' + file.name.split('.').pop().toLowerCase()
      const allowed = ACCEPT_FORMATS.split(',')
      if (!allowed.includes(ext)) {
        this.error = `不支持的文件格式 ${ext}，支持: ${ACCEPT_FORMATS}`
        return
      }
      this.error = ''
      this.fileName = file.name
      this.fileSize = this.formatSize(file.size)
      const reader = new FileReader()
      reader.onload = (e) => {
        this.configText = e.target.result
      }
      reader.readAsText(file)
    },
    removeFile() {
      this.configText = ''
      this.fileName = ''
      this.fileSize = ''
      this.detectedType = null
      this.$refs.fileInput.value = ''
    },
    formatSize(bytes) {
      if (bytes < 1024) return bytes + ' B'
      if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
      return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
    },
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

.upload-zone {
  border: 2px dashed #ccc;
  border-radius: 8px;
  padding: 40px 20px;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s;
  background: #fafafa;
}
.upload-zone:hover { border-color: #1a237e; background: #f0f1fa; }
.upload-zone.drag-over { border-color: #1a237e; background: #e8e9f5; }
.upload-placeholder { display: flex; flex-direction: column; align-items: center; gap: 8px; }
.upload-icon { font-size: 32px; }
.upload-hint { font-size: 12px; color: #999; }
.upload-file-info { display: flex; align-items: center; gap: 12px; justify-content: center; }
.file-name { font-weight: 600; color: #1a237e; }
.file-size { font-size: 12px; color: #999; }
.btn-icon { background: none; border: 1px solid #ddd; border-radius: 50%; width: 24px; height: 24px; cursor: pointer; font-size: 12px; line-height: 1; }

.preview-area { font-family: 'Consolas', monospace; font-size: 13px; background: #f5f5f5; }

.form-row { display: flex; gap: 16px; }
.form-row .form-group { flex: 1; }
select, input { width: 100%; padding: 8px 12px; border: 1px solid #ddd; border-radius: 4px; font-size: 14px; box-sizing: border-box; }
textarea { width: 100%; padding: 8px 12px; border: 1px solid #ddd; border-radius: 4px; font-size: 14px; box-sizing: border-box; }
.detect-hint { font-size: 12px; color: #1a237e; margin-left: 8px; }
.btn-primary { background: #1a237e; color: #fff; border: none; padding: 10px 32px; border-radius: 4px; font-size: 15px; cursor: pointer; }
.btn-primary:disabled { opacity: 0.6; cursor: not-allowed; }
.error-msg { color: #c62828; margin-top: 8px; }
</style>
