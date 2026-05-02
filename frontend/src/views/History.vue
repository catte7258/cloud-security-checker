<template>
  <div class="history">
    <div class="history-header">
      <h2 class="page-title" style="margin: 0;">历史记录</h2>
      <div class="header-actions">
        <el-select v-model="filterDevice" placeholder="全部设备" clearable size="default">
          <el-option value="" label="全部设备" />
          <el-option v-for="(label, val) in deviceTypes" :key="val" :value="val" :label="label" />
        </el-select>
        <el-button type="danger" :disabled="!tasks.length" @click="deleteAll">删除全部</el-button>
      </div>
    </div>
    <el-table v-if="tasks.length" :data="filteredTasks" stripe row-key="id">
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
          <el-tag v-if="row.high_count" type="danger" size="small" disable-transitions>{{ row.high_count }}</el-tag>
          <span v-else>0</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row)" size="small" disable-transitions>{{ statusLabel(row) }}</el-tag>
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
    <el-empty v-else description="暂无检查记录" />
  </div>
</template>

<script>
import { ElMessageBox } from 'element-plus'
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
    rateColor(r) {
      if (r == null) return 'var(--text-muted)'
      if (r >= 80) return 'var(--success-color)'
      if (r >= 60) return 'var(--warning-color)'
      return 'var(--danger-color)'
    },
    statusLabel(t) {
      if (t.status === 'completed') return '已完成'
      if (t.status === 'failed') return '失败'
      return '运行中'
    },
    statusTagType(t) {
      if (t.status === 'completed') return 'success'
      if (t.status === 'failed') return 'danger'
      return 'primary'
    },
    async deleteOne(id) {
      try { await ElMessageBox.confirm('确认删除这条检查记录？', '确认', { type: 'warning' }) } catch { return }
      await deleteTask(id)
      this.tasks = this.tasks.filter(t => t.id !== id)
    },
    async deleteAll() {
      try { await ElMessageBox.confirm(`确认删除全部 ${this.tasks.length} 条记录？此操作不可恢复。`, '确认', { type: 'warning' }) } catch { return }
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
