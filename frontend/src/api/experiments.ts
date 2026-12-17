
import { apiRequest } from './client'

import type {
  ExperimentCreate,
  ExperimentDetailResponse,
  ExperimentResponse,
  ExperimentRunCreate,
  SimulationRunResponse,
  SimulationReplayResponse,
  ExperimentEvaluationResponse,
  StrategyProposalGenerate,
  StrategyProposalResponse,
} from '../features/experiments/simulationTypes'

export function createExperiment(
  data: ExperimentCreate,
): Promise<ExperimentResponse> {
  return apiRequest<ExperimentResponse>('/api/experiments', {
    method: 'POST',
    body: data,
  })
}

export function getExperiments(
  environmentVersionId?: number,
): Promise<ExperimentResponse[]> {
  const query = environmentVersionId === undefined
    ? ''
    : `?environment_version_id=${environmentVersionId}`

  return apiRequest<ExperimentResponse[]>(`/api/experiments${query}`)
}

export function getExperiment(
  experimentId: number,
): Promise<ExperimentDetailResponse> {
  return apiRequest<ExperimentDetailResponse>(
    `/api/experiments/${experimentId}`,
  )
}

export function generateStrategyProposals(
  experimentId: number,
  data: StrategyProposalGenerate,
): Promise<StrategyProposalResponse[]> {
  return apiRequest<StrategyProposalResponse[]>(
    `/api/experiments/${experimentId}/proposals`,
    {
      method: 'POST',
      body: data,
    },
  )
}

export function importAgentExecutionProposals(
  experimentId: number,
  agentExecutionId: number,
): Promise<StrategyProposalResponse[]> {
  return apiRequest<StrategyProposalResponse[]>(
    `/api/experiments/${experimentId}/proposals/from-agent-execution`,
    {
      method: 'POST',
      body: {
        agent_execution_id: agentExecutionId,
      },
    },
  )
}

export function getStrategyProposals(
  experimentId: number,
): Promise<StrategyProposalResponse[]> {
  return apiRequest<StrategyProposalResponse[]>(
    `/api/experiments/${experimentId}/proposals`,
  )
}

export function approveStrategyProposal(
  experimentId: number,
  proposalId: number,
): Promise<StrategyProposalResponse> {
  return apiRequest<StrategyProposalResponse>(
    `/api/experiments/${experimentId}/proposals/${proposalId}/approve`,
    {
      method: 'POST',
    },
  )
}

export function rejectStrategyProposal(
  experimentId: number,
  proposalId: number,
): Promise<StrategyProposalResponse> {
  return apiRequest<StrategyProposalResponse>(
    `/api/experiments/${experimentId}/proposals/${proposalId}/reject`,
    {
      method: 'POST',
    },
  )
}

export function createExperimentRun(
  experimentId: number,
  data: ExperimentRunCreate,
): Promise<SimulationRunResponse> {
  return apiRequest<SimulationRunResponse>(
    `/api/experiments/${experimentId}/runs`,
    {
      method: 'POST',
      body: data,
    },
  )
}

export function replayExperimentRun(
  experimentId: number,
  runId: number,
): Promise<SimulationReplayResponse> {
  return apiRequest<SimulationReplayResponse>(
    `/api/experiments/${experimentId}/runs/${runId}/replay`,
    {
      method: 'POST',
    },
  )
}

export function getExperimentEvaluation(
  experimentId: number,
): Promise<ExperimentEvaluationResponse> {
  return apiRequest<ExperimentEvaluationResponse>(
    `/api/experiments/${experimentId}/evaluation`,
  )
}
