<template>
  <div id="app-container">
    <header class="app-header">
      <h1><router-link to="/">云平台安全检查工具</router-link></h1>
      <nav>
        <router-link to="/">仪表盘</router-link>
        <router-link to="/check/new">新建检查</router-link>
        <router-link to="/history">历史记录</router-link>
      </nav>
    </header>
    <main class="app-main">
      <router-view />
    </main>
  </div>
</template>

<script>
export default { name: 'App' }
</script>

<style>
body { margin: 0; font-family: -apple-system, 'Microsoft YaHei', sans-serif; background: #f5f6fa; color: #333; }
.app-header { background: #1a237e; color: #fff; padding: 0 24px; display: flex; align-items: center; justify-content: space-between; }
.app-header h1 { font-size: 18px; }
.app-header a { color: #fff; text-decoration: none; }
.app-header nav { display: flex; gap: 16px; }
.app-header nav a { padding: 16px 8px; font-size: 14px; }
.app-header nav a:hover { background: rgba(255,255,255,0.1); }
.app-main { padding: 24px; max-width: 1200px; margin: 0 auto; }
</style>
