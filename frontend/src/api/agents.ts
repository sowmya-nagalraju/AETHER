
import { apiRequest } from './client'

import type {
  AgentRunRequest,
  ObserverReport,
  ResearchReport,
  StrategistReport,
} from '../features/agents/agentTypes'

export function runObserver(
  versionId: number,
  data: AgentRunRequest,
): Promise<ObserverReport> {
  return apiRequest<ObserverReport>(
    `/api/environment-versions/${versionId}/observe`,
    {
      method: 'POST',
      body: data,
    },
  )
}

export function runResearch(
  versionId: number,
  data: AgentRunRequest,
): Promise<ResearchReport> {
  return apiRequest<ResearchReport>(
    `/api/environment-versions/${versionId}/research`,
    {
      method: 'POST',
      body: data,
    },
  )
}

export function runStrategist(
  versionId: number,
  data: AgentRunRequest,
): Promise<StrategistReport> {
  return apiRequest<StrategistReport>(
    `/api/environment-versions/${versionId}/strategize`,
    {
      method: 'POST',
      body: data,
    },
  )
}
