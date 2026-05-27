<template>
  <div class="backtest-list">
    <h2>回测记录</h2>
    <el-table :data="runs" stripe style="margin-top: 16px" v-loading="loading">
      <el-table-column prop="symbol" label="标的" width="120" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="Sharpe" width="100">
        <template #default="{ row }">
          {{ row.result_metrics?.sharpe_ratio ?? '-' }}
        </template>
      </el-table-column>
      <el-table-column label="收益率" width="120">
        <template #default="{ row }">
          {{ row.result_metrics?.total_return ? (row.result_metrics.total_return * 100).toFixed(2) + '%' : '-' }}
        </template>
      </el-table-column>
      <el-table-column label="最大回撤" width="120">
        <template #default="{ row }">
          {{ row.result_metrics?.max_drawdown ? (row.result_metrics.max_drawdown * 100).toFixed(2) + '%' : '-' }}
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="时间" />
      <el-table-column label="操作" width="100">
        <template #default="{ row }">
          <el-button size="small" @click="$router.push(`/backtest/${row.id}`)">详情</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useBacktestStore } from '../stores/backtest'

const store = useBacktestStore()
const runs = computed(() => store.runs)
const loading = computed(() => store.loading)

function statusType(status: string) {
  if (status === 'completed') return 'success'
  if (status === 'failed') return 'danger'
  if (status === 'running') return 'warning'
  return 'info'
}

onMounted(() => store.fetchRuns())
</script>
