import { defineStore } from 'pinia'
import { ref } from 'vue'
import { listStrategies, createStrategy, deleteStrategy } from '../api/strategies'

export const useStrategyStore = defineStore('strategy', () => {
  const strategies = ref<any[]>([])
  const loading = ref(false)

  async function fetchStrategies() {
    loading.value = true
    try {
      const res = await listStrategies()
      strategies.value = res.data.strategies
    } finally {
      loading.value = false
    }
  }

  async function addStrategy(data: { name: string; description: string; code: string }) {
    const res = await createStrategy(data)
    strategies.value.unshift(res.data.strategy)
    return res.data
  }

  async function removeStrategy(id: string) {
    await deleteStrategy(id)
    strategies.value = strategies.value.filter(s => s.id !== id)
  }

  return { strategies, loading, fetchStrategies, addStrategy, removeStrategy }
})
