
import { apiRequest } from './client'

import type {
  AgentExecution,
  AgentExecutionCreateRequest,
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

export function createAgentExecution(
  data: AgentExecutionCreateRequest,
): Promise<AgentExecution> {
  return apiRequest<AgentExecution>('/api/agent-executions', {
    method: 'POST',
    body: data,
  })
}

export function getAgentExecutions(
  workspaceId: number,
  offset = 0,
  limit = 20,
): Promise<AgentExecution[]> {
  const query = new URLSearchParams({
    offset: String(offset),
    limit: String(limit),
  })

  return apiRequest<AgentExecution[]>(
    `/api/workspaces/${workspaceId}/agent-executions?${query.toString()}`,
  )
}

export function getAgentExecution(
  executionId: number,
): Promise<AgentExecution> {
  return apiRequest<AgentExecution>(
    `/api/agent-executions/${executionId}`,
  )
}
