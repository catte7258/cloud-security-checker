<template>
  <div class="history">
    <div class="history-header">
      <h2>历史记录</h2>
      <div class="header-actions">
        <select v-model="filterDevice">
          <option value="">全部设备</option>
          <option v-for="(label, val) in deviceTypes" :key="val" :value="val">{{ label }}</option>
        </select>
        <button @click="deleteAll" class="btn-danger" :disabled="!tasks.length">删除全部</button>
      </div>
    </div>
    <table v-if="tasks.length">
      <thead>
        <tr>
          <th>设备</th><th>合规率</th><th>高危</th><th>状态</th><th>时间</th><th>操作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="t in filteredTasks" :key="t.id">
          <td>{{ t.device_type_display }}<br><small>{{ t.device_name || '-' }}</small></td>
          <td :class="rateClass(t.compliance_rate)">{{ t.compliance_rate ?? '-' }}%</td>
          <td><span v-if="t.high_count" class="badge">{{ t.high_count }}</span><span v-else>0</span></td>
          <td>
            <span :class="statusClass(t)" class="status-tag">{{ statusLabel(t) }}</span>
          </td>
          <td>{{ formatTime(t.created_at) }}</td>
          <td class="action-cell">
            <router-link :to="`/check/${t.id}`" class="btn-sm">查看</router-link>
            <button @click="deleteOne(t.id)" class="btn-sm btn-del">删除</button>
          </td>
        </tr>
      </tbody>
    </table>
    <p v-else class="empty">暂无检查记录</p>
  </div>
</template>

<script>
import { getCheckTasks, getDeviceTypes, deleteTask, deleteAllTasks } from '../api'
export default {
  data() {
    return { tasks: [], deviceTypes: {}, filterDevice: '' }
  },
  computed: {
    filteredTasks() {
      if (!this.filterDevice) return this.tasks
      return this.tasks.filter(t => t.device_type === this.filterDevice)
    }
  },
  methods: {
    formatTime(d) { return new Date(d).toLocaleString('zh-CN') },
    rateClass(r) { return r == null ? '' : r >= 80 ? 'green' : r >= 60 ? 'yellow' : 'red' },
    statusLabel(t) {
      if (t.status === 'completed') return '已完成'
      if (t.status === 'failed') return '失败'
      return '运行中'
    },
    statusClass(t) {
      if (t.status === 'completed') return 'status-done'
      if (t.status === 'failed') return 'status-fail'
      return 'status-running'
    },
    async deleteOne(id) {
      if (!confirm('确认删除这条检查记录？')) return
      await deleteTask(id)
      this.tasks = this.tasks.filter(t => t.id !== id)
    },
    async deleteAll() {
      if (!confirm(`确认删除全部 ${this.tasks.length} 条记录？此操作不可恢复。`)) return
      await deleteAllTasks()
      this.tasks = []
    },
  },
  async mounted() {
    const [tasks, dts] = await Promise.all([getCheckTasks(), getDeviceTypes()])
    this.tasks = Array.isArray(tasks) ? tasks : []
    this.deviceTypes = dts
  }
}
</script>

<style scoped>
.history-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.history-header h2 { margin: 0; }
.header-actions { display: flex; gap: 12px; align-items: center; }
.header-actions select { padding: 6px 12px; border: 1px solid #ddd; border-radius: 4px; }
.btn-danger { background: #c62828; color: #fff; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; font-size: 13px; }
.btn-danger:disabled { opacity: 0.4; cursor: not-allowed; }
.btn-danger:hover:not(:disabled) { background: #b71c1c; }
table { width: 100%; border-collapse: collapse; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
th, td { padding: 10px 16px; text-align: left; border-bottom: 1px solid #eee; font-size: 14px; }
th { background: #f5f5f5; font-size: 13px; }
small { color: #999; font-size: 12px; }
.action-cell { display: flex; gap: 6px; white-space: nowrap; }
.btn-sm { padding: 4px 10px; border-radius: 4px; font-size: 12px; text-decoration: none; background: #1a237e; color: #fff; border: none; cursor: pointer; }
.btn-del { background: #fff; color: #c62828; border: 1px solid #c62828; }
.btn-del:hover { background: #ffebee; }
.status-tag { font-size: 12px; padding: 3px 10px; border-radius: 12px; font-weight: 600; }
.status-done { background: #e8f5e9; color: #2e7d32; }
.status-running { background: #e3f2fd; color: #1565c0; }
.status-fail { background: #ffebee; color: #c62828; }
.green { color: #2e7d32; font-weight: bold; }
.yellow { color: #f57f17; font-weight: bold; }
.red { color: #c62828; font-weight: bold; }
.badge { background: #c62828; color: #fff; padding: 2px 8px; border-radius: 10px; font-size: 12px; }
.empty { text-align: center; color: #999; padding: 60px 0; }
</style>
