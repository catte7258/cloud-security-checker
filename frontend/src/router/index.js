import { createRouter, createWebHistory } from 'vue-router'
import Dashboard from '../views/Dashboard.vue'
import NewCheck from '../views/NewCheck.vue'
import CheckResult from '../views/CheckResult.vue'
import History from '../views/History.vue'

const routes = [
  { path: '/', name: 'Dashboard', component: Dashboard },
  { path: '/check/new', name: 'NewCheck', component: NewCheck },
  { path: '/check/:id', name: 'CheckResult', component: CheckResult },
  { path: '/history', name: 'History', component: History },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
