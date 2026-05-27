import client from './client'

export function submitBacktest(data: {
  strategy_version_id: string
  symbol: string
  start_date: string
  end_date: string
  initial_capital?: number
  commission_rate?: number
  slippage_bps?: number
  params?: Record<string, any>
}) {
  return client.post('/backtests', data)
}

export function listBacktests(strategyId?: string) {
  const params = strategyId ? { strategy_id: strategyId } : {}
  return client.get('/backtests', { params })
}

export function getBacktest(runId: string) {
  return client.get(`/backtests/${runId}`)
}

export function getEquityCurve(runId: string) {
  return client.get(`/backtests/${runId}/equity`)
}

export function getTrades(runId: string) {
  return client.get(`/backtests/${runId}/trades`)
}

export function getMetrics(runId: string) {
  return client.get(`/analytics/${runId}/metrics`)
}

export function getSectorAttribution(runId: string) {
  return client.get(`/analytics/${runId}/sector`)
}

export function getFactorAttribution(runId: string) {
  return client.get(`/analytics/${runId}/factor`)
}

export function submitWalkForward(data: {
  strategy_version_id: string
  symbol: string
  start_date: string
  end_date: string
  is_window_days?: number
  oos_window_days?: number
  step_days?: number
  anchored?: boolean
}) {
  return client.post('/backtests/walk-forward', data)
}

export function getWalkForward(wfId: string) {
  return client.get(`/backtests/walk-forward/${wfId}`)
}
