<template>
  <div ref="chartContainer" style="width: 100%; height: 300px;"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { createChart, ColorType } from 'lightweight-charts'
import type { IChartApi } from 'lightweight-charts'

const props = defineProps<{
  equityCurve: any[]
}>()

const chartContainer = ref<HTMLElement>()
let chart: IChartApi | null = null

onMounted(() => {
  if (!chartContainer.value || !props.equityCurve?.length) return

  chart = createChart(chartContainer.value, {
    layout: {
      background: { type: ColorType.Solid, color: '#1e1e2e' },
      textColor: '#cdd6f4',
    },
    grid: {
      vertLines: { color: '#313244' },
      horzLines: { color: '#313244' },
    },
    rightPriceScale: { borderColor: '#45475a' },
    timeScale: { borderColor: '#45475a' },
  })

  const equitySeries = chart.addAreaSeries({
    topColor: 'rgba(137, 180, 250, 0.4)',
    bottomColor: 'rgba(137, 180, 250, 0.0)',
    lineColor: '#89b4fa',
    lineWidth: 2,
  })

  const data = props.equityCurve.map((p: any) => ({
    time: p.timestamp?.split('T')[0] || p.timestamp?.split(' ')[0] || '',
    value: p.equity,
  })).filter((d: any) => d.time)

  equitySeries.setData(data)

  // Drawdown series
  const equities = props.equityCurve.map(p => p.equity)
  let runningMax = equities[0]
  const ddData = props.equityCurve.map((p: any, i: number) => {
    runningMax = Math.max(runningMax, equities[i])
    const dd = (equities[i] - runningMax) / runningMax
    return {
      time: p.timestamp?.split('T')[0] || p.timestamp?.split(' ')[0] || '',
      value: dd * 100,
    }
  }).filter((d: any) => d.time)

  const ddSeries = chart.addAreaSeries({
    topColor: 'rgba(243, 139, 168, 0.0)',
    bottomColor: 'rgba(243, 139, 168, 0.3)',
    lineColor: '#f38ba8',
    lineWidth: 1,
    priceScaleId: 'drawdown',
  })

  chart.priceScale('drawdown').applyOptions({
    scaleMargins: { top: 0.7, bottom: 0 },
  })

  ddSeries.setData(ddData)
  chart.timeScale().fitContent()
})

onBeforeUnmount(() => {
  chart?.remove()
})
</script>
