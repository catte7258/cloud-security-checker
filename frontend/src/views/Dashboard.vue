<template>
  <div class="dashboard">
    <h2>仪表盘</h2>
    <div class="stats-row" v-if="recentTasks.length">
      <div class="stat-card">
        <div class="stat-num">{{ recentTasks.length }}</div>
        <div class="stat-label">总检查次数</div>
      </div>
      <div class="stat-card">
        <div class="stat-num">{{ avgRate }}%</div>
        <div class="stat-label">平均合规率</div>
      </div>
      <div class="stat-card">
        <div class="stat-num">{{ totalFails }}</div>
        <div class="stat-label">待整改项</div>
      </div>
    </div>
    <p v-else>暂无检查记录。 <router-link to="/check/new">开始第一次检查</router-link></p>
    <div class="recent-list" v-if="recentTasks.length">
      <h3>最近检查</h3>
      <table>
        <thead><tr><th>设备</th><th>规范</th><th>合规率</th><th>高危</th><th>时间</th><th></th></tr></thead>
        <tbody>
          <tr v-for="t in recentTasks" :key="t.id">
            <td>{{ t.device_type_display }} {{ t.device_name }}</td>
            <td>{{ t.standard_display }}</td>
            <td :class="rateClass(t.compliance_rate)">{{ t.compliance_rate }}%</td>
            <td><span v-if="t.high_count > 0" class="badge danger">{{ t.high_count }}</span><span v-else>0</span></td>
            <td>{{ formatTime(t.created_at) }}</td>
            <td><router-link :to="`/check/${t.id}`">查看</router-link></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script>
import { getCheckTasks } from '../api'

export default {
  data() {
    return { recentTasks: [] }
  },
  computed: {
    avgRate() {
      if (!this.recentTasks.length) return 0
      const sum = this.recentTasks.reduce((a, t) => a + (t.compliance_rate || 0), 0)
      return (sum / this.recentTasks.length).toFixed(1)
    },
    totalFails() {
      return this.recentTasks.reduce((a, t) => a + (t.high_count || 0) + (t.mid_count || 0) + (t.low_count || 0), 0)
    }
  },
  methods: {
    formatTime(d) { return new Date(d).toLocaleString('zh-CN') },
    rateClass(r) { return r >= 80 ? 'green' : r >= 60 ? 'yellow' : 'red' }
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
.stat-num { font-size: 32px; font-weight: bold; color: #1a237e; }
.stat-label { font-size: 13px; color: #666; margin-top: 4px; }
.green { color: #2e7d32; font-weight: bold; }
.yellow { color: #f57f17; font-weight: bold; }
.red { color: #c62828; font-weight: bold; }
.badge { background: #c62828; color: #fff; padding: 2px 8px; border-radius: 10px; font-size: 12px; }
table { width: 100%; border-collapse: collapse; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
th, td { padding: 10px 16px; text-align: left; border-bottom: 1px solid #eee; }
th { background: #f5f5f5; font-size: 13px; }
</style>
