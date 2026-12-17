
export type FindingSeverity = 'info' | 'warning' | 'critical'

export interface AgentFinding {
  severity: FindingSeverity
  code: string
  title: string
  description: string
  affected_entity_ids: number[]
}

export interface ReservoirObservation {
  entity_id: number
  name: string
  available_water: string
  unit: string
}

export interface DemandObservation {
  entity_id: number
  name: string
  entity_type: 'Hospital' | 'Zone'
  required_water: string
  priority: number
  incoming_capacity: string
  capacity_gap: string
}

export interface ConnectionObservation {
  source_entity_id: number
  target_entity_id: number
  capacity: string
  unit: string
}

export interface ObserverReport {
  agent_name: 'observer'
  agent_version: string
  environment_version_id: number
  simulation_horizon_hours: number
  total_available_water: string
  total_required_water: string
  supply_demand_balance: string
  reservoirs: ReservoirObservation[]
  demands: DemandObservation[]
  connections: ConnectionObservation[]
  findings: AgentFinding[]
}

export type ResearchStrategyKey =
  | 'priority_first'
  | 'proportional'
  | 'essential_services_first'

export interface ResearchStrategyAssessment {
  strategy_key: ResearchStrategyKey
  strategy_name: string
  allocation_mechanism: string
  potential_advantages: string[]
  tradeoffs: string[]
  suitable_conditions: string[]
  evidence_basis: string[]
  performance_status: 'not_simulated'
}

export interface ResearchReport {
  agent_name: 'research'
  agent_version: string
  environment_version_id: number
  simulation_horizon_hours: number
  source_agent_version: string
  key_findings: AgentFinding[]
  strategy_assessments: ResearchStrategyAssessment[]
  research_scope: string
}

export interface StrategyProposal {
  strategy_key: ResearchStrategyKey
  strategy_name: string
  objective: string
  rationale: string
  expected_benefits: string[]
  risks: string[]
  supporting_evidence: string[]
  approval_status: 'pending_approval'
  performance_status: 'not_simulated'
}

export interface StrategistReport {
  agent_name: 'strategist'
  agent_version: string
  environment_version_id: number
  simulation_horizon_hours: number
  source_agent_version: string
  strategy_proposals: StrategyProposal[]
  decision_scope: string
}

export interface AgentRunRequest {
  simulation_horizon_hours: number
}

export type AgentExecutionStatus =
  | 'queued'
  | 'running'
  | 'completed'
  | 'failed'

export type AgentExecutionStageName =
  | 'observer'
  | 'research'
  | 'strategist'

export type AgentExecutionStageStatus =
  | 'pending'
  | 'running'
  | 'completed'
  | 'failed'

export interface AgentExecutionStage {
  id: number
  execution_id: number
  stage_name: AgentExecutionStageName
  stage_order: number
  status: AgentExecutionStageStatus
  output: Record<string, unknown> | null
  error_message: string | null
  started_at: string | null
  completed_at: string | null
  created_at: string
}

export interface AgentExecution {
  id: number
  workspace_id: number
  environment_version_id: number
  requested_by_id: number
  simulation_horizon_hours: number
  status: AgentExecutionStatus
  error_message: string | null
  queued_at: string
  started_at: string | null
  completed_at: string | null
  imported_into_experiment_id: number | null
  imported_by_user_id: number | null
  imported_at: string | null
  stages: AgentExecutionStage[]
}

export interface AgentExecutionCreateRequest {
  environment_version_id: number
  simulation_horizon_hours: number
}
