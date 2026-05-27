import { defineStore } from 'pinia'
import { ref } from 'vue'
import { listBacktests, getBacktest } from '../api/backtests'

export const useBacktestStore = defineStore('backtest', () => {
  const runs = ref<any[]>([])
  const currentRun = ref<any>(null)
  const loading = ref(false)

  async function fetchRuns(strategyId?: string) {
    loading.value = true
    try {
      const res = await listBacktests(strategyId)
      runs.value = res.data.runs
    } finally {
      loading.value = false
    }
  }

  async function fetchRun(runId: string) {
    loading.value = true
    try {
      const res = await getBacktest(runId)
      currentRun.value = res.data
    } finally {
      loading.value = false
    }
  }

  function pollRun(runId: string, interval = 2000) {
    const timer = setInterval(async () => {
      const res = await getBacktest(runId)
      currentRun.value = res.data
      if (res.data.status === 'completed' || res.data.status === 'failed') {
        clearInterval(timer)
      }
    }, interval)
    return timer
  }

  return { runs, currentRun, loading, fetchRuns, fetchRun, pollRun }
})
