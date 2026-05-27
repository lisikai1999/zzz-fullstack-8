<template>
  <div class="wf-detail" v-if="wfRun">
    <div class="header">
      <h2>Walk-Forward 分析 - {{ wfRun.symbol }}</h2>
      <el-tag :type="statusType(wfRun.status)" size="large">{{ wfRun.status }}</el-tag>
    </div>

    <div v-if="wfRun.status === 'running' || wfRun.status === 'pending'" style="margin-top: 20px">
      <el-progress :percentage="50" :indeterminate="true" />
      <p>Walk-Forward 分析执行中...</p>
    </div>

    <div v-if="wfRun.status === 'failed'" style="margin-top: 20px">
      <el-alert type="error" title="执行失败" show-icon />
    </div>

    <template v-if="wfRun.status === 'completed'">
      <el-card style="margin-top: 20px">
        <template #header>配置参数</template>
        <el-descriptions :column="4" border>
          <el-descriptions-item label="IS窗口">{{ wfRun.is_window_days }}天</el-descriptions-item>
          <el-descriptions-item label="OOS窗口">{{ wfRun.oos_window_days }}天</el-descriptions-item>
          <el-descriptions-item label="步进">{{ wfRun.step_days }}天</el-descriptions-item>
          <el-descriptions-item label="锚定模式">{{ wfRun.anchored ? '是' : '否' }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <el-card style="margin-top: 20px">
        <template #header>过拟合检测结果</template>
        <OverfittingPanel :wf-result="wfResultData" />
      </el-card>

      <el-card style="margin-top: 20px">
        <template #header>IS / OOS 逐段对比</template>
        <el-table :data="wfRun.segments" stripe>
          <el-table-column prop="is_start" label="IS开始" width="110" />
          <el-table-column prop="is_end" label="IS结束" width="110" />
          <el-table-column prop="oos_start" label="OOS开始" width="110" />
          <el-table-column prop="oos_end" label="OOS结束" width="110" />
          <el-table-column label="IS Sharpe" width="100">
            <template #default="{ row }">
              {{ row.is_metrics?.sharpe_ratio?.toFixed(2) ?? '-' }}
            </template>
          </el-table-column>
          <el-table-column label="OOS Sharpe" width="100">
            <template #default="{ row }">
              <span :class="{ degraded: isDegraded(row) }">
                {{ row.oos_metrics?.sharpe_ratio?.toFixed(2) ?? '-' }}
              </span>
            </template>
          </el-table-column>
          <el-table-column label="IS收益率" width="100">
            <template #default="{ row }">
              {{ row.is_metrics?.total_return ? (row.is_metrics.total_return * 100).toFixed(1) + '%' : '-' }}
            </template>
          </el-table-column>
          <el-table-column label="OOS收益率" width="100">
            <template #default="{ row }">
              {{ row.oos_metrics?.total_return ? (row.oos_metrics.total_return * 100).toFixed(1) + '%' : '-' }}
            </template>
          </el-table-column>
          <el-table-column label="IS最大回撤" width="110">
            <template #default="{ row }">
              {{ row.is_metrics?.max_drawdown ? (row.is_metrics.max_drawdown * 100).toFixed(1) + '%' : '-' }}
            </template>
          </el-table-column>
          <el-table-column label="OOS最大回撤" width="110">
            <template #default="{ row }">
              {{ row.oos_metrics?.max_drawdown ? (row.oos_metrics.max_drawdown * 100).toFixed(1) + '%' : '-' }}
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import { getWalkForward } from '../api/backtests'
import OverfittingPanel from '../components/analytics/OverfittingPanel.vue'

const route = useRoute()
const wfId = route.params.id as string

const wfRun = ref<any>(null)
let pollTimer: ReturnType<typeof setInterval> | null = null

const wfResultData = computed(() => {
  if (!wfRun.value) return null
  const segments = wfRun.value.segments || []
  const isShareps = segments.map((s: any) => s.is_metrics?.sharpe_ratio ?? 0)
  const oosShareps = segments.map((s: any) => s.oos_metrics?.sharpe_ratio ?? 0)
  const avgIs = isShareps.length ? isShareps.reduce((a: number, b: number) => a + b, 0) / isShareps.length : 0
  const avgOos = oosShareps.length ? oosShareps.reduce((a: number, b: number) => a + b, 0) / oosShareps.length : 0
  const degradation = avgIs !== 0 ? avgOos / avgIs : 0

  return {
    segments,
    avg_is_sharpe: avgIs,
    avg_oos_sharpe: avgOos,
    degradation_ratio: degradation,
    is_overfit: wfRun.value.is_overfit,
    deflated_sharpe: wfRun.value.deflated_sharpe,
  }
})

function isDegraded(row: any) {
  const isSharpe = row.is_metrics?.sharpe_ratio ?? 0
  const oosSharpe = row.oos_metrics?.sharpe_ratio ?? 0
  return isSharpe > 0 && oosSharpe < isSharpe * 0.5
}

function statusType(status: string) {
  if (status === 'completed') return 'success'
  if (status === 'failed') return 'danger'
  if (status === 'running') return 'warning'
  return 'info'
}

async function fetchData() {
  const res = await getWalkForward(wfId)
  wfRun.value = res.data
}

onMounted(async () => {
  await fetchData()
  if (wfRun.value?.status === 'pending' || wfRun.value?.status === 'running') {
    pollTimer = setInterval(async () => {
      await fetchData()
      if (wfRun.value?.status === 'completed' || wfRun.value?.status === 'failed') {
        if (pollTimer) clearInterval(pollTimer)
      }
    }, 3000)
  }
})

onBeforeUnmount(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<style scoped>
.header { display: flex; justify-content: space-between; align-items: center; }
.degraded { color: #f56c6c; font-weight: bold; }
</style>
