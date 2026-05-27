<template>
  <div class="backtest-detail" v-if="run">
    <div class="header">
      <h2>回测详情 - {{ run.symbol }}</h2>
      <el-tag :type="statusType(run.status)" size="large">{{ run.status }}</el-tag>
    </div>

    <div v-if="run.status === 'running'" style="margin-top: 20px">
      <el-progress :percentage="50" :indeterminate="true" />
      <p>回测执行中...</p>
    </div>

    <div v-if="run.status === 'failed'" style="margin-top: 20px">
      <el-alert type="error" :title="run.error_message || '未知错误'" show-icon />
    </div>

    <template v-if="run.status === 'completed'">
      <el-row :gutter="16" style="margin-top: 20px">
        <el-col :span="6" v-for="(value, key) in metricsDisplay" :key="key">
          <el-card shadow="hover">
            <div class="metric-label">{{ key }}</div>
            <div class="metric-value">{{ value }}</div>
          </el-card>
        </el-col>
      </el-row>

      <el-row :gutter="16" style="margin-top: 20px">
        <el-col :span="16">
          <el-card>
            <template #header>K线 & 交易信号</template>
            <KlineChart :bars="ohlcvBars" :trades="run.trades" />
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card>
            <template #header>净值曲线</template>
            <EquityCurve :equity-curve="run.equity_curve" />
          </el-card>
        </el-col>
      </el-row>

      <el-row :gutter="16" style="margin-top: 20px">
        <el-col :span="12">
          <el-card>
            <template #header>行业归因</template>
            <SectorAttribution :run-id="run.id" />
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card>
            <template #header>因子归因</template>
            <FactorAttribution :run-id="run.id" />
          </el-card>
        </el-col>
      </el-row>

      <el-card style="margin-top: 20px">
        <template #header>交易记录</template>
        <el-table :data="run.trades" stripe max-height="400">
          <el-table-column prop="timestamp" label="时间" width="180" />
          <el-table-column prop="direction" label="方向" width="80">
            <template #default="{ row }">
              <el-tag :type="row.direction === 'BUY' ? 'success' : 'danger'" size="small">
                {{ row.direction }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="quantity" label="数量" width="100" />
          <el-table-column prop="price" label="价格" width="100">
            <template #default="{ row }">{{ row.price?.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="commission" label="手续费" width="100">
            <template #default="{ row }">{{ row.commission?.toFixed(2) }}</template>
          </el-table-column>
        </el-table>
      </el-card>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useBacktestStore } from '../stores/backtest'
import KlineChart from '../components/charts/KlineChart.vue'
import EquityCurve from '../components/charts/EquityCurve.vue'
import SectorAttribution from '../components/analytics/SectorAttribution.vue'
import FactorAttribution from '../components/analytics/FactorAttribution.vue'
import client from '../api/client'

const route = useRoute()
const store = useBacktestStore()
const runId = route.params.id as string
let pollTimer: number | null = null

const run = computed(() => store.currentRun)
const ohlcvBars = ref<any[]>([])

async function fetchBars() {
  const r = run.value
  if (!r || !r.symbol || !r.start_date || !r.end_date) return
  try {
    const res = await client.get(`/data/ohlcv/${r.symbol}`, {
      params: { start_date: r.start_date, end_date: r.end_date, freq: 'daily' },
    })
    ohlcvBars.value = res.data.data || []
  } catch {
    ohlcvBars.value = []
  }
}

const metricsDisplay = computed(() => {
  const m = run.value?.result_metrics
  if (!m) return {}
  return {
    'Sharpe': m.sharpe_ratio?.toFixed(2) ?? '-',
    '年化收益': ((m.annual_return ?? 0) * 100).toFixed(2) + '%',
    '最大回撤': ((m.max_drawdown ?? 0) * 100).toFixed(2) + '%',
    '胜率': ((m.win_rate ?? 0) * 100).toFixed(1) + '%',
    'Sortino': m.sortino_ratio?.toFixed(2) ?? '-',
    'Calmar': m.calmar_ratio?.toFixed(2) ?? '-',
    '盈亏比': m.profit_factor?.toFixed(2) ?? '-',
    '总交易': m.total_trades ?? 0,
  }
})

function statusType(status: string) {
  if (status === 'completed') return 'success'
  if (status === 'failed') return 'danger'
  if (status === 'running') return 'warning'
  return 'info'
}

watch(() => run.value?.status, async (newStatus) => {
  if (newStatus === 'completed') {
    await fetchBars()
  }
})

onMounted(async () => {
  await store.fetchRun(runId)
  if (run.value?.status === 'pending' || run.value?.status === 'running') {
    pollTimer = store.pollRun(runId) as unknown as number
  }
  if (run.value?.status === 'completed') {
    await fetchBars()
  }
})

onBeforeUnmount(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<style scoped>
.header { display: flex; justify-content: space-between; align-items: center; }
.metric-label { color: #909399; font-size: 12px; }
.metric-value { font-size: 24px; font-weight: bold; color: #303133; margin-top: 4px; }
</style>
