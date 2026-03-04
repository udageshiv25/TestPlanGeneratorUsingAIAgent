import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

// JIRA Settings
export const saveJiraSettings = async (settings: {
  baseUrl: string
  username: string
  apiToken: string
  timeout?: number
}) => {
  const response = await api.post('/settings/jira', settings)
  return response.data
}

export const getJiraSettings = async () => {
  const response = await api.get('/settings/jira')
  return response.data
}

export const testJiraConnection = async () => {
  const response = await api.post('/jira/test-connection')
  return response.data
}

// LLM Settings
export const saveLLMSettings = async (settings: {
  provider: string
  endpoint: string
  apiKey?: string
  deploymentName?: string
  apiVersion?: string
  timeout?: number
  maxRetries?: number
}) => {
  const response = await api.post('/settings/llm', settings)
  return response.data
}

export const getLLMSettings = async () => {
  const response = await api.get('/settings/llm')
  return response.data
}

export const getLLMModels = async () => {
  const response = await api.get('/settings/llm/models')
  return response.data
}

// JIRA Tickets
export const fetchJiraTicket = async (ticketId: string, userId: string) => {
  const response = await api.post('/jira/fetch', { ticketId, userId })
  return response.data
}

export const getRecentTickets = async (limit: number = 10) => {
  const response = await api.get(`/jira/recent?limit=${limit}`)
  return response.data
}

// Templates
export const uploadTemplate = async (file: File, userId: string = 'system') => {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('user_id', userId)

  const response = await api.post('/templates/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
  return response.data
}

export const getTemplates = async (activeOnly: boolean = false) => {
  const response = await api.get(`/templates?active_only=${activeOnly}`)
  return response.data
}

export const activateTemplate = async (templateId: string) => {
  const response = await api.post(`/templates/${templateId}/activate`)
  return response.data
}

export const deleteTemplate = async (templateId: string) => {
  const response = await api.delete(`/templates/${templateId}`)
  return response.data
}

// Test Plan Generation
export const generateTestPlan = async (data: {
  ticketId: string
  userId: string
  templateId?: string
  userInstructions?: string
}) => {
  const response = await api.post('/testplan/generate', data)
  return response.data
}

export const getUserHistory = async (userId: string, limit: number = 10) => {
  const response = await api.get(`/testplan/history/user/${userId}?limit=${limit}`)
  return response.data
}

export const getTicketHistory = async (ticketId: string, limit: number = 5) => {
  const response = await api.get(`/testplan/history/ticket/${ticketId}?limit=${limit}`)
  return response.data
}

export const getTestPlan = async (testPlanId: string) => {
  const response = await api.get(`/testplan/${testPlanId}`)
  return response.data
}

export const deleteTestPlan = async (testPlanId: string) => {
  const response = await api.delete(`/testplan/${testPlanId}`)
  return response.data
}

export const getGenerationStats = async () => {
  const response = await api.get('/testplan/stats/recent')
  return response.data
}

export default api
