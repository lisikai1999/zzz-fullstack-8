<template>
  <div v-if="loading">加载中...</div>
  <div v-else-if="attribution && Object.keys(attribution).length">
    <div v-for="(data, industry) in attribution" :key="industry" class="sector-row">
      <div class="sector-name">{{ industry }}</div>
      <div class="sector-bar-container">
        <div
          class="sector-bar"
          :style="{
            width: Math.min(Math.abs(data.contribution_pct), 100) + '%',
            backgroundColor: data.pnl >= 0 ? '#a6e3a1' : '#f38ba8',
          }"
        ></div>
      </div>
      <div class="sector-value">{{ data.pnl.toFixed(0) }}</div>
    </div>
  </div>
  <div v-else>暂无行业归因数据</div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getSectorAttribution } from '../../api/backtests'

const props = defineProps<{ runId: string }>()
const attribution = ref<any>(null)
const loading = ref(true)

onMounted(async () => {
  try {
    const res = await getSectorAttribution(props.runId)
    attribution.value = res.data.attribution
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.sector-row { display: flex; align-items: center; margin: 4px 0; }
.sector-name { width: 80px; font-size: 12px; color: #909399; }
.sector-bar-container { flex: 1; height: 16px; background: #f0f0f0; border-radius: 3px; }
.sector-bar { height: 100%; border-radius: 3px; transition: width 0.3s; }
.sector-value { width: 60px; text-align: right; font-size: 12px; }
</style>
