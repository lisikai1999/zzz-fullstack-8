<template>
  <div ref="chartContainer" style="width: 100%; height: 300px;"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { createChart, ColorType } from 'lightweight-charts'
import type { IChartApi } from 'lightweight-charts'

const props = defineProps<{
  segments: any[]
}>()

const chartContainer = ref<HTMLElement>()
let chart: IChartApi | null = null

onMounted(() => {
  if (!chartContainer.value || !props.segments?.length) return

  chart = createChart(chartContainer.value, {
    layout: {
      background: { type: ColorType.Solid, color: '#1e1e2e' },
      textColor: '#cdd6f4',
    },
    grid: {
      vertLines: { color: '#313244' },
      horzLines: { color: '#313244' },
    },
  })

  const isSeries = chart.addHistogramSeries({
    color: '#89b4fa',
    priceScaleId: 'sharpe',
  })

  const oosSeries = chart.addHistogramSeries({
    color: '#a6e3a1',
    priceScaleId: 'sharpe',
  })

  const isData = props.segments.map((seg: any, i: number) => ({
    time: seg.is_start,
    value: seg.is_metrics?.sharpe_ratio ?? 0,
  }))

  const oosData = props.segments.map((seg: any) => ({
    time: seg.oos_start,
    value: seg.oos_metrics?.sharpe_ratio ?? 0,
  }))

  isSeries.setData(isData)
  oosSeries.setData(oosData)
  chart.timeScale().fitContent()
})

onBeforeUnmount(() => {
  chart?.remove()
})
</script>
