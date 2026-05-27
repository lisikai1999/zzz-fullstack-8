<template>
  <div class="dashboard">
    <h2>仪表盘</h2>
    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="8">
        <el-card>
          <template #header>策略总数</template>
          <div class="stat-number">{{ strategies.length }}</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card>
          <template #header>回测次数</template>
          <div class="stat-number">{{ runs.length }}</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card>
          <template #header>最近回测</template>
          <div class="stat-number" v-if="latestRun">
            {{ latestRun.status }}
          </div>
          <div class="stat-number" v-else>-</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-top: 20px">
      <template #header>最近回测记录</template>
      <el-table :data="runs.slice(0, 10)" stripe>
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
        <el-table-column prop="created_at" label="时间" />
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button size="small" @click="$router.push(`/backtest/${row.id}`)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { onMounted, computed } from 'vue'
import { useStrategyStore } from '../stores/strategy'
import { useBacktestStore } from '../stores/backtest'

const strategyStore = useStrategyStore()
const backtestStore = useBacktestStore()

const strategies = computed(() => strategyStore.strategies)
const runs = computed(() => backtestStore.runs)
const latestRun = computed(() => runs.value[0] || null)

function statusType(status: string) {
  if (status === 'completed') return 'success'
  if (status === 'failed') return 'danger'
  if (status === 'running') return 'warning'
  return 'info'
}

onMounted(() => {
  strategyStore.fetchStrategies()
  backtestStore.fetchRuns()
})
</script>

<style scoped>
.dashboard h2 { color: #303133; }
.stat-number { font-size: 32px; font-weight: bold; color: #409eff; }
</style>
