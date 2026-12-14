
export interface WaterAllocationRequest {
  simulation_horizon_hours?: number
}

export interface AllocationResult {
  source_entity_id: number
  target_entity_id: number
  allocated_water: string
  unit: 'litres'
}

export interface DestinationResult {
  entity_id: number
  name: string
  required_water: string
  allocated_water: string
  unmet_demand: string
  priority: number
}

export interface ConstraintResult {
  constraint_name: string
  passed: boolean
  actual_value: string | null
  expected_limit: string | null
  explanation: string
}

export interface WaterAllocationOutput {
  environment_version_id: number
  simulation_horizon_hours: number
  total_available_water: string
  total_allocated_water: string
  total_unmet_demand: string
  allocations: AllocationResult[]
  destinations: DestinationResult[]
  constraints: ConstraintResult[]
}

export interface ExperimentCreate {
  environment_version_id: number
  name: string
  description?: string | null
}

export interface ExperimentResponse {
  id: number
  environment_version_id: number
  name: string
  description: string | null
  created_at: string
  updated_at: string
}

export type SimulationStrategyKey =
  | 'priority_first'
  | 'proportional'
  | 'essential_services_first'

export type SimulationRunStatus =
  | 'pending'
  | 'running'
  | 'completed'
  | 'failed'

export interface SimulationRunResponse {
  id: number
  experiment_id: number
  strategy_proposal_id: number | null
  run_number: number
  strategy_name: string
  status: SimulationRunStatus
  simulation_horizon_hours: number
  engine_version: string
  input_snapshot: Record<string, unknown>
  output: WaterAllocationOutput | null
  error_message: string | null
  started_at: string | null
  completed_at: string | null
  created_at: string
}

export interface ExperimentDetailResponse extends ExperimentResponse {
  runs: SimulationRunResponse[]
}

export interface ExperimentRunCreate {
  strategy_proposal_id: number
}

export type StrategyProposalStatus =
  | 'pending'
  | 'approved'
  | 'rejected'

export interface StrategyProposalGenerate {
  simulation_horizon_hours: number
}

export interface StrategyProposalResponse {
  id: number
  experiment_id: number
  environment_version_id: number
  strategy_key: SimulationStrategyKey
  strategy_name: string
  simulation_horizon_hours: number
  objective: string
  rationale: string
  expected_benefits: string[]
  risks: string[]
  supporting_evidence: string[]
  observer_version: string
  research_version: string
  strategist_version: string
  status: StrategyProposalStatus
  approved_by_user_id: number | null
  approved_at: string | null
  rejected_by_user_id: number | null
  rejected_at: string | null
  created_at: string
}

export interface EvaluationMetrics {
  total_required_water: string
  total_allocated_water: string
  total_unmet_demand: string

  overall_demand_satisfaction_rate: string | null
  hospital_demand_satisfaction_rate: string | null
  zone_demand_satisfaction_rate: string | null
  water_utilization_rate: string | null

  constraints_passed: number
  constraints_total: number
  constraint_compliance_rate: string | null
}

export interface ExperimentEvaluationRun {
  run_id: number
  run_number: number
  strategy_name: string
  engine_version: string
  simulation_horizon_hours: number
  completed_at: string
  metrics: EvaluationMetrics
}

export interface ExperimentEvaluationResponse {
  experiment_id: number
  evaluation_version: string
  runs: ExperimentEvaluationRun[]
}

export interface SimulationReplayResponse {
  run_id: number
  experiment_id: number
  strategy_name: string
  engine_version: string
  reproduced: boolean
  original_output: WaterAllocationOutput
  replay_output: WaterAllocationOutput
}
