
import { useEffect, useState } from 'react'

import {
  createAgentExecution,
  getAgentExecutions,
} from '../../api/agents'
import { importAgentExecutionProposals } from '../../api/experiments'

import type {
  AgentExecution,
  AgentExecutionStage,
} from './agentTypes'
import type { StrategyProposalResponse } from '../experiments/simulationTypes'

import './AgentExecutionPanel.css'

interface AgentExecutionPanelProps {
  workspaceId: number | ''
  versionId: number | ''
  horizon: number
  experimentId: number | ''
  experimentVersionId: number | ''
  onImported: (proposals: StrategyProposalResponse[]) => void
}

function formatDate(value: string | null): string {
  if (!value) return '—'

  const date = new Date(value)

  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString()
}

function formatStageName(name: string): string {
  return name.charAt(0).toUpperCase() + name.slice(1)
}

function StageCard({ stage }: { stage: AgentExecutionStage }) {
  return (
    <article className="agent-execution-stage">
      <div className="agent-execution-stage__heading">
        <strong>
          {stage.stage_order}. {formatStageName(stage.stage_name)}
        </strong>
        <span
          className={`agent-execution-status agent-execution-status--${stage.status}`}
        >
          {stage.status.replace('_', ' ')}
        </span>
      </div>

      {stage.error_message && (
        <p className="agent-execution-stage__error" role="alert">
          {stage.error_message}
        </p>
      )}

      {stage.output && (
        <details className="agent-execution-stage__details">
          <summary>View persisted stage report</summary>
          <pre>{JSON.stringify(stage.output, null, 2)}</pre>
        </details>
      )}

      {stage.status === 'pending' && (
        <p className="agent-execution-stage__hint">
          Waiting for the orchestration worker.
        </p>
      )}
    </article>
  )
}

interface ExecutionCardProps {
  execution: AgentExecution
  experimentId: number | ''
  experimentVersionId: number | ''
  importing: boolean
  onImport: (executionId: number) => void
}

function ExecutionCard({
  execution,
  experimentId,
  experimentVersionId,
  importing,
  onImport,
}: ExecutionCardProps) {
  const alreadyImported = execution.imported_into_experiment_id !== null
  const versionMatches =
    experimentVersionId !== '' &&
    execution.environment_version_id === experimentVersionId

  const canImport =
    execution.status === 'completed' &&
    !alreadyImported &&
    experimentId !== '' &&
    versionMatches

  return (
    <article className="agent-execution-card">
      <div className="agent-execution-card__heading">
        <div>
          <h3>Execution #{execution.id}</h3>
          <p>
            Environment version {execution.environment_version_id}
            {' · '}
            {execution.simulation_horizon_hours} hours
          </p>
        </div>

        <span
          className={`agent-execution-status agent-execution-status--${execution.status}`}
        >
          {execution.status.replace('_', ' ')}
        </span>
      </div>

      <div className="agent-execution-card__metadata">
        <span>Queued: {formatDate(execution.queued_at)}</span>
        <span>Started: {formatDate(execution.started_at)}</span>
        <span>Completed: {formatDate(execution.completed_at)}</span>
      </div>

      {execution.error_message && (
        <div className="agent-execution-card__error" role="alert">
          {execution.error_message}
        </div>
      )}

      <div className="agent-execution-stages">
        {execution.stages
          .slice()
          .sort((a, b) => a.stage_order - b.stage_order)
          .map((stage) => (
            <StageCard key={stage.id} stage={stage} />
          ))}
      </div>

      <div className="agent-execution-import">
        {alreadyImported ? (
          <p className="agent-execution-import__status">
            Imported into experiment #{execution.imported_into_experiment_id}
            {execution.imported_at
              ? ` on ${formatDate(execution.imported_at)}`
              : ''}
          </p>
        ) : (
          <>
            <button
              type="button"
              className="agent-button agent-button--secondary"
              onClick={() => onImport(execution.id)}
              disabled={!canImport || importing}
            >
              {importing
                ? 'Importing proposals...'
                : 'Import Strategist Proposals'}
            </button>

            {execution.status !== 'completed' && (
              <p className="agent-execution-import__hint">
                Complete the workflow before importing its proposals.
              </p>
            )}

            {execution.status === 'completed' && experimentId === '' && (
              <p className="agent-execution-import__hint">
                Select an experiment to import proposals.
              </p>
            )}

            {execution.status === 'completed' &&
              experimentId !== '' &&
              !versionMatches && (
                <p className="agent-execution-import__hint">
                  The selected experiment must use environment version{' '}
                  {execution.environment_version_id}.
                </p>
              )}
          </>
        )}
      </div>
    </article>
  )
}

export default function AgentExecutionPanel({
  workspaceId,
  versionId,
  horizon,
  experimentId,
  experimentVersionId,
  onImported,
}: AgentExecutionPanelProps) {
  const [executions, setExecutions] = useState<AgentExecution[]>([])
  const [loading, setLoading] = useState(false)
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [refreshing, setRefreshing] = useState(false)
  const [importingExecutionId, setImportingExecutionId] =
    useState<number | null>(null)

  const hasActiveExecutions = executions.some(
    (execution) =>
      execution.status === 'queued' || execution.status === 'running',
  )

  async function refreshHistory(showLoading = false) {
    if (workspaceId === '') {
      setExecutions([])
      return
    }

    if (showLoading) setLoading(true)
    else setRefreshing(true)

    try {
      const result = await getAgentExecutions(workspaceId)
      setExecutions(result)
      setError('')
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : 'Unable to load agent execution history.',
      )
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  useEffect(() => {
    let active = true

    async function loadHistory() {
      if (workspaceId === '') {
        setExecutions([])
        setLoading(false)
        return
      }

      setLoading(true)
      setError('')

      try {
        const result = await getAgentExecutions(workspaceId)

        if (active) setExecutions(result)
      } catch (requestError) {
        if (active) {
          setError(
            requestError instanceof Error
              ? requestError.message
              : 'Unable to load agent execution history.',
          )
        }
      } finally {
        if (active) setLoading(false)
      }
    }

    void loadHistory()

    return () => {
      active = false
    }
  }, [workspaceId])

  useEffect(() => {
    if (workspaceId === '' || !hasActiveExecutions) return

    let active = true
    let refreshingHistory = false

    const intervalId = window.setInterval(async () => {
      if (refreshingHistory) return

      refreshingHistory = true

      try {
        const result = await getAgentExecutions(workspaceId)

        if (active) {
          setExecutions(result)
          setError('')
        }
      } catch (requestError) {
        if (active) {
          setError(
            requestError instanceof Error
              ? requestError.message
              : 'Unable to refresh agent execution history.',
          )
        }
      } finally {
        refreshingHistory = false
      }
    }, 4000)

    return () => {
      active = false
      window.clearInterval(intervalId)
    }
  }, [workspaceId, hasActiveExecutions])

  async function handleCreateExecution() {
    if (workspaceId === '' || versionId === '' || creating) return

    setCreating(true)
    setError('')
    setSuccess('')

    try {
      const execution = await createAgentExecution({
        environment_version_id: versionId,
        simulation_horizon_hours: horizon,
      })

      setExecutions((current) => [
        execution,
        ...current.filter((item) => item.id !== execution.id),
      ])
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : 'Unable to start the agent workflow.',
      )
    } finally {
      setCreating(false)
    }
  }

  async function handleImportExecution(executionId: number) {
    if (
      experimentId === '' ||
      importingExecutionId !== null
    ) {
      return
    }

    setImportingExecutionId(executionId)
    setError('')
    setSuccess('')

    try {
      const proposals = await importAgentExecutionProposals(
        experimentId,
        executionId,
      )

      onImported(proposals)
      setSuccess(
        `Successfully imported ${proposals.length} proposal(s) into experiment #${experimentId}.`,
      )

      await refreshHistory()
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : 'Unable to import proposals from this execution.',
      )
    } finally {
      setImportingExecutionId(null)
    }
  }

  return (
    <section className="agent-execution-panel">
      <div className="agent-execution-panel__header">
        <div>
          <h2>Persistent agent workflow</h2>
          <p>
            Run Observer, Research, and Strategist sequentially through the
            background orchestration worker. Results are saved for later review.
          </p>
        </div>

        <button
          type="button"
          className="agent-button agent-button--primary"
          onClick={() => void handleCreateExecution()}
          disabled={
            workspaceId === '' ||
            versionId === '' ||
            creating
          }
        >
          {creating ? 'Queueing workflow...' : 'Run Full Agent Workflow'}
        </button>
      </div>

      <p className="agent-execution-panel__note">
        This workflow creates advisory strategy proposals. It does not
        automatically approve proposals or execute simulations.
      </p>

      {error && (
        <div className="agent-alert agent-alert--error" role="alert">
          {error}
        </div>
      )}

      {success && (
        <div className="agent-execution-import__success" role="status">
          {success}
        </div>
      )}

      <div className="agent-execution-history__heading">
        <div>
          <h3>Execution history</h3>
          <p>
            {hasActiveExecutions
              ? 'Active executions refresh automatically every 4 seconds.'
              : 'Saved executions for the selected workspace.'}
          </p>
        </div>

        <button
          type="button"
          className="agent-button agent-button--secondary"
          onClick={() => void refreshHistory()}
          disabled={workspaceId === '' || refreshing || loading}
        >
          {refreshing ? 'Refreshing...' : 'Refresh'}
        </button>
      </div>

      {loading ? (
        <div className="agent-execution-empty" role="status">
          Loading execution history...
        </div>
      ) : executions.length === 0 ? (
        <div className="agent-execution-empty">
          <h3>No agent executions yet</h3>
          <p>
            Run the full workflow to create a persistent execution for this
            workspace.
          </p>
        </div>
      ) : (
        <div className="agent-execution-list">
          {executions.map((execution) => (
            <ExecutionCard
              key={execution.id}
              execution={execution}
              experimentId={experimentId}
              experimentVersionId={experimentVersionId}
              importing={importingExecutionId === execution.id}
              onImport={handleImportExecution}
            />
          ))}
        </div>
      )}
    </section>
  )
}
