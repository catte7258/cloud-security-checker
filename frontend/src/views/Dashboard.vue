<template>
  <div class="dashboard">
    <h2>仪表盘</h2>

    <!-- Stats cards -->
    <div class="stats-row" v-if="recentTasks.length">
      <div class="stat-card">
        <div class="stat-num">{{ recentTasks.length }}</div>
        <div class="stat-label">总检查次数</div>
      </div>
      <div class="stat-card">
        <div class="stat-num">{{ avgRate }}%</div>
        <div class="stat-label">平均合规率</div>
      </div>
      <div class="stat-card clickable" @click="openRisks">
        <div class="stat-num danger">{{ totalFails }}</div>
        <div class="stat-label">待整改项 →</div>
      </div>
    </div>
    <p v-else class="empty-hint">暂无检查记录。<router-link to="/check/new">开始第一次检查</router-link></p>

    <!-- Recent checks -->
    <div class="recent-list" v-if="recentTasks.length">
      <div class="section-header">
        <h3>最近检查</h3>
        <button @click="deleteAllRecent" class="btn-danger-sm">删除全部</button>
      </div>
      <table>
        <thead><tr><th>设备</th><th>合规率</th><th>高危</th><th>时间</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="t in recentTasks" :key="t.id">
            <td>{{ t.device_type_display }}<br><small>{{ t.device_name || '-' }}</small></td>
            <td :class="rateClass(t.compliance_rate)">{{ t.compliance_rate ?? '-' }}%</td>
            <td><span v-if="t.high_count > 0" class="badge danger">{{ t.high_count }}</span><span v-else>0</span></td>
            <td>{{ formatTime(t.created_at) }}</td>
            <td>
              <router-link :to="`/check/${t.id}`" class="btn-sm">查看</router-link>
              <button @click="deleteOne(t.id)" class="btn-sm btn-del">删除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Risks Modal -->
    <div v-if="showRisks" class="modal-overlay" @click.self="showRisks = false">
      <div class="modal">
        <div class="modal-header">
          <h3>待整改风险项（{{ risks.length }}）</h3>
          <div class="modal-tabs">
            <button :class="{ active: riskFilter === 'all' }" @click="riskFilter = 'all'">全部 {{ risks.length }}</button>
            <button :class="{ active: riskFilter === 'high' }" @click="riskFilter = 'high'">高危 {{ risks.filter(r=>r.severity==='high').length }}</button>
            <button :class="{ active: riskFilter === 'mid' }" @click="riskFilter = 'mid'">中危 {{ risks.filter(r=>r.severity==='mid').length }}</button>
          </div>
          <button @click="showRisks = false" class="modal-close">✕</button>
        </div>
        <div class="modal-body">
          <div v-for="r in filteredRisks" :key="r.id" class="risk-item" :class="r.severity">
            <div class="risk-header" @click="toggleRisk(r.id)">
              <span class="sev-tag">{{ r.severity_display }}</span>
              <span class="rule-id">{{ r.rule_id }}</span>
              <span class="desc">{{ r.description }}</span>
              <span class="risk-device">{{ r.task_device }}</span>
            </div>
            <div v-if="expandedRisks.has(r.id)" class="risk-detail">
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
          <p v-if="!filteredRisks.length" class="empty-inner">无匹配风险项</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { getCheckTasks, getRisks, deleteTask, deleteAllTasks } from '../api'
export default {
  data() {
    return {
      recentTasks: [],
      risks: [],
      showRisks: false,
      riskFilter: 'all',
      expandedRisks: new Set(),
    }
  },
  computed: {
    avgRate() {
      if (!this.recentTasks.length) return 0
      const sum = this.recentTasks.reduce((a, t) => a + (t.compliance_rate || 0), 0)
      return (sum / this.recentTasks.length).toFixed(1)
    },
    totalFails() {
      return this.recentTasks.reduce((a, t) => a + (t.high_count || 0) + (t.mid_count || 0) + (t.low_count || 0), 0)
    },
    filteredRisks() {
      if (this.riskFilter === 'all') return this.risks
      return this.risks.filter(r => r.severity === this.riskFilter)
    },
  },
  methods: {
    formatTime(d) { return new Date(d).toLocaleString('zh-CN') },
    rateClass(r) { return r == null ? '' : r >= 80 ? 'green' : r >= 60 ? 'yellow' : 'red' },
    toggleRisk(id) {
      this.expandedRisks.has(id) ? this.expandedRisks.delete(id) : this.expandedRisks.add(id)
      this.expandedRisks = new Set(this.expandedRisks)
    },
    async openRisks() {
      this.showRisks = true
      try {
        const data = await getRisks()
        this.risks = (data.results || []).map(r => {
          const sep = '--- 配置证据 ---'
          const idx = (r.actual_value || '').indexOf(sep)
          return {
            ...r,
            actual_value_display: idx !== -1 ? r.actual_value.substring(0, idx).trim() : (r.actual_value || ''),
            evidence: idx !== -1 ? r.actual_value.substring(idx + sep.length).trim() : '',
            task_device: r.task_device || '',
          }
        })
      } catch { this.risks = [] }
    },
    async deleteOne(id) {
      if (!confirm('确认删除这条检查记录？')) return
      await deleteTask(id)
      this.recentTasks = this.recentTasks.filter(t => t.id !== id)
    },
    async deleteAllRecent() {
      if (!confirm(`确认删除全部 ${this.recentTasks.length} 条记录？`)) return
      await deleteAllTasks()
      this.recentTasks = []
    },
  },
  async mounted() {
    const tasks = await getCheckTasks()
    this.recentTasks = Array.isArray(tasks) ? tasks.slice(0, 10) : []
  }
}
</script>

<style scoped>
.stats-row { display: flex; gap: 16px; margin: 16px 0; }
.stat-card { background: #fff; padding: 20px 32px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); text-align: center; }
.stat-card.clickable { cursor: pointer; transition: all 0.2s; }
.stat-card.clickable:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.15); }
.stat-num { font-size: 32px; font-weight: bold; color: #1a237e; }
.stat-num.danger { color: #c62828; }
.stat-label { font-size: 13px; color: #666; margin-top: 4px; }

.section-header { display: flex; align-items: center; justify-content: space-between; margin: 24px 0 12px; }
.section-header h3 { margin: 0; }
.btn-danger-sm { background: #fff; color: #c62828; border: 1px solid #c62828; padding: 4px 12px; border-radius: 4px; cursor: pointer; font-size: 12px; }
.btn-danger-sm:hover { background: #ffebee; }

table { width: 100%; border-collapse: collapse; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
th, td { padding: 10px 16px; text-align: left; border-bottom: 1px solid #eee; }
th { background: #f5f5f5; font-size: 13px; }
small { color: #999; font-size: 12px; }
.green { color: #2e7d32; font-weight: bold; }
.yellow { color: #f57f17; font-weight: bold; }
.red { color: #c62828; font-weight: bold; }
.badge { background: #c62828; color: #fff; padding: 2px 8px; border-radius: 10px; font-size: 12px; }
.btn-sm { padding: 4px 10px; border-radius: 4px; font-size: 12px; text-decoration: none; background: #1a237e; color: #fff; border: none; cursor: pointer; }
.btn-del { background: #fff; color: #c62828; border: 1px solid #c62828; margin-left: 4px; }
.btn-del:hover { background: #ffebee; }
.empty-hint { text-align: center; color: #999; padding: 60px 0; }

/* Modal */
.modal-overlay { position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.5); z-index: 1000; display: flex; align-items: center; justify-content: center; }
.modal { background: #fff; border-radius: 12px; width: 90%; max-width: 900px; max-height: 80vh; display: flex; flex-direction: column; box-shadow: 0 8px 32px rgba(0,0,0,0.3); }
.modal-header { padding: 16px 20px; border-bottom: 1px solid #eee; display: flex; align-items: center; gap: 16px; }
.modal-header h3 { margin: 0; font-size: 16px; flex-shrink: 0; }
.modal-tabs { display: flex; gap: 4px; }
.modal-tabs button { padding: 4px 12px; border: 1px solid #ddd; border-radius: 14px; background: #fff; cursor: pointer; font-size: 12px; }
.modal-tabs button.active { background: #1a237e; color: #fff; border-color: #1a237e; }
.modal-close { margin-left: auto; background: none; border: none; font-size: 20px; cursor: pointer; color: #999; }
.modal-body { padding: 8px 16px 16px; overflow-y: auto; flex: 1; }
.empty-inner { text-align: center; color: #999; padding: 40px; }

.risk-item { margin-bottom: 4px; border-radius: 4px; border-left: 3px solid; cursor: pointer; background: #fafafa; }
.risk-item:hover { background: #f5f5f5; }
.risk-item.high { border-color: #c62828; }
.risk-item.mid { border-color: #f57f17; }
.risk-item.low { border-color: #f9a825; }
.risk-header { padding: 8px 12px; display: flex; align-items: center; gap: 8px; font-size: 13px; }
.sev-tag { font-size: 10px; padding: 1px 5px; border-radius: 3px; color: #fff; }
.high .sev-tag { background: #c62828; }
.mid .sev-tag { background: #f57f17; }
.low .sev-tag { background: #f9a825; color: #333; }
.rule-id { font-family: monospace; font-size: 12px; color: #999; white-space: nowrap; }
.desc { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.risk-device { font-size: 11px; color: #999; white-space: nowrap; }
.risk-detail { padding: 6px 12px 12px; font-size: 12px; border-top: 1px solid #f0f0f0; }
.risk-detail code { background: #f5f5f5; padding: 1px 4px; border-radius: 2px; font-size: 11px; }
.info-row { margin: 4px 0; }
.reason-block { background: #fff3e0; border: 1px solid #ffb74d; border-radius: 4px; padding: 6px 10px; margin: 4px 0; }
.reason-title { font-weight: 600; font-size: 11px; color: #e65100; }
.reason-text { font-size: 12px; color: #bf360c; }
.evidence-block { margin: 4px 0; }
.evidence-title { font-weight: 600; font-size: 11px; color: #c62828; }
.evidence-lines { background: #fff8f8; border: 1px solid #ffcdd2; padding: 6px; border-radius: 3px; font-family: 'Consolas', monospace; font-size: 11px; white-space: pre-wrap; margin: 0; }
.suggestion { background: #f5f5f5; padding: 8px; border-radius: 3px; white-space: pre-wrap; font-size: 12px; }
</style>
