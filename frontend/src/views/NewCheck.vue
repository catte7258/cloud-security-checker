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
        <label>配置内容（可直接编辑或粘贴）</label>
        <textarea v-model="configText" rows="10" class="preview-area" placeholder="也可直接粘贴配置内容到此处"></textarea>
      </div>

      <div class="form-row">
        <div class="form-group">
          <label>设备类型 <span class="required">*</span></label>
          <select v-model="deviceType">
            <option value="" disabled>请选择设备类型</option>
            <option v-for="(label, val) in deviceTypes" :key="val" :value="val">{{ label }}</option>
          </select>
          <span v-if="detectedType && !deviceType" class="detect-hint" @click="deviceType = detectedType">
            {{ detecting ? '识别中...' : `建议: ${deviceTypes[detectedType] || detectedType} ${detectMethod ? '(' + detectMethod + ')' : ''} ← 点击选择` }}
          </span>
          <span v-if="detectError" class="detect-error">识别失败，请手动选择</span>
        </div>
        <div class="form-group">
          <label>设备名称</label>
          <input v-model="deviceName" placeholder="如: 核心交换机-01">
        </div>
        <div class="form-group hint-group">
          <label>分析模式</label>
          <div class="mode-row">
            <label class="mode-option" :class="{ active: analysisMode === 'both' }">
              <input type="radio" v-model="analysisMode" value="both" />
              <span class="mode-title">双重分析</span>
              <span class="mode-desc">规则库 + LLM</span>
            </label>
            <label class="mode-option" :class="{ active: analysisMode === 'mechanical' }">
              <input type="radio" v-model="analysisMode" value="mechanical" />
              <span class="mode-title">规则引擎</span>
              <span class="mode-desc">快速 (&lt;1s)</span>
            </label>
            <label class="mode-option" :class="{ active: analysisMode === 'llm' }">
              <input type="radio" v-model="analysisMode" value="llm" />
              <span class="mode-title">LLM深度</span>
              <span class="mode-desc">慢速 (~40s)</span>
            </label>
          </div>
        </div>
      </div>
      <button @click="startCheck" :disabled="loading || !configText || !deviceType" class="btn-primary">
        {{ loading ? (analysisMode === 'llm' ? 'LLM分析中…约40秒' : '分析中…') : '开始检查' }}
      </button>
      <div v-if="error" class="error-msg">{{ error }}</div>
    </div>
  </div>
</template>

<script>
import { getDeviceTypes, detectDevice, createCheck } from '../api'

const ACCEPT_FORMATS = '.txt,.cfg,.conf,.yaml,.yml,.xml,.json,.ini,.cnf,.properties,.env,.toml'

export default {
  data() {
    return {
      configText: '',
      deviceType: '',
      deviceName: '',
      deviceTypes: {},
      detectedType: null,
      detecting: false,
      detectError: false,
      detectMethod: '',
      loading: false,
      error: '',
      dragOver: false,
      fileName: '',
      fileSize: '',
      acceptFormats: ACCEPT_FORMATS,
      detectTimer: null,
      analysisMode: 'both',
    }
  },
  watch: {
    configText(val) {
      // Debounce: wait 500ms after typing stops before calling API
      if (this.detectTimer) clearTimeout(this.detectTimer)
      if (!val || val.length < 20) {
        this.detectedType = null
        this.detecting = false
        this.detectError = false
        return
      }
      this.detecting = true
      this.detectError = false
      this.detectTimer = setTimeout(async () => {
        try {
          const result = await detectDevice(val)
          this.detectedType = result.device_type
          this.detectMethod = result.method || ''
          this.detectError = false
        } catch {
          this.detectError = true
          this.detectedType = null
          this.detectMethod = ''
        } finally {
          this.detecting = false
        }
      }, 500)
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
      reader.onerror = () => {
        this.error = '文件读取失败，请检查文件编码（需UTF-8）'
      }
      reader.readAsText(file, 'UTF-8')
    },
    removeFile() {
      this.configText = ''
      this.fileName = ''
      this.fileSize = ''
      this.deviceType = ''
      this.detectedType = null
      this.detectMethod = ''
      this.detecting = false
      this.detectError = false
      this.$refs.fileInput.value = ''
    },
    formatSize(bytes) {
      if (bytes < 1024) return bytes + ' B'
      if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
      return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
    },
    async startCheck() {
      if (!this.deviceType) return
      this.loading = true
      this.error = ''
      try {
        const result = await createCheck({
          device_type: this.deviceType,
          device_name: this.deviceName,
          config_text: this.configText,
        })
        // Navigate with flag indicating LLM analysis is pending
        this.$router.push({ path: `/check/${result.id}`, query: { llm: 'pending' } })
      } catch (e) {
        const msg = e.response?.data
        if (typeof msg === 'object' && msg.device_type) {
          this.error = `设备类型: ${msg.device_type}`
        } else if (typeof msg === 'object' && msg.detail) {
          this.error = msg.detail
        } else if (typeof msg === 'string') {
          this.error = msg
        } else {
          this.error = '检查执行失败，请重试'
        }
      } finally {
        this.loading = false
      }
    }
  },
  async mounted() {
    try {
      this.deviceTypes = await getDeviceTypes()
    } catch {
      this.error = '加载设备类型失败，请刷新重试'
    }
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
.detect-error { font-size: 12px; color: #c62828; margin-left: 8px; }
.required { color: #c62828; }
.hint-group { display: flex; flex-direction: column; justify-content: flex-end; }
.mode-row { display: flex; gap: 8px; }
.mode-option {
  flex: 1; border: 2px solid #e0e0e0; border-radius: 8px; padding: 10px 12px;
  cursor: pointer; text-align: center; transition: all 0.2s; display: flex; flex-direction: column; align-items: center; gap: 2px;
}
.mode-option:hover { border-color: #1a237e; background: #f0f1fa; }
.mode-option.active { border-color: #1a237e; background: #e8e9f5; }
.mode-option input { display: none; }
.mode-title { font-weight: 600; font-size: 14px; color: #333; }
.mode-desc { font-size: 11px; color: #999; }
.mode-option.active .mode-title { color: #1a237e; }
.mode-option.active .mode-desc { color: #1a237e; }
.btn-primary { background: #1a237e; color: #fff; border: none; padding: 10px 32px; border-radius: 4px; font-size: 15px; cursor: pointer; }
.btn-primary:disabled { opacity: 0.6; cursor: not-allowed; }
.error-msg { color: #c62828; margin-top: 8px; }
</style>
