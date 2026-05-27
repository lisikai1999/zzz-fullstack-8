<template>
  <el-container class="app-container">
    <el-aside width="200px" class="sidebar">
      <div class="logo">量化回测平台</div>
      <el-menu :default-active="route.path" router>
        <el-menu-item index="/">
          <span>仪表盘</span>
        </el-menu-item>
        <el-menu-item index="/strategies">
          <span>策略管理</span>
        </el-menu-item>
        <el-menu-item index="/backtest">
          <span>回测结果</span>
        </el-menu-item>
        <el-menu-item index="/data">
          <span>数据管理</span>
        </el-menu-item>
      </el-menu>
    </el-aside>
    <el-main>
      <router-view />
    </el-main>
  </el-container>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'
const route = useRoute()
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}
html, body, #app {
  height: 100%;
}
.app-container {
  height: 100%;
}
.sidebar {
  background: #1d1e2c;
  color: #fff;
}
.logo {
  padding: 20px;
  font-size: 16px;
  font-weight: bold;
  color: #409eff;
  text-align: center;
  border-bottom: 1px solid #333;
}
.sidebar .el-menu {
  border-right: none;
  background: #1d1e2c;
}
.sidebar .el-menu-item {
  color: #ccc;
}
.sidebar .el-menu-item.is-active {
  color: #409eff;
  background: #262838;
}
</style>
