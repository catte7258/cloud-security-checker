<template>
  <div class="check-result" v-if="task">
    <h2 class="page-title">检查结果 — {{ task.device_type_display }} {{ task.device_name }}</h2>

    <div class="dual-panels">
      <!-- Left: Mechanical Engine -->
      <el-card shadow="hover" class="panel">
        <template #header>
          <div class="panel-header mechanical">
            <h3>规则引擎分析</h3>
            <el-tag size="small" type="primary" effect="plain">快速 &lt;1s</el-tag>
          </div>
        </template>
        <div v-if="mechanicalRate !== null" style="display: flex; gap: 8px; flex-wrap: wrap; font-size: 13px; margin-bottom: 8px;">
          <span>合规率: <strong :style="{ color: rateColor(mechanicalRate) }">{{ mechanicalRate }}%</strong></span>
          <span style="color: var(--border-color)">|</span>
          <span style="color: var(--success-color)">通过 {{ mechanicalPass }}</span>
          <span style="color: var(--border-color)">|</span>
          <span style="color: var(--danger-color)">失败 {{ mechanicalFail }}</span>
        </div>
        <div v-else style="font-size: 13px; color: var(--text-muted); font-style: italic; margin-bottom: 8px;">暂无结果</div>
        <div class="results-scroll">
          <el-collapse v-if="mechanicalFails.length" v-model="mechExpandedNames" class="result-collapse">
            <el-collapse-item
              v-for="r in mechanicalFails"
              :key="'m-'+r.id"
              :name="'m-'+r.id"
              :class="'collapse-' + r.severity"
            >
              <template #title>
                <el-tag :type="sevType(r.severity)" size="small" disable-transitions style="margin-right: 8px;">{{ r.severity_display }}</el-tag>
                <span style="font-family: monospace; font-size: 12px; color: var(--text-muted); margin-right: 8px;">{{ r.rule_id }}</span>
                <span style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">{{ r.description }}</span>
              </template>
              <div style="font-size: 13px;">
                <div style="margin: 4px 0;"><strong>实际值:</strong> <code>{{ r.actual_value_display }}</code></div>
                <div style="margin: 4px 0;"><strong>期望值:</strong> <code>{{ r.expected_value }}</code></div>
                <el-alert v-if="r.failure_reason" type="warning" :closable="false" show-icon style="margin: 4px 0;">
                  <template #title><span style="font-size: 12px; font-weight: 600;">风险分析</span></template>
                  <span style="font-size: 12px;">{{ r.failure_reason }}</span>
                </el-alert>
                <div v-if="r.evidence" class="evidence-block">
                  <div class="evidence-title">配置证据</div>
                  <pre class="evidence-lines">{{ r.evidence }}</pre>
                </div>
                <div style="margin-top: 4px;"><strong>整改建议:</strong></div>
                <pre class="suggestion">{{ r.suggestion }}</pre>
              </div>
            </el-collapse-item>
          </el-collapse>
          <el-result v-else icon="success" title="所有检查项均合规" />
        </div>
      </el-card>

      <!-- Right: LLM Deep Analysis -->
      <el-card shadow="hover" class="panel">
        <template #header>
          <div class="panel-header llm">
            <h3>LLM深度分析</h3>
            <el-tag size="small" type="warning" effect="plain">~40s</el-tag>
          </div>
        </template>
        <div v-if="llmLoading" class="llm-wait">
          <el-progress type="circle" :percentage="100" :indeterminate="true" :width="48" color="#7b1fa2" />
          <p>LLM深度分析进行中...</p>
          <el-progress :percentage="llmProgress" :show-text="false" :stroke-width="4" color="#7b1fa2" style="width: 160px; margin: 0 auto;" />
        </div>
        <template v-else>
          <div v-if="llmRate !== null" style="display: flex; gap: 8px; flex-wrap: wrap; font-size: 13px; margin-bottom: 8px;">
            <span>合规率: <strong :style="{ color: rateColor(llmRate) }">{{ llmRate }}%</strong></span>
            <span style="color: var(--border-color)">|</span>
            <span style="color: var(--success-color)">通过 {{ llmPass }}</span>
            <span style="color: var(--border-color)">|</span>
            <span style="color: var(--danger-color)">失败 {{ llmFail }}</span>
          </div>
          <div v-if="llmRate === null && !llmLoading" style="font-size: 13px; color: var(--text-muted); font-style: italic; margin-bottom: 8px;">暂无LLM结果</div>
          <div class="results-scroll">
            <el-collapse v-if="llmFails.length" v-model="llmExpandedNames" class="result-collapse">
              <el-collapse-item
                v-for="r in llmFails"
                :key="'l-'+r.id"
                :name="'l-'+r.id"
                :class="'collapse-' + r.severity"
              >
                <template #title>
                  <el-tag :type="sevType(r.severity)" size="small" disable-transitions style="margin-right: 8px;">{{ r.severity_display }}</el-tag>
                  <span style="font-family: monospace; font-size: 12px; color: var(--text-muted); margin-right: 8px;">{{ r.rule_id }}</span>
                  <span style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">{{ r.description }}</span>
                </template>
                <div style="font-size: 13px;">
                  <div style="margin: 4px 0;"><strong>实际值:</strong> <code>{{ r.actual_value_display }}</code></div>
                  <div style="margin: 4px 0;"><strong>期望值:</strong> <code>{{ r.expected_value }}</code></div>
                  <el-alert v-if="r.failure_reason" type="warning" :closable="false" show-icon style="margin: 4px 0;">
                    <template #title><span style="font-size: 12px; font-weight: 600;">风险分析</span></template>
                    <span style="font-size: 12px;">{{ r.failure_reason }}</span>
                  </el-alert>
                  <div v-if="r.evidence" class="evidence-block">
                    <div class="evidence-title">配置证据</div>
                    <pre class="evidence-lines">{{ r.evidence }}</pre>
                  </div>
                  <div style="margin-top: 4px;"><strong>整改建议:</strong></div>
                  <pre class="suggestion">{{ r.suggestion }}</pre>
                </div>
              </el-collapse-item>
            </el-collapse>
            <el-result v-else-if="llmRate !== null" icon="success" title="所有检查项均合规" />
          </div>
        </template>
      </el-card>
    </div>

    <!-- Comparison Analysis -->
    <div class="comparison-section" v-if="mechanicalResults.length && llmResults.length">
      <div class="comp-header">
        <h3>对比分析（规则引擎 vs LLM深度）</h3>
        <el-button @click="loadComparison" :loading="compLoading">
          {{ comparison ? '刷新对比' : '开始对比' }}
        </el-button>
      </div>
      <div v-if="comparison" class="comp-summary">
        <el-tag type="success" effect="plain">一致通过 {{ comparison.summary.agree_pass || 0 }}</el-tag>
        <el-tag type="danger" effect="plain">一致不通过 {{ comparison.summary.agree_fail || 0 }}</el-tag>
        <el-tag v-if="comparison.summary.llm_stricter" type="danger">LLM发现漏报 {{ comparison.summary.llm_stricter }}</el-tag>
        <el-tag v-if="comparison.summary.mech_stricter" type="warning">规则误报 {{ comparison.summary.mech_stricter }}</el-tag>
      </div>
      <div v-if="comparison">
        <el-table :data="comparison.comparisons" stripe row-key="rule_id" @row-click="toggleCompExpand" :row-class-name="compRowClass">
          <el-table-column label="规则" prop="rule_id" width="140" />
          <el-table-column label="规则引擎" width="100">
            <template #default="{ row }">
              <el-tag :type="row.mechanical?.status === 'pass' ? 'success' : 'danger'" effect="dark" size="small">
                {{ row.mechanical?.status === 'pass' ? '✓ 通过' : '✗ 不通过' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="LLM分析" width="100">
            <template #default="{ row }">
              <el-tag :type="row.llm?.status === 'pass' ? 'success' : 'danger'" effect="dark" size="small">
                {{ row.llm?.status === 'pass' ? '✓ 通过' : '✗ 不通过' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="差异">
            <template #default="{ row }">
              <el-tag :type="diffTagType(row.result)" size="small">{{ diffLabel(row.result) }}</el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>
      <div v-if="compExpanded" class="comp-detail-panel">
        <div class="comp-detail-header">
          <h4>{{ compExpanded.rule_id }} — {{ compExpanded.result_label }}</h4>
          <el-button size="small" circle @click="compExpanded = null"><el-icon><Close /></el-icon></el-button>
        </div>
        <el-alert type="warning" :closable="false" show-icon style="margin: 8px 0;">
          {{ compExpanded.optimization_hint }}
        </el-alert>
        <div class="comp-side-by-side">
          <div>
            <h5 style="margin: 0 0 8px; color: var(--text-primary);">规则引擎</h5>
            <div style="margin: 4px 0;"><strong>状态:</strong> {{ compExpanded.mechanical?.status }}</div>
            <div style="margin: 4px 0;"><strong>实际值:</strong> <code>{{ compExpanded.mechanical?.actual_value }}</code></div>
          </div>
          <div>
            <h5 style="margin: 0 0 8px; color: var(--text-primary);">LLM深度分析</h5>
            <div style="margin: 4px 0;"><strong>状态:</strong> {{ compExpanded.llm?.status }}</div>
            <div style="margin: 4px 0;"><strong>实际值:</strong> <code>{{ compExpanded.llm?.actual_value }}</code></div>
            <el-alert v-if="compExpanded.llm?.failure_reason" type="warning" :closable="false" show-icon style="margin: 4px 0;">
              <template #title><span style="font-size: 12px; font-weight: 600;">风险分析</span></template>
              <span style="font-size: 12px;">{{ compExpanded.llm.failure_reason }}</span>
            </el-alert>
            <div v-if="compExpanded.llm?.evidence" class="evidence-block">
              <div class="evidence-title">配置证据</div>
              <pre class="evidence-lines">{{ compExpanded.llm.evidence }}</pre>
            </div>
          </div>
        </div>
        <div style="margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--border-color);" v-if="compExpanded.result === 'llm_stricter' || compExpanded.result === 'mech_stricter'">
          <el-button type="primary" style="background: #7b1fa2; border-color: #7b1fa2;" @click="showRuleUpdateDialog = true">应用LLM建议更新规则库</el-button>
        </div>
      </div>

      <!-- Password dialog for rule update -->
      <el-dialog v-model="showRuleUpdateDialog" title="更新规则" width="420px">
        <template #header>
          <span>更新规则: {{ compExpanded?.rule_id }}</span>
        </template>
        <div v-if="updateResult" :style="{ padding: '12px 16px', borderRadius: '6px', fontSize: '13px', background: updateResult.success ? 'rgba(103,194,58,0.1)' : 'rgba(245,108,108,0.1)', color: updateResult.success ? 'var(--success-color)' : 'var(--danger-color)' }">
          {{ updateResult.message }}
        </div>
        <template v-else>
          <el-alert type="warning" :closable="false" show-icon style="margin-bottom: 12px;">
            此操作将修改本地规则库文件。LLM建议基于本次检查的语义分析，请确认后输入密码执行。
          </el-alert>
          <div style="margin-bottom: 12px;">
            <label style="display: block; font-size: 13px; font-weight: 600; margin-bottom: 4px;">认证密码</label>
            <el-input v-model="updatePassword" type="password" show-password placeholder="请输入更新密码" @keyup.enter="applyRuleUpdate" />
          </div>
          <div style="display: flex; gap: 8px;">
            <el-button type="primary" style="background: #7b1fa2; border-color: #7b1fa2;" :loading="ruleUpdating" @click="applyRuleUpdate">确认更新</el-button>
            <el-button @click="showRuleUpdateDialog = false">取消</el-button>
          </div>
          <p style="font-size: 11px; color: var(--text-muted); margin-top: 8px;">仅更新规则条件，原文件自动备份为 .yaml.bak</p>
        </template>
      </el-dialog>
    </div>

    <div class="actions">
      <span style="font-size: 14px; color: var(--text-secondary); margin-right: 8px;">导出报告:</span>
      <el-button-group>
        <el-button size="small" @click="downloadReport(null)">全部</el-button>
        <el-button size="small" @click="downloadReport('mechanical')">规则引擎</el-button>
        <el-button size="small" @click="downloadReport('llm')">LLM深度</el-button>
      </el-button-group>
    </div>
  </div>
</template>

<script>
import { getCheckTask, getReport, getCompare, updateRule } from '../api'

export default {
  data() {
    return {
      task: null,
      mechExpandedNames: [],
      llmExpandedNames: [],
      llmLoading: false,
      llmProgress: 0,
      pollTimer: null,
      progressTimer: null,
      comparison: null,
      compLoading: false,
      compExpanded: null,
      showRuleUpdateDialog: false,
      updatePassword: '',
      ruleUpdating: false,
      updateResult: null,
    }
  },
  computed: {
    mechanicalResults() { return this.task?.mechanical_results || [] },
    llmResults() { return this.task?.llm_results || [] },
    mechanicalRate() { return this.task?.mechanical_rate ?? null },
    llmRate() { return this.task?.llm_rate ?? null },
    mechanicalFails() { return this.mechanicalResults.filter(r => r.status === 'fail').map(r => this.formatResult(r)) },
    llmFails() { return this.llmResults.filter(r => r.status === 'fail').map(r => this.formatResult(r)) },
    mechanicalPass() { return this.mechanicalResults.filter(r => r.status === 'pass').length },
    mechanicalFail() { return this.mechanicalFails.length },
    llmPass() { return this.llmResults.filter(r => r.status === 'pass').length },
    llmFail() { return this.llmFails.length },
  },
  methods: {
    formatResult(r) {
      const sep = '--- 配置证据 ---'
      const idx = (r.actual_value || '').indexOf(sep)
      return {
        ...r,
        actual_value_display: idx !== -1 ? r.actual_value.substring(0, idx).trim() : (r.actual_value || ''),
        evidence: idx !== -1 ? r.actual_value.substring(idx + sep.length).trim() : '',
      }
    },
    rateColor(r) {
      if (r >= 80) return 'var(--success-color)'
      if (r >= 60) return 'var(--warning-color)'
      return 'var(--danger-color)'
    },
    sevType(s) { return s === 'high' ? 'danger' : s === 'mid' ? 'warning' : 'info' },
    async downloadReport(analysisType) {
      const data = await getReport(this.$route.params.id, analysisType)
      const blob = new Blob([data.report], { type: 'text/markdown' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url; a.download = data.filename; a.click()
      URL.revokeObjectURL(url)
    },
    async loadComparison() {
      this.compLoading = true
      try { this.comparison = await getCompare(this.$route.params.id) } catch { this.comparison = null }
      this.compLoading = false
    },
    diffTagType(result) {
      if (result === 'llm_stricter') return 'danger'
      if (result === 'mech_stricter') return 'warning'
      return 'success'
    },
    diffLabel(result) {
      const map = { agree_pass: '一致', agree_fail: '一致', llm_stricter: 'LLM更严', mech_stricter: '规则更严' }
      return map[result] || result
    },
    compRowClass({ row }) {
      return (row.result === 'llm_stricter' || row.result === 'mech_stricter') ? 'row-diff' : ''
    },
    toggleCompExpand(row) {
      this.compExpanded = this.compExpanded?.rule_id === row.rule_id ? null : row
      this.showRuleUpdateDialog = false
      this.updateResult = null
      this.updatePassword = ''
    },
    async applyRuleUpdate() {
      if (!this.compExpanded || !this.updatePassword) return
      this.ruleUpdating = true
      this.updateResult = null
      try {
        const result = await updateRule({
          device_type: this.task.device_type,
          rule_id: this.compExpanded.rule_id,
          password: this.updatePassword,
          optimization: this.compExpanded.optimization || {},
          dry_run: false,
        })
        if (result.success) {
          this.updateResult = { success: true, message: `规则 ${result.rule} 已更新！备份文件: ${result.backup || '已创建'}` }
        } else {
          this.updateResult = { success: false, message: result.error || '更新失败' }
        }
      } catch (e) {
        const data = e.response?.data
        this.updateResult = { success: false, message: data?.error || '更新请求失败' }
      }
      this.ruleUpdating = false
    },
  },
  async mounted() {
    this.task = await getCheckTask(this.$route.params.id)
  },
  beforeUnmount() {
    if (this.pollTimer) clearInterval(this.pollTimer)
    if (this.progressTimer) clearInterval(this.progressTimer)
  },
}
</script>

<style scoped>
.results-scroll { max-height: 600px; overflow-y: auto; }
.result-collapse :deep(.el-collapse-item__wrap) { padding: 0 12px; }
.evidence-lines { background: rgba(0,0,0,0.15); border: 1px solid var(--evidence-border); padding: 6px; border-radius: 3px; font-family: 'Consolas', monospace; font-size: 11px; white-space: pre-wrap; margin: 0; }
.suggestion { background: rgba(0,0,0,0.1); padding: 8px; border-radius: 3px; white-space: pre-wrap; font-size: 12px; }
code { background: rgba(0,0,0,0.1); padding: 1px 4px; border-radius: 2px; font-size: 11px; }
.comp-detail-header { display: flex; align-items: center; justify-content: space-between; }
.comp-detail-header h4 { margin: 0; font-size: 14px; color: var(--danger-color); }
</style>
