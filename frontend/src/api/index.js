import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export function getDeviceTypes() {
  return api.get('/tasks/device_types/').then(r => r.data)
}

export function getStandards() {
  return api.get('/tasks/standards/').then(r => r.data)
}

export function detectDevice(configText) {
  return api.post('/tasks/detect/', { config_text: configText }).then(r => r.data)
}

export function createCheck(data) {
  return api.post('/tasks/create_check/', data).then(r => r.data)
}

export function getCheckTask(id) {
  return api.get(`/tasks/${id}/`).then(r => r.data)
}

export function getCheckTasks(params = {}) {
  return api.get('/tasks/', { params }).then(r => r.data)
}

export function getReport(id) {
  return api.get(`/tasks/${id}/report/`).then(r => r.data)
}

export default api
