<template>
  <div class="check-result" v-if="task">
    <h2>检查结果</h2>
    <div class="summary-bar">
      <div><strong>设备:</strong> {{ task.device_type_display }} {{ task.device_name }}</div>
      <div><strong>规范:</strong> {{ task.standard_display }}</div>
      <div><strong>合规率:</strong> <span :class="rateClass(task.compliance_rate)">{{ task.compliance_rate }}%</span></div>
      <div><strong>高危:</strong> <span v-if="task.high_count" class="badge danger">{{ task.high_count }}</span><span v-else>0</span></div>
      <div><strong>中危:</strong> {{ task.mid_count }}</div>
      <div><strong>低危:</strong> {{ task.low_count }}</div>
      <div><strong>时间:</strong> {{ formatTime(task.created_at) }}</div>
    </div>
    <div class="actions">
      <button @click="downloadReport" class="btn-secondary">导出 Markdown 报告</button>
    </div>
    <div class="results-list">
      <h3>不合规项 ({{ fails.length }})</h3>
      <div v-for="r in fails" :key="r.id" class="result-item" :class="r.severity">
        <div class="result-header" @click="r._expanded = !r._expanded">
          <span class="sev-tag">{{ r.severity_display }}</span>
          <span class="rule-id">{{ r.rule_id }}</span>
          <span class="desc">{{ r.description }}</span>
          <span class="expand">{{ r._expanded ? '收起' : '展开' }}</span>
        </div>
        <div v-if="r._expanded" class="result-detail">
          <div><strong>分类:</strong> {{ r.category }}</div>
          <div v-if="r.evidence" class="evidence-block">
            <div class="evidence-title">配置证据:</div>
            <pre class="evidence-lines">{{ r.evidence }}</pre>
          </div>
          <div><strong>实际值:</strong> <code>{{ r.actual_value_display }}</code></div>
          <div><strong>期望值:</strong> <code>{{ r.expected_value }}</code></div>
          <div><strong>整改建议:</strong></div>
          <pre class="suggestion">{{ r.suggestion }}</pre>
        </div>
      </div>
      <div v-if="!fails.length" class="all-pass">所有检查项均合规 &#10003;</div>
    </div>
  </div>
</template>

<script>
import { getCheckTask, getReport } from '../api'
export default {
  data() { return { task: null, reportMd: '' } },
  computed: {
    fails() {
      return (this.task?.results || [])
        .filter(r => r.status === 'fail')
        .map(r => {
          const ev = this.parseEvidence(r.actual_value)
          return { ...r, _expanded: false, evidence: ev.evidence, actual_value_display: ev.display }
        })
    }
  },
  methods: {
    parseEvidence(val) {
      const sep = '--- 配置证据 ---'
      const idx = val.indexOf(sep)
      if (idx !== -1) {
        return { display: val.substring(0, idx).trim(), evidence: val.substring(idx + sep.length).trim() }
      }
      return { display: val, evidence: '' }
    },
    formatTime(d) { return new Date(d).toLocaleString('zh-CN') },
    rateClass(r) { return r >= 80 ? 'green' : r >= 60 ? 'yellow' : 'red' },
    async downloadReport() {
      const data = await getReport(this.$route.params.id)
      const blob = new Blob([data.report], { type: 'text/markdown' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url; a.download = data.filename; a.click()
      URL.revokeObjectURL(url)
    }
  },
  async mounted() {
    this.task = await getCheckTask(this.$route.params.id)
  }
}
</script>

<style scoped>
.summary-bar { background: #fff; padding: 16px 20px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); display: flex; flex-wrap: wrap; gap: 20px; margin-bottom: 16px; font-size: 14px; }
.actions { margin-bottom: 16px; }
.btn-secondary { background: #fff; border: 1px solid #1a237e; color: #1a237e; padding: 8px 20px; border-radius: 4px; cursor: pointer; }
.result-item { background: #fff; margin-bottom: 8px; border-radius: 6px; border-left: 4px solid; overflow: hidden; }
.result-item.high { border-color: #c62828; }
.result-item.mid { border-color: #f57f17; }
.result-item.low { border-color: #f9a825; }
.result-header { padding: 12px 16px; cursor: pointer; display: flex; align-items: center; gap: 12px; }
.sev-tag { font-size: 11px; padding: 2px 6px; border-radius: 3px; color: #fff; }
.high .sev-tag { background: #c62828; }
.mid .sev-tag { background: #f57f17; }
.low .sev-tag { background: #f9a825; color: #333; }
.rule-id { font-family: monospace; font-size: 13px; color: #666; }
.desc { flex: 1; }
.expand { font-size: 12px; color: #999; }
.result-detail { padding: 0 16px 16px; font-size: 14px; }
.result-detail code { background: #f5f5f5; padding: 2px 6px; border-radius: 3px; }
.evidence-block { margin: 8px 0; }
.evidence-title { font-weight: 600; font-size: 13px; color: #c62828; margin-bottom: 4px; }
.evidence-lines { background: #fff8f8; border: 1px solid #ffcdd2; padding: 10px; border-radius: 4px; font-family: 'Consolas', monospace; font-size: 13px; white-space: pre-wrap; margin: 0; }
.suggestion { background: #f5f5f5; padding: 12px; border-radius: 4px; white-space: pre-wrap; font-size: 13px; }
.all-pass { background: #e8f5e9; padding: 24px; text-align: center; border-radius: 8px; font-size: 16px; color: #2e7d32; }
.green { color: #2e7d32; font-weight: bold; }
.yellow { color: #f57f17; font-weight: bold; }
.red { color: #c62828; font-weight: bold; }
.badge { background: #c62828; color: #fff; padding: 2px 8px; border-radius: 10px; font-size: 12px; }
</style>
