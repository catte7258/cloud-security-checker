import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

// CSRF token for Django
api.interceptors.request.use(config => {
  const token = document.cookie.split('; ').find(row => row.startsWith('csrftoken='))
  if (token) {
    config.headers['X-CSRFToken'] = token.split('=')[1]
  }
  return config
})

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

export function getReport(id, type) {
  const params = type ? { type } : {}
  return api.get(`/tasks/${id}/report/`, { params }).then(r => r.data)
}

export function getLlmStatus(id) {
  return api.get(`/tasks/${id}/llm_status/`).then(r => r.data)
}

export function applyLlm(id) {
  return api.post(`/tasks/${id}/apply_llm/`).then(r => r.data)
}

export function deleteTask(id) {
  return api.delete(`/tasks/${id}/`).then(r => r.data)
}

export function deleteAllTasks() {
  return api.delete('/tasks/delete_all/').then(r => r.data)
}

export function getRisks(type = 'llm') {
  return api.get('/tasks/risks/', { params: { type } }).then(r => r.data)
}

export function getCompare(id) {
  return api.get(`/tasks/${id}/compare/`).then(r => r.data)
}

export function updateRule(data) {
  return api.post('/tasks/update_rule/', data).then(r => r.data)
}

export default api
