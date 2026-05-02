<template>
  <el-container direction="vertical" class="app-shell">
    <el-header class="app-header">
      <div class="header-brand">
        <el-icon :size="22" color="#409eff"><Monitor /></el-icon>
        <span class="brand-text">云平台安全检查工具</span>
      </div>
      <el-menu
        mode="horizontal"
        :ellipsis="false"
        :default-active="$route.path"
        router
        class="header-menu"
      >
        <el-menu-item index="/">
          <el-icon><HomeFilled /></el-icon>
          <span>仪表盘</span>
        </el-menu-item>
        <el-menu-item index="/check/new">
          <el-icon><CirclePlusFilled /></el-icon>
          <span>新建检查</span>
        </el-menu-item>
        <el-menu-item index="/history">
          <el-icon><Clock /></el-icon>
          <span>历史记录</span>
        </el-menu-item>
      </el-menu>
    </el-header>
    <el-main class="app-main">
      <router-view />
    </el-main>
  </el-container>
</template>

<script>
export default { name: 'App' }
</script>
