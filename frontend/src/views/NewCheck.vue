<template>
  <div class="new-check">
    <h2 class="page-title">新建安全检查</h2>
    <div class="form-card">
      <div class="form-group">
        <label>上传配置文件</label>
        <el-upload
          drag
          :auto-upload="false"
          :show-file-list="false"
          :accept="acceptFormats"
          @change="handleFileSelect"
          @remove="removeFile"
          class="config-upload"
        >
          <div v-if="!fileName">
            <el-icon :size="36" color="#409eff"><UploadFilled /></el-icon>
            <div style="margin-top: 12px; font-size: 14px;">点击选择文件或将文件拖拽到这里</div>
            <div style="margin-top: 4px; font-size: 12px; color: var(--text-muted);">支持 {{ acceptFormats }} 格式</div>
          </div>
          <div v-else class="upload-file-info">
            <el-icon :size="24" color="#409eff"><Document /></el-icon>
            <span style="font-weight: 600;">{{ fileName }}</span>
            <span style="font-size: 12px; color: var(--text-muted);">{{ fileSize }}</span>
            <el-button size="small" circle @click.stop="removeFile">
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
        </el-upload>
      </div>

      <div class="form-group" v-if="configText">
        <label>配置内容（可直接编辑或粘贴）</label>
        <el-input v-model="configText" type="textarea" :rows="10" class="preview-area" placeholder="也可直接粘贴配置内容到此处" />
      </div>

      <div class="form-row">
        <div class="form-group">
          <label>设备类型 <span style="color: var(--danger-color)">*</span></label>
          <el-select v-model="deviceType" placeholder="请选择设备类型" style="width: 100%;">
            <el-option value="" disabled label="请选择设备类型" />
            <el-option v-for="(label, val) in deviceTypes" :key="val" :value="val" :label="label" />
          </el-select>
          <span v-if="detectedType && !deviceType" class="detect-hint" @click="deviceType = detectedType">
            {{ detecting ? '识别中...' : `建议: ${deviceTypes[detectedType] || detectedType} ${detectMethod ? '(' + detectMethod + ')' : ''} ← 点击选择` }}
          </span>
          <span v-if="detectError" class="detect-error">识别失败，请手动选择</span>
        </div>
        <div class="form-group">
          <label>设备名称</label>
          <el-input v-model="deviceName" placeholder="如: 核心交换机-01" />
        </div>
      </div>

      <div class="form-group">
        <label>分析模式</label>
        <el-radio-group v-model="analysisMode" class="mode-card-group">
          <el-radio value="both">
            <div class="mode-title">双重分析</div>
            <div class="mode-desc">规则库 + LLM</div>
          </el-radio>
          <el-radio value="mechanical">
            <div class="mode-title">规则引擎</div>
            <div class="mode-desc">快速 (&lt;1s)</div>
          </el-radio>
          <el-radio value="llm">
            <div class="mode-title">LLM深度</div>
            <div class="mode-desc">慢速 (~40s)</div>
          </el-radio>
        </el-radio-group>
      </div>

      <el-button type="primary" size="large" :loading="loading" :disabled="!configText || !deviceType" @click="startCheck">
        {{ loading ? (analysisMode === 'llm' ? 'LLM分析中…约40秒' : '分析中…') : '开始检查' }}
      </el-button>
      <el-alert v-if="error" type="error" :closable="false" show-icon style="margin-top: 8px;">
        {{ error }}
      </el-alert>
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
      fileName: '',
      fileSize: '',
      acceptFormats: ACCEPT_FORMATS,
      detectTimer: null,
      analysisMode: 'both',
    }
  },
  watch: {
    configText(val) {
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
    handleFileSelect(uploadFile) {
      const file = uploadFile.raw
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
      reader.onload = (e) => { this.configText = e.target.result }
      reader.onerror = () => { this.error = '文件读取失败，请检查文件编码（需UTF-8）' }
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
    try { this.deviceTypes = await getDeviceTypes() } catch { this.error = '加载设备类型失败，请刷新重试' }
  }
}
</script>

<style scoped>
.config-upload :deep(.el-upload-dragger) {
  min-height: 120px;
}
</style>
