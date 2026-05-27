import client from './client'

export function listStrategies() {
  return client.get('/strategies')
}

export function createStrategy(data: { name: string; description: string; code: string }) {
  return client.post('/strategies', data)
}

export function getStrategy(id: string) {
  return client.get(`/strategies/${id}`)
}

export function updateStrategy(id: string, data: { name?: string; description?: string }) {
  return client.put(`/strategies/${id}`, data)
}

export function deleteStrategy(id: string) {
  return client.delete(`/strategies/${id}`)
}

export function listVersions(strategyId: string) {
  return client.get(`/strategies/${strategyId}/versions`)
}

export function createVersion(strategyId: string, data: { code: string; commit_message: string }) {
  return client.post(`/strategies/${strategyId}/versions`, data)
}

export function getTemplates() {
  return client.get('/strategies/templates')
}

export function getTemplate(name: string) {
  return client.get(`/strategies/templates/${name}`)
}
