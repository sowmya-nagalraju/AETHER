
import { useEffect, useMemo, useState } from 'react'
import { getExperiment, getExperiments } from '../../api/experiments'
import type {
  SimulationRunResponse,
  SimulationRunStatus,
} from '../experiments/simulationTypes'
import './HistoryPage.css'

interface HistoryRun extends SimulationRunResponse {
  experimentName: string
}

interface HistoryPageProps {
  onOpenExperiment: (experimentId: number, runId: number) => void
}

const statusLabels: Record<SimulationRunStatus, string> = {
  pending: 'Pending',
  running: 'Running',
  completed: 'Completed',
  failed: 'Failed',
}

function formatDate(value: string | null): string {
  if (!value) return 'Not available'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Not available'

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

export default function HistoryPage({
  onOpenExperiment,
}: HistoryPageProps) {
  const [runs, setRuns] = useState<HistoryRun[]>([])
  const [experimentOptions, setExperimentOptions] = useState<
    { id: number; name: string }[]
  >([])
  const [statusFilter, setStatusFilter] = useState('all')
  const [experimentFilter, setExperimentFilter] = useState('all')
  const [isLoading, setIsLoading] = useState(true)
  const [pageError, setPageError] = useState('')
  const [failedExperimentLoads, setFailedExperimentLoads] = useState(0)

  useEffect(() => {
    let active = true

    async function loadHistory() {
      setIsLoading(true)
      setPageError('')
      setFailedExperimentLoads(0)

      try {
        const experiments = await getExperiments()

        if (!active) return

        setExperimentOptions(
          experiments.map((experiment) => ({
            id: experiment.id,
            name: experiment.name,
          })),
        )

        const results = await Promise.all(
          experiments.map(async (experiment) => {
            try {
              const details = await getExperiment(experiment.id)

              return details.runs.map((run) => ({
                ...run,
                experimentName: experiment.name,
              }))
            } catch {
              return null
            }
          }),
        )

        if (!active) return

        const successfulResults = results.filter(
          (result): result is HistoryRun[] => result !== null,
        )

        setFailedExperimentLoads(
          results.filter((result) => result === null).length,
        )

        const allRuns = successfulResults
          .flat()
          .sort(
            (a, b) =>
              new Date(b.created_at).getTime() -
              new Date(a.created_at).getTime(),
          )

        setRuns(allRuns)
      } catch (error) {
        if (active) {
          setPageError(
            error instanceof Error
              ? error.message
              : 'Unable to load simulation history. Please try again.',
          )
        }
      } finally {
        if (active) setIsLoading(false)
      }
    }

    void loadHistory()

    return () => {
      active = false
    }
  }, [])

  const filteredRuns = useMemo(() => {
    return runs.filter((run) => {
      const matchesStatus =
        statusFilter === 'all' || run.status === statusFilter

      const matchesExperiment =
        experimentFilter === 'all' ||
        run.experiment_id === Number(experimentFilter)

      return matchesStatus && matchesExperiment
    })
  }, [runs, statusFilter, experimentFilter])

  const completedCount = runs.filter(
    (run) => run.status === 'completed',
  ).length

  const failedCount = runs.filter(
    (run) => run.status === 'failed',
  ).length

  return (
    <section className="history-page">
      <header className="history-header">
        <div>
          <span className="history-eyebrow">ACTIVITY RECORDS</span>
          <h1>Simulation History</h1>
          <p>
            Review previous simulation runs across your experiments.
          </p>
        </div>
      </header>

      <div className="history-summary">
        <article className="history-summary-card">
          <span className="history-summary-label">Total runs</span>
          <strong>{runs.length}</strong>
        </article>

        <article className="history-summary-card">
          <span className="history-summary-label">Completed</span>
          <strong>{completedCount}</strong>
        </article>

        <article className="history-summary-card">
          <span className="history-summary-label">Failed</span>
          <strong>{failedCount}</strong>
        </article>
      </div>

      <section className="history-content">
        <div className="history-toolbar">
          <div>
            <h2>All simulation runs</h2>
            <p>
              {filteredRuns.length} of {runs.length} runs shown
            </p>
          </div>

          <div className="history-filters">
            <label>
              <span>Status</span>
              <select
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value)}
              >
                <option value="all">All statuses</option>
                <option value="pending">Pending</option>
                <option value="running">Running</option>
                <option value="completed">Completed</option>
                <option value="failed">Failed</option>
              </select>
            </label>

            <label>
              <span>Experiment</span>
              <select
                value={experimentFilter}
                onChange={(event) =>
                  setExperimentFilter(event.target.value)
                }
              >
                <option value="all">All experiments</option>
                {experimentOptions.map((experiment) => (
                  <option key={experiment.id} value={experiment.id}>
                    {experiment.name}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </div>

        {isLoading ? (
          <div className="history-message">
            <span className="history-loader" />
            <p>Loading simulation history...</p>
          </div>
        ) : pageError ? (
          <div className="history-message history-message-error">
            <h3>History could not be loaded</h3>
            <p>{pageError}</p>
          </div>
        ) : runs.length === 0 ? (
          <div className="history-message">
            <div className="history-empty-icon">↗</div>
            <h3>No simulation runs yet</h3>
            <p>
              Once you execute a simulation in an experiment, its record
              will appear here.
            </p>
          </div>
        ) : filteredRuns.length === 0 ? (
          <div className="history-message">
            <h3>No matching runs</h3>
            <p>Try changing or clearing the selected filters.</p>
            <button
              className="history-reset-button"
              onClick={() => {
                setStatusFilter('all')
                setExperimentFilter('all')
              }}
            >
              Clear filters
            </button>
          </div>
        ) : (
          <div className="history-table-wrapper">
            <table className="history-table">
              <thead>
                <tr>
                  <th>Experiment</th>
                  <th>Run</th>
                  <th>Strategy</th>
                  <th>Status</th>
                  <th>Recorded</th>
                  <th />
                </tr>
              </thead>

              <tbody>
                {filteredRuns.map((run) => (
                  <tr key={`${run.experiment_id}-${run.id}`}>
                    <td>
                      <span className="history-experiment-name">
                        {run.experimentName}
                      </span>
                    </td>

                    <td>
                      <span className="history-run-number">
                        #{run.run_number}
                      </span>
                    </td>

                    <td>{run.strategy_name}</td>

                    <td>
                      <span
                        className={`history-status history-status-${run.status}`}
                      >
                        <span className="history-status-dot" />
                        {statusLabels[run.status]}
                      </span>
                    </td>

                    <td className="history-date">
                      {formatDate(
                        run.completed_at ?? run.started_at ?? run.created_at,
                      )}
                    </td>

                    <td>
                      <button
                        type="button"
                        className="history-open-button"
                        onClick={() =>
                          onOpenExperiment(run.experiment_id, run.id)
                        }
                      >
                        Open experiment
                        <span aria-hidden="true">→</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {!isLoading && failedExperimentLoads > 0 && (
          <p className="history-partial-warning">
            History loaded with {failedExperimentLoads} experiment
            {failedExperimentLoads === 1 ? '' : 's'} unavailable. Some
            records may be missing.
          </p>
        )}
      </section>
    </section>
  )
}
