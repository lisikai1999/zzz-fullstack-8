<template>
  <div v-if="loading">加载中...</div>
  <div v-else-if="attribution?.factors">
    <div v-for="(data, factor) in attribution.factors" :key="factor" class="factor-row">
      <div class="factor-name">{{ factor }}</div>
      <div class="factor-bar-container">
        <div
          class="factor-bar"
          :style="{
            width: Math.min(Math.abs(data.contribution_pct), 100) + '%',
            backgroundColor: data.contribution >= 0 ? '#89b4fa' : '#fab387',
          }"
        ></div>
      </div>
      <div class="factor-value">{{ (data.contribution * 100).toFixed(2) }}%</div>
    </div>
    <div class="summary" style="margin-top: 12px">
      <p>Alpha (年化): {{ (attribution.alpha_annualized * 100).toFixed(2) }}%</p>
      <p>因子解释: {{ (attribution.explained_return * 100).toFixed(2) }}%</p>
      <p>残差: {{ (attribution.residual_return * 100).toFixed(2) }}%</p>
    </div>
  </div>
  <div v-else>暂无因子归因数据</div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getFactorAttribution } from '../../api/backtests'

const props = defineProps<{ runId: string }>()
const attribution = ref<any>(null)
const loading = ref(true)

onMounted(async () => {
  try {
    const res = await getFactorAttribution(props.runId)
    attribution.value = res.data.attribution
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.factor-row { display: flex; align-items: center; margin: 6px 0; }
.factor-name { width: 80px; font-size: 12px; color: #606266; text-transform: capitalize; }
.factor-bar-container { flex: 1; height: 20px; background: #f5f5f5; border-radius: 3px; }
.factor-bar { height: 100%; border-radius: 3px; transition: width 0.3s; }
.factor-value { width: 80px; text-align: right; font-size: 12px; font-weight: bold; }
.summary { font-size: 13px; color: #606266; }
.summary p { margin: 4px 0; }
</style>
