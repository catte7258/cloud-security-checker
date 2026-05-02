<template>
  <div class="dashboard">
    <h2 class="page-title">仪表盘</h2>

    <div class="stats-row" v-if="recentTasks.length">
      <el-card shadow="hover" :body-style="{ textAlign: 'center', padding: '20px 32px' }">
        <div class="stat-num">{{ recentTasks.length }}</div>
        <div class="stat-label">总检查次数</div>
      </el-card>
      <el-card shadow="hover" :body-style="{ textAlign: 'center', padding: '20px 32px' }">
        <div class="stat-num">{{ avgRate }}%</div>
        <div class="stat-label">平均合规率</div>
      </el-card>
      <el-card shadow="hover" :body-style="{ textAlign: 'center', padding: '20px 32px', cursor: 'pointer' }" @click="openRisks">
        <div class="stat-num" style="color: var(--danger-color)">{{ totalFails }}</div>
        <div class="stat-label">待整改项 →</div>
      </el-card>
    </div>
    <el-empty v-else description="暂无检查记录">
      <el-button type="primary" @click="$router.push('/check/new')">开始第一次检查</el-button>
    </el-empty>

    <div v-if="recentTasks.length">
      <div class="section-header">
        <h3 style="margin: 24px 0 12px; color: var(--text-primary)">最近检查</h3>
        <el-button type="danger" plain size="small" @click="deleteAllRecent">删除全部</el-button>
      </div>
      <el-table :data="recentTasks" stripe row-key="id">
        <el-table-column label="设备">
          <template #default="{ row }">
            {{ row.device_type_display }}<br><small style="color: var(--text-muted)">{{ row.device_name || '-' }}</small>
          </template>
        </el-table-column>
        <el-table-column label="合规率" width="100">
          <template #default="{ row }">
            <span :style="{ color: rateColor(row.compliance_rate), fontWeight: 'bold' }">{{ row.compliance_rate ?? '-' }}%</span>
          </template>
        </el-table-column>
        <el-table-column label="高危" width="80">
          <template #default="{ row }">
            <el-tag v-if="row.high_count > 0" type="danger" size="small" disable-transitions>{{ row.high_count }}</el-tag>
            <span v-else>0</span>
          </template>
        </el-table-column>
        <el-table-column label="时间" width="180">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <div class="action-cell">
              <el-button size="small" type="primary" @click="$router.push(`/check/${row.id}`)">查看</el-button>
              <el-button size="small" type="danger" plain @click="deleteOne(row.id)">删除</el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="showRisks" width="800px" top="5vh">
      <template #header>
        <div class="risk-dialog-header">
          <span class="risk-dialog-title">待整改风险项（{{ risks.length }}）</span>
          <el-radio-group v-model="riskFilter" size="small">
            <el-radio-button value="all">全部 {{ risks.length }}</el-radio-button>
            <el-radio-button value="high">高危 {{ risks.filter(r=>r.severity==='high').length }}</el-radio-button>
            <el-radio-button value="mid">中危 {{ risks.filter(r=>r.severity==='mid').length }}</el-radio-button>
          </el-radio-group>
        </div>
      </template>
      <div v-for="r in filteredRisks" :key="r.id" class="risk-item" :class="'risk-' + r.severity" :style="{ marginBottom: '4px', borderRadius: '4px', cursor: 'pointer', background: 'var(--hover-bg)' }" @click="toggleRisk(r.id)">
        <div class="risk-header" style="padding: 8px 12px; display: flex; align-items: center; gap: 8px; font-size: 13px;">
          <el-tag :type="sevType(r.severity)" size="small" disable-transitions>{{ r.severity_display }}</el-tag>
          <span style="font-family: monospace; font-size: 12px; color: var(--text-muted); white-space: nowrap;">{{ r.rule_id }}</span>
          <span style="flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">{{ r.description }}</span>
          <span style="font-size: 11px; color: var(--text-muted); white-space: nowrap;">{{ r.task_device }}</span>
        </div>
        <div v-if="expandedRisks.has(r.id)" class="risk-detail">
          <div style="margin: 4px 0;"><strong>实际值:</strong> <code>{{ r.actual_value_display }}</code></div>
          <div style="margin: 4px 0;"><strong>期望值:</strong> <code>{{ r.expected_value }}</code></div>
          <el-alert v-if="r.failure_reason" type="warning" :closable="false" show-icon style="margin: 4px 0;">
            <template #title>
              <span style="font-size: 12px; font-weight: 600;">风险分析</span>
            </template>
            <span style="font-size: 12px;">{{ r.failure_reason }}</span>
          </el-alert>
          <div v-if="r.evidence" class="evidence-block">
            <div class="evidence-title">配置证据</div>
            <pre class="evidence-lines">{{ r.evidence }}</pre>
          </div>
          <div style="margin-top: 4px;"><strong>整改建议:</strong></div>
          <pre class="suggestion">{{ r.suggestion }}</pre>
        </div>
      </div>
      <p v-if="!filteredRisks.length" style="text-align: center; color: var(--text-muted); padding: 40px;">无匹配风险项</p>
    </el-dialog>
  </div>
</template>

<script>
import { ElMessageBox } from 'element-plus'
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
    rateColor(r) {
      if (r == null) return 'var(--text-muted)'
      if (r >= 80) return 'var(--success-color)'
      if (r >= 60) return 'var(--warning-color)'
      return 'var(--danger-color)'
    },
    sevType(s) { return s === 'high' ? 'danger' : s === 'mid' ? 'warning' : 'info' },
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
      try { await ElMessageBox.confirm('确认删除这条检查记录？', '确认', { type: 'warning' }) } catch { return }
      await deleteTask(id)
      this.recentTasks = this.recentTasks.filter(t => t.id !== id)
    },
    async deleteAllRecent() {
      try { await ElMessageBox.confirm(`确认删除全部 ${this.recentTasks.length} 条记录？`, '确认', { type: 'warning' }) } catch { return }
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
.section-header { display: flex; align-items: center; justify-content: space-between; }
.evidence-lines { background: rgba(0,0,0,0.15); border: 1px solid var(--evidence-border); padding: 6px; border-radius: 3px; font-family: 'Consolas', monospace; font-size: 11px; white-space: pre-wrap; margin: 0; }
.suggestion { background: rgba(0,0,0,0.1); padding: 8px; border-radius: 3px; white-space: pre-wrap; font-size: 12px; }
code { background: rgba(0,0,0,0.1); padding: 1px 4px; border-radius: 2px; font-size: 11px; }
</style>
