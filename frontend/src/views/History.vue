<template>
  <div class="history">
    <h2>历史记录</h2>
    <div class="filters">
      <select v-model="filterDevice">
        <option value="">全部设备</option>
        <option v-for="(label, val) in deviceTypes" :key="val" :value="val">{{ label }}</option>
      </select>
      <select v-model="filterStandard">
        <option value="">全部规范</option>
        <option v-for="(label, val) in standards" :key="val" :value="val">{{ label }}</option>
      </select>
    </div>
    <table v-if="tasks.length">
      <thead>
        <tr>
          <th>设备</th><th>规范</th><th>合规率</th><th>高危</th><th>状态</th><th>时间</th><th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="t in filteredTasks" :key="t.id">
          <td>{{ t.device_type_display }} {{ t.device_name }}</td>
          <td>{{ t.standard_display }}</td>
          <td :class="rateClass(t.compliance_rate)">{{ t.compliance_rate }}%</td>
          <td><span v-if="t.high_count" class="badge">{{ t.high_count }}</span><span v-else>0</span></td>
          <td>{{ t.status }}</td>
          <td>{{ formatTime(t.created_at) }}</td>
          <td><router-link :to="`/check/${t.id}`">查看</router-link></td>
        </tr>
      </tbody>
    </table>
    <p v-else>暂无记录</p>
  </div>
</template>

<script>
import { getCheckTasks, getDeviceTypes, getStandards } from '../api'
export default {
  data() {
    return { tasks: [], deviceTypes: {}, standards: {}, filterDevice: '', filterStandard: '' }
  },
  computed: {
    filteredTasks() {
      return this.tasks.filter(t => {
        if (this.filterDevice && t.device_type !== this.filterDevice) return false
        if (this.filterStandard && t.standard !== this.filterStandard) return false
        return true
      })
    }
  },
  methods: {
    formatTime(d) { return new Date(d).toLocaleString('zh-CN') },
    rateClass(r) { return r >= 80 ? 'green' : r >= 60 ? 'yellow' : 'red' }
  },
  async mounted() {
    const [tasks, dts, sts] = await Promise.all([
      getCheckTasks(), getDeviceTypes(), getStandards()
    ])
    this.tasks = Array.isArray(tasks) ? tasks : []
    this.deviceTypes = dts
    this.standards = sts
  }
}
</script>

<style scoped>
.filters { display: flex; gap: 12px; margin-bottom: 16px; }
.filters select { padding: 6px 12px; border: 1px solid #ddd; border-radius: 4px; }
table { width: 100%; border-collapse: collapse; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
th, td { padding: 10px 16px; text-align: left; border-bottom: 1px solid #eee; }
th { background: #f5f5f5; font-size: 13px; }
.green { color: #2e7d32; font-weight: bold; }
.yellow { color: #f57f17; font-weight: bold; }
.red { color: #c62828; font-weight: bold; }
.badge { background: #c62828; color: #fff; padding: 2px 8px; border-radius: 10px; font-size: 12px; }
</style>
