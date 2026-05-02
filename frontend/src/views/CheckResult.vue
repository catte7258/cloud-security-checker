<template>
  <div class="check-result" v-if="task">
    <h2>检查结果 — {{ task.device_type_display }} {{ task.device_name }}</h2>

    <div class="dual-panels">
      <!-- Left: Mechanical Engine -->
      <div class="panel panel-left">
        <div class="panel-header mechanical">
          <h3>规则引擎分析</h3>
          <span class="panel-badge fast">快速 &lt;1s</span>
        </div>
        <div class="panel-stats" v-if="mechanicalRate !== null">
          <span>合规率: <strong :class="rateClass(mechanicalRate)">{{ mechanicalRate }}%</strong></span>
          <span class="stat-divider">|</span>
          <span class="pass-count">通过 {{ mechanicalPass }}</span>
          <span class="stat-divider">|</span>
          <span class="fail-count">失败 {{ mechanicalFail }}</span>
        </div>
        <div class="panel-stats muted" v-else>暂无结果</div>
        <div class="results-scroll">
          <div v-for="r in mechanicalFails" :key="'m-'+r.id" class="result-item" :class="r.severity" @click="toggleExpand('m-'+r.id)">
            <div class="result-header">
              <span class="sev-tag">{{ r.severity_display }}</span>
              <span class="rule-id">{{ r.rule_id }}</span>
              <span class="desc">{{ r.description }}</span>
            </div>
            <div v-if="expanded.has('m-'+r.id)" class="result-detail">
              <div class="info-row"><strong>实际值:</strong> <code>{{ r.actual_value_display }}</code></div>
              <div class="info-row"><strong>期望值:</strong> <code>{{ r.expected_value }}</code></div>
              <div v-if="r.failure_reason" class="reason-block">
                <div class="reason-title">风险分析</div>
                <div class="reason-text">{{ r.failure_reason }}</div>
              </div>
              <div v-if="r.evidence" class="evidence-block">
                <div class="evidence-title">配置证据</div>
                <pre class="evidence-lines">{{ r.evidence }}</pre>
              </div>
              <div><strong>整改建议:</strong></div>
              <pre class="suggestion">{{ r.suggestion }}</pre>
            </div>
          </div>
          <div v-if="!mechanicalFails.length" class="all-pass">所有检查项均合规</div>
        </div>
      </div>

      <!-- Right: LLM Deep Analysis -->
      <div class="panel panel-right">
        <div class="panel-header llm">
          <h3>LLM深度分析</h3>
          <span class="panel-badge slow">~40s</span>
        </div>
        <div v-if="llmLoading" class="llm-wait">
          <div class="llm-loading-spinner"></div>
          <p>LLM深度分析进行中…</p>
          <div class="progress-track"><div class="progress-fill-bar" :style="{ width: llmProgress + '%' }"></div></div>
        </div>
        <template v-else>
          <div class="panel-stats" v-if="llmRate !== null">
            <span>合规率: <strong :class="rateClass(llmRate)">{{ llmRate }}%</strong></span>
            <span class="stat-divider">|</span>
            <span class="pass-count">通过 {{ llmPass }}</span>
            <span class="stat-divider">|</span>
            <span class="fail-count">失败 {{ llmFail }}</span>
          </div>
          <div class="panel-stats muted" v-if="llmRate === null && !llmLoading">暂无LLM结果</div>
          <div class="results-scroll">
            <div v-for="r in llmFails" :key="'l-'+r.id" class="result-item" :class="r.severity" @click="toggleExpand('l-'+r.id)">
              <div class="result-header">
                <span class="sev-tag">{{ r.severity_display }}</span>
                <span class="rule-id">{{ r.rule_id }}</span>
                <span class="desc">{{ r.description }}</span>
              </div>
              <div v-if="expanded.has('l-'+r.id)" class="result-detail">
                <div class="info-row"><strong>实际值:</strong> <code>{{ r.actual_value_display }}</code></div>
                <div class="info-row"><strong>期望值:</strong> <code>{{ r.expected_value }}</code></div>
                <div v-if="r.failure_reason" class="reason-block">
                  <div class="reason-title">风险分析</div>
                  <div class="reason-text">{{ r.failure_reason }}</div>
                </div>
                <div v-if="r.evidence" class="evidence-block">
                  <div class="evidence-title">配置证据</div>
                  <pre class="evidence-lines">{{ r.evidence }}</pre>
                </div>
                <div><strong>整改建议:</strong></div>
                <pre class="suggestion">{{ r.suggestion }}</pre>
              </div>
            </div>
            <div v-if="!llmFails.length && llmRate !== null" class="all-pass">所有检查项均合规</div>
          </div>
        </template>
      </div>
    </div>

    <!-- Comparison Analysis -->
    <div class="comparison-section" v-if="mechanicalResults.length && llmResults.length">
      <div class="comp-header">
        <h3>对比分析（规则引擎 vs LLM深度）</h3>
        <button @click="loadComparison" class="btn-secondary" :disabled="compLoading">
          {{ compLoading ? '分析中...' : (comparison ? '刷新对比' : '开始对比') }}
        </button>
      </div>
      <div v-if="comparison" class="comp-summary">
        <span class="comp-stat agree">
          一致通过 <strong>{{ comparison.summary.agree_pass || 0 }}</strong>
        </span>
        <span class="comp-stat agree">
          一致不通过 <strong>{{ comparison.summary.agree_fail || 0 }}</strong>
        </span>
        <span class="comp-stat llm-diff" v-if="comparison.summary.llm_stricter">
          LLM发现漏报 <strong class="red">{{ comparison.summary.llm_stricter }}</strong>
        </span>
        <span class="comp-stat mech-diff" v-if="comparison.summary.mech_stricter">
          规则误报 <strong class="yellow">{{ comparison.summary.mech_stricter }}</strong>
        </span>
      </div>
      <div v-if="comparison" class="comp-table-wrap">
        <table class="comp-table">
          <thead>
            <tr><th>规则</th><th>规则引擎</th><th>LLM分析</th><th>差异</th></tr>
          </thead>
          <tbody>
            <tr v-for="c in comparison.comparisons" :key="c.rule_id"
              :class="{ 'row-diff': c.result === 'llm_stricter' || c.result === 'mech_stricter' }"
              @click="toggleCompExpand(c.rule_id)">
              <td class="comp-rule">{{ c.rule_id }}</td>
              <td :class="c.mechanical?.status === 'pass' ? 'cell-pass' : 'cell-fail'">
                {{ c.mechanical?.status === 'pass' ? '✓' : '✗' }}
              </td>
              <td :class="c.llm?.status === 'pass' ? 'cell-pass' : 'cell-fail'">
                {{ c.llm?.status === 'pass' ? '✓' : '✗' }}
              </td>
              <td>
                <span :class="diffClass(c.result)">{{ diffLabel(c.result) }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="compExpanded" class="comp-detail-panel">
        <div class="comp-detail-header">
          <h4>{{ compExpanded.rule_id }} — {{ compExpanded.result_label }}</h4>
          <button @click="compExpanded = null" class="modal-close">✕</button>
        </div>
        <p class="comp-hint">{{ compExpanded.optimization_hint }}</p>
        <div class="comp-side-by-side">
          <div class="comp-col">
            <h5>规则引擎</h5>
            <div class="info-row"><strong>状态:</strong> {{ compExpanded.mechanical?.status }}</div>
            <div class="info-row"><strong>实际值:</strong> <code>{{ compExpanded.mechanical?.actual_value }}</code></div>
          </div>
          <div class="comp-col">
            <h5>LLM深度分析</h5>
            <div class="info-row"><strong>状态:</strong> {{ compExpanded.llm?.status }}</div>
            <div class="info-row"><strong>实际值:</strong> <code>{{ compExpanded.llm?.actual_value }}</code></div>
            <div v-if="compExpanded.llm?.failure_reason" class="reason-block">
              <div class="reason-title">风险分析</div>
              <div class="reason-text">{{ compExpanded.llm.failure_reason }}</div>
            </div>
            <div v-if="compExpanded.llm?.evidence" class="evidence-block">
              <div class="evidence-title">配置证据</div>
              <pre class="evidence-lines">{{ compExpanded.llm.evidence }}</pre>
            </div>
          </div>
        </div>
        <div class="comp-actions" v-if="compExpanded.result === 'llm_stricter' || compExpanded.result === 'mech_stricter'">
          <button @click="showRuleUpdateDialog = true" class="btn-optimize">应用LLM建议更新规则库</button>
        </div>
      </div>

      <!-- Password dialog for rule update -->
      <div v-if="showRuleUpdateDialog" class="modal-overlay" @click.self="showRuleUpdateDialog = false">
        <div class="modal small-modal">
          <div class="modal-header">
            <h3>更新规则: {{ compExpanded?.rule_id }}</h3>
            <button @click="showRuleUpdateDialog = false" class="modal-close">✕</button>
          </div>
          <div class="modal-body">
            <div v-if="updateResult" class="update-msg" :class="updateResult.success ? 'success' : 'error'">
              {{ updateResult.message }}
            </div>
            <template v-else>
              <p class="update-warn">此操作将修改本地规则库文件。LLM建议基于本次检查的语义分析，请确认后输入密码执行。</p>
              <div class="form-group">
                <label>认证密码</label>
                <input v-model="updatePassword" type="password" placeholder="请输入更新密码" @keyup.enter="applyRuleUpdate" />
              </div>
              <div class="update-btns">
                <button @click="applyRuleUpdate" class="btn-optimize" :disabled="ruleUpdating">
                  {{ ruleUpdating ? '更新中...' : '确认更新' }}
                </button>
                <button @click="showRuleUpdateDialog = false" class="btn-secondary">取消</button>
              </div>
              <p class="update-hint">仅更新规则条件，原文件自动备份为 .yaml.bak</p>
            </template>
          </div>
        </div>
      </div>
    </div>

    <div class="actions">
      <div class="export-group">
        <span class="export-label">导出报告:</span>
        <button @click="downloadReport(null)" class="btn-secondary">全部</button>
        <button @click="downloadReport('mechanical')" class="btn-secondary">规则引擎</button>
        <button @click="downloadReport('llm')" class="btn-secondary">LLM深度</button>
      </div>
    </div>
  </div>
</template>

<script>
import { getCheckTask, getReport, getCompare, updateRule } from '../api'
export default {
  data() {
    return {
      task: null,
      expanded: new Set(),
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
    toggleExpand(id) {
      this.expanded.has(id) ? this.expanded.delete(id) : this.expanded.add(id)
      this.expanded = new Set(this.expanded)
    },
    rateClass(r) { return r >= 80 ? 'green' : r >= 60 ? 'yellow' : 'red' },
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
      try {
        this.comparison = await getCompare(this.$route.params.id)
      } catch { this.comparison = null }
      this.compLoading = false
    },
    diffClass(result) {
      if (result === 'llm_stricter') return 'tag-red'
      if (result === 'mech_stricter') return 'tag-yellow'
      return 'tag-green'
    },
    diffLabel(result) {
      const map = { agree_pass: '一致', agree_fail: '一致', llm_stricter: 'LLM更严', mech_stricter: '规则更严' }
      return map[result] || result
    },
    toggleCompExpand(ruleId) {
      const item = this.comparison?.comparisons?.find(c => c.rule_id === ruleId)
      this.compExpanded = this.compExpanded?.rule_id === ruleId ? null : item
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
.dual-panels { display: flex; gap: 16px; margin-bottom: 20px; }
.panel { flex: 1; background: #fff; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); overflow: hidden; min-height: 300px; }
.panel-header { padding: 12px 16px; display: flex; align-items: center; justify-content: space-between; }
.panel-header.mechanical { background: #e3f2fd; border-bottom: 2px solid #1565c0; }
.panel-header.llm { background: #f3e5f5; border-bottom: 2px solid #7b1fa2; }
.panel-header h3 { margin: 0; font-size: 15px; color: #333; }
.panel-badge { font-size: 11px; padding: 2px 8px; border-radius: 10px; font-weight: 600; }
.panel-badge.fast { background: #bbdefb; color: #1565c0; }
.panel-badge.slow { background: #e1bee7; color: #7b1fa2; }
.panel-stats { padding: 10px 16px; font-size: 13px; color: #555; border-bottom: 1px solid #eee; display: flex; gap: 8px; flex-wrap: wrap; }
.panel-stats.muted { color: #999; font-style: italic; }
.stat-divider { color: #ddd; }
.pass-count { color: #2e7d32; }
.fail-count { color: #c62828; }
.results-scroll { max-height: 600px; overflow-y: auto; padding: 8px; }

.llm-wait { padding: 60px 20px; text-align: center; }
.llm-loading-spinner { width: 36px; height: 36px; border: 3px solid #e1bee7; border-top-color: #7b1fa2; border-radius: 50%; animation: spin 1s linear infinite; margin: 0 auto 12px; }
.llm-wait p { color: #7b1fa2; font-size: 14px; }
.progress-track { width: 160px; height: 4px; background: #e0e0e0; border-radius: 2px; margin: 8px auto 0; overflow: hidden; }
.progress-fill-bar { height: 100%; background: #7b1fa2; border-radius: 2px; transition: width 0.5s; }

.result-item { margin-bottom: 4px; border-radius: 4px; border-left: 3px solid; cursor: pointer; background: #fafafa; }
.result-item:hover { background: #f5f5f5; }
.result-item.high { border-color: #c62828; }
.result-item.mid { border-color: #f57f17; }
.result-item.low { border-color: #f9a825; }
.result-header { padding: 8px 12px; display: flex; align-items: center; gap: 8px; font-size: 13px; }
.sev-tag { font-size: 10px; padding: 1px 5px; border-radius: 3px; color: #fff; white-space: nowrap; }
.high .sev-tag { background: #c62828; }
.mid .sev-tag { background: #f57f17; }
.low .sev-tag { background: #f9a825; color: #333; }
.rule-id { font-family: monospace; font-size: 12px; color: #999; white-space: nowrap; }
.desc { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.result-detail { padding: 6px 12px 12px; font-size: 12px; border-top: 1px solid #f0f0f0; }
.result-detail code { background: #f5f5f5; padding: 1px 4px; border-radius: 2px; font-size: 11px; }
.info-row { margin: 4px 0; }
.reason-block { background: #fff3e0; border: 1px solid #ffb74d; border-radius: 4px; padding: 6px 10px; margin: 4px 0; }
.reason-title { font-weight: 600; font-size: 11px; color: #e65100; }
.reason-text { font-size: 12px; color: #bf360c; }
.evidence-block { margin: 4px 0; }
.evidence-title { font-weight: 600; font-size: 11px; color: #c62828; }
.evidence-lines { background: #fff8f8; border: 1px solid #ffcdd2; padding: 6px; border-radius: 3px; font-family: 'Consolas', monospace; font-size: 11px; white-space: pre-wrap; margin: 0; }
.suggestion { background: #f5f5f5; padding: 8px; border-radius: 3px; white-space: pre-wrap; font-size: 12px; }
.all-pass { padding: 40px 16px; text-align: center; color: #2e7d32; font-size: 14px; font-weight: 600; }

.actions { margin-top: 16px; }
.export-group { display: flex; align-items: center; gap: 8px; }
.export-label { font-size: 14px; color: #666; }
.btn-secondary { background: #fff; border: 1px solid #1a237e; color: #1a237e; padding: 6px 16px; border-radius: 4px; cursor: pointer; font-size: 13px; }
.btn-secondary:hover { background: #e8e9f5; }

/* Comparison */
.comparison-section { margin-top: 24px; background: #fff; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); padding: 16px; }
.comp-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.comp-header h3 { margin: 0; font-size: 16px; }
.comp-summary { display: flex; gap: 12px; margin-bottom: 12px; flex-wrap: wrap; }
.comp-stat { font-size: 13px; padding: 4px 12px; border-radius: 14px; }
.comp-stat.agree { background: #e8f5e9; color: #2e7d32; }
.comp-stat.llm-diff { background: #ffebee; color: #c62828; }
.comp-stat.mech-diff { background: #fff8e1; color: #f57f17; }
.comp-table-wrap { max-height: 300px; overflow-y: auto; }
.comp-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.comp-table th { background: #f5f5f5; padding: 6px 12px; text-align: left; position: sticky; top: 0; }
.comp-table td { padding: 6px 12px; border-bottom: 1px solid #f0f0f0; }
.comp-rule { font-family: monospace; font-size: 12px; }
.row-diff { background: #fff8f8; cursor: pointer; }
.row-diff:hover { background: #ffebee; }
.cell-pass { color: #2e7d32; font-weight: bold; }
.cell-fail { color: #c62828; font-weight: bold; }
.tag-red { background: #ffcdd2; color: #c62828; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 600; }
.tag-yellow { background: #fff9c4; color: #f57f17; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 600; }
.tag-green { background: #c8e6c9; color: #2e7d32; padding: 2px 8px; border-radius: 10px; font-size: 11px; }
.comp-detail-panel { margin-top: 12px; border-top: 2px solid #e0e0e0; padding-top: 12px; }
.comp-detail-header { display: flex; align-items: center; justify-content: space-between; }
.comp-detail-header h4 { margin: 0; font-size: 14px; color: #c62828; }
.comp-hint { font-size: 13px; color: #666; margin: 8px 0; background: #fff3e0; padding: 8px 12px; border-radius: 4px; }
.comp-side-by-side { display: flex; gap: 16px; }
.comp-col { flex: 1; }
.comp-col h5 { margin: 0 0 8px; font-size: 13px; color: #555; }

.comp-actions { margin-top: 12px; padding-top: 12px; border-top: 1px solid #eee; }
.btn-optimize { background: #7b1fa2; color: #fff; border: none; padding: 8px 20px; border-radius: 4px; cursor: pointer; font-size: 13px; }
.btn-optimize:hover { background: #6a1b9a; }
.btn-optimize:disabled { opacity: 0.6; cursor: not-allowed; }

/* Password dialog */
.small-modal { width: 420px; }
.modal-overlay { position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.5); z-index: 1000; display: flex; align-items: center; justify-content: center; }
.modal { background: #fff; border-radius: 12px; display: flex; flex-direction: column; box-shadow: 0 8px 32px rgba(0,0,0,0.3); max-height: 80vh; }
.modal-header { padding: 16px 20px; border-bottom: 1px solid #eee; display: flex; align-items: center; justify-content: space-between; }
.modal-header h3 { margin: 0; font-size: 15px; }
.modal-close { background: none; border: none; font-size: 20px; cursor: pointer; color: #999; }
.modal-body { padding: 16px 20px; overflow-y: auto; }
.update-warn { font-size: 13px; color: #c62828; background: #ffebee; padding: 10px 14px; border-radius: 6px; margin-bottom: 12px; }
.form-group { margin-bottom: 12px; }
.form-group label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 4px; }
.form-group input { width: 100%; padding: 8px 12px; border: 1px solid #ddd; border-radius: 4px; font-size: 14px; box-sizing: border-box; }
.update-btns { display: flex; gap: 8px; margin-top: 12px; }
.update-hint { font-size: 11px; color: #999; margin-top: 8px; }
.update-msg { padding: 12px 16px; border-radius: 6px; font-size: 13px; }
.update-msg.success { background: #e8f5e9; color: #2e7d32; }
.update-msg.error { background: #ffebee; color: #c62828; }

.green { color: #2e7d32; font-weight: bold; }
.yellow { color: #f57f17; font-weight: bold; }
.red { color: #c62828; font-weight: bold; }

@keyframes spin { to { transform: rotate(360deg); } }
</style>
