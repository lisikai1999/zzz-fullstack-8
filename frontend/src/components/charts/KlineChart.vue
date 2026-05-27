<template>
  <div ref="chartContainer" style="width: 100%; height: 400px;"></div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { createChart, ColorType, CrosshairMode } from 'lightweight-charts'
import type { IChartApi } from 'lightweight-charts'

const props = defineProps<{
  bars: any[]
  trades: any[]
}>()

const chartContainer = ref<HTMLElement>()
let chart: IChartApi | null = null

function renderChart() {
  if (chart) {
    chart.remove()
    chart = null
  }
  if (!chartContainer.value || !props.bars?.length) return

  chart = createChart(chartContainer.value, {
    layout: {
      background: { type: ColorType.Solid, color: '#1e1e2e' },
      textColor: '#cdd6f4',
    },
    grid: {
      vertLines: { color: '#313244' },
      horzLines: { color: '#313244' },
    },
    crosshair: { mode: CrosshairMode.Normal },
    rightPriceScale: { borderColor: '#45475a' },
    timeScale: { borderColor: '#45475a', timeVisible: true },
  })

  const candleSeries = chart.addCandlestickSeries({
    upColor: '#a6e3a1',
    downColor: '#f38ba8',
    borderUpColor: '#a6e3a1',
    borderDownColor: '#f38ba8',
    wickUpColor: '#a6e3a1',
    wickDownColor: '#f38ba8',
  })

  const ohlcData = props.bars.map((bar: any) => {
    const time = bar.trade_date?.split('T')[0] || bar.trade_date?.split(' ')[0] || ''
    return {
      time,
      open: bar.open,
      high: bar.high,
      low: bar.low,
      close: bar.close,
    }
  }).filter((d: any) => d.time)

  candleSeries.setData(ohlcData)

  if (props.trades?.length) {
    const markers = props.trades.map((t: any) => ({
      time: t.timestamp?.split('T')[0] || t.timestamp?.split(' ')[0] || '',
      position: t.direction === 'BUY' ? 'belowBar' as const : 'aboveBar' as const,
      color: t.direction === 'BUY' ? '#89dceb' : '#fab387',
      shape: t.direction === 'BUY' ? 'arrowUp' as const : 'arrowDown' as const,
      text: `${t.direction === 'BUY' ? 'B' : 'S'} ${t.price?.toFixed(2) ?? ''}`,
    })).filter((m: any) => m.time)

    markers.sort((a: any, b: any) => a.time.localeCompare(b.time))
    candleSeries.setMarkers(markers)
  }

  const volumeSeries = chart.addHistogramSeries({
    color: '#585b70',
    priceFormat: { type: 'volume' },
    priceScaleId: 'volume',
  })

  chart.priceScale('volume').applyOptions({
    scaleMargins: { top: 0.8, bottom: 0 },
  })

  const volData = props.bars.map((bar: any) => {
    const time = bar.trade_date?.split('T')[0] || bar.trade_date?.split(' ')[0] || ''
    return {
      time,
      value: bar.volume,
      color: bar.close >= bar.open ? '#a6e3a144' : '#f38ba844',
    }
  }).filter((d: any) => d.time)

  volumeSeries.setData(volData)

  chart.timeScale().fitContent()
}

watch(() => [props.bars, props.trades], () => {
  renderChart()
}, { deep: true })

onMounted(() => {
  renderChart()
})

onBeforeUnmount(() => {
  chart?.remove()
})
</script>
