
import { useEffect, useRef, useState } from 'react'

import {
  approveStrategyProposal,
  createExperiment,
  createExperimentRun,
  generateStrategyProposals,
  getExperiment,
  getExperimentEvaluation,
  getExperiments,
  getStrategyProposals,
  rejectStrategyProposal,
  replayExperimentRun,
} from '../../api/experiments'

import { getWorkspaces } from '../../api/workspaces'
import { getEnvironments, getEnvironmentVersions } from '../../api/environments'

import type { Workspace } from '../../types/workspace'
import type { Environment, EnvironmentVersion } from '../../types/environment'

import type {
  ExperimentResponse,
  ExperimentDetailResponse,
  ExperimentEvaluationResponse,
  SimulationRunResponse,
  SimulationReplayResponse,
  StrategyProposalResponse,
  WaterAllocationOutput,
} from './simulationTypes'

import './ExperimentsPage.css'

function formatQuantity(value: string): string {
  const [integerPart, decimalPart] = value.split('.')
  const formattedInteger = integerPart.replace(/\B(?=(\d{3})+(?!\d))/g, ',')
  const formattedDecimal = decimalPart?.replace(/0+$/, '')

  return formattedDecimal
    ? `${formattedInteger}.${formattedDecimal}`
    : formattedInteger
}

function formatDate(value: string | null): string {
  if (!value) return '—'

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

function escapeCsvValue(value: string | number | null | undefined): string {
  const text = value === null || value === undefined ? '' : String(value)
  return `"${text.replace(/"/g, '""')}"`
}

function escapeHtml(value: string | number | null | undefined): string {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function getExportFilename(name: string): string {
  const safeName = name
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')

  return safeName || 'experiment'
}

function downloadExportFile(
  content: string,
  filename: string,
  mimeType: string,
) {
  const blob = new Blob([content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()

  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function exportExperimentCsv(
  experiment: ExperimentDetailResponse,
  evaluation: ExperimentEvaluationResponse | null,
) {
  const completedRuns = experiment.runs.filter(
    (run) => run.status === 'completed' && run.output !== null,
  )

  const headers = [
    'Experiment ID',
    'Experiment Name',
    'Environment Version ID',
    'Run ID',
    'Run Number',
    'Strategy',
    'Engine Version',
    'Simulation Horizon Hours',
    'Started At',
    'Completed At',
    'Total Available Water (L)',
    'Total Required Water (L)',
    'Total Allocated Water (L)',
    'Total Unmet Demand (L)',
    'Overall Satisfaction (%)',
    'Hospital Satisfaction (%)',
    'Zone Satisfaction (%)',
    'Water Utilization (%)',
    'Constraint Compliance (%)',
    'Constraints Passed',
    'Constraints Total',
  ]

  const rows = completedRuns.map((run) => {
    const output = run.output!
    const metrics = evaluation?.runs.find(
      (item) => item.run_id === run.id,
    )?.metrics

    const passedCount = output.constraints.filter(
      (constraint) => constraint.passed,
    ).length

    return [
      experiment.id,
      experiment.name,
      experiment.environment_version_id,
      run.id,
      run.run_number,
      run.strategy_name,
      run.engine_version,
      run.simulation_horizon_hours,
      run.started_at,
      run.completed_at,
      output.total_available_water,
      metrics?.total_required_water ?? '',
      output.total_allocated_water,
      output.total_unmet_demand,
      metrics?.overall_demand_satisfaction_rate ?? '',
      metrics?.hospital_demand_satisfaction_rate ?? '',
      metrics?.zone_demand_satisfaction_rate ?? '',
      metrics?.water_utilization_rate ?? '',
      metrics?.constraint_compliance_rate ?? '',
      passedCount,
      output.constraints.length,
    ]
  })

  const csv = [
    headers.map(escapeCsvValue).join(','),
    ...rows.map((row) => row.map(escapeCsvValue).join(',')),
  ].join('\r\n')

  const filename = `${getExportFilename(experiment.name)}-results.csv`

  downloadExportFile(csv, filename, 'text/csv;charset=utf-8')
}

function exportExperimentHtmlReport(
  experiment: ExperimentDetailResponse,
  evaluation: ExperimentEvaluationResponse | null,
) {
  const completedRuns = experiment.runs.filter(
    (run) => run.status === 'completed' && run.output !== null,
  )

  const tableRows = completedRuns.map((run) => {
    const output = run.output!
    const metrics = evaluation?.runs.find(
      (item) => item.run_id === run.id,
    )?.metrics

    const passedCount = output.constraints.filter(
      (constraint) => constraint.passed,
    ).length

    const percentage = (value: string | null | undefined) =>
      value === null || value === undefined ? 'Unavailable' : `${value}%`

    const cells = [
      `#${run.run_number}`,
      run.strategy_name,
      run.engine_version,
      `${run.simulation_horizon_hours} hours`,
      metrics?.total_required_water
        ? `${metrics.total_required_water} L`
        : 'Unavailable',
      `${output.total_allocated_water} L`,
      `${output.total_unmet_demand} L`,
      percentage(metrics?.overall_demand_satisfaction_rate),
      percentage(metrics?.hospital_demand_satisfaction_rate),
      percentage(metrics?.zone_demand_satisfaction_rate),
      percentage(metrics?.water_utilization_rate),
      percentage(metrics?.constraint_compliance_rate),
      `${passedCount}/${output.constraints.length}`,
    ]

    return `<tr>${cells
      .map((cell) => `<td>${escapeHtml(cell)}</td>`)
      .join('')}</tr>`
  })

  const generatedAt = new Date().toISOString()

  const html = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>${escapeHtml(experiment.name)} - Simulation Report</title>
<style>
  body {
    font-family: Arial, sans-serif;
    color: #1e293b;
    margin: 36px;
    line-height: 1.5;
  }
  h1, h2 { color: #111827; }
  .metadata {
    background: #f1f5f9;
    padding: 18px;
    border-radius: 8px;
    margin: 20px 0;
  }
  .metadata p { margin: 6px 0; }
  .table-wrap { overflow-x: auto; }
  table {
    border-collapse: collapse;
    width: 100%;
    min-width: 1100px;
    font-size: 12px;
  }
  th, td {
    border: 1px solid #cbd5e1;
    padding: 9px;
    text-align: left;
  }
  th { background: #e2e8f0; }
  tr:nth-child(even) { background: #f8fafc; }
  .note { color: #475569; font-size: 13px; }
  @media print {
    body { margin: 12mm; }
    .table-wrap { overflow: visible; }
  }
</style>
</head>
<body>
<h1>Simulation Experiment Report</h1>

<div class="metadata">
  <p><strong>Experiment:</strong> ${escapeHtml(experiment.name)}</p>
  <p><strong>Experiment ID:</strong> ${experiment.id}</p>
  <p><strong>Environment Version ID:</strong> ${experiment.environment_version_id}</p>
  <p><strong>Description:</strong> ${escapeHtml(experiment.description || 'No description provided.')}</p>
  <p><strong>Created:</strong> ${escapeHtml(experiment.created_at)}</p>
  <p><strong>Report generated (UTC):</strong> ${escapeHtml(generatedAt)}</p>
  <p><strong>Saved runs:</strong> ${experiment.runs.length}</p>
  <p><strong>Completed runs included:</strong> ${completedRuns.length}</p>
  <p><strong>Evaluation version:</strong> ${escapeHtml(evaluation?.evaluation_version || 'Not available')}</p>
</div>

<h2>Strategy Comparison</h2>
<p class="note">
  Results are based on completed saved simulation runs.
  Evaluation metrics are matched by run ID. Unavailable metrics are
  explicitly identified rather than estimated.
</p>

<div class="table-wrap">
<table>
<thead>
<tr>
  <th>Run</th>
  <th>Strategy</th>
  <th>Engine</th>
  <th>Horizon</th>
  <th>Required Water</th>
  <th>Allocated Water</th>
  <th>Unmet Demand</th>
  <th>Overall Satisfaction</th>
  <th>Hospital Satisfaction</th>
  <th>Zone Satisfaction</th>
  <th>Water Utilization</th>
  <th>Constraint Compliance</th>
  <th>Constraints Passed</th>
</tr>
</thead>
<tbody>
${tableRows.length > 0 ? tableRows.join('\n') : '<tr><td colspan="13">No completed simulation runs are available.</td></tr>'}
</tbody>
</table>
</div>

<h2>Report Notes</h2>
<p class="note">
  This report is generated from saved experiment records.
  It does not execute or modify simulations. Constraint counts are taken
  from each saved simulation output.
</p>
</body>
</html>`

  const filename = `${getExportFilename(experiment.name)}-report.html`

  downloadExportFile(html, filename, 'text/html;charset=utf-8')
}

function SimulationResults({ result }: { result: WaterAllocationOutput }) {
  return (
    <div className="experiment-results">
      <div className="experiment-result-heading">
        <div>
          <span className="experiment-kicker">SIMULATION OUTPUT</span>
          <h3>Allocation results</h3>
          <p>
            Environment version #{result.environment_version_id}
            {' · '}
            {result.simulation_horizon_hours} hours
          </p>
        </div>

        <span className="experiment-status experiment-status-completed">
          Completed
        </span>
      </div>

      <div className="experiment-metrics">
        <article>
          <span>AVAILABLE WATER</span>
          <strong>{formatQuantity(result.total_available_water)}</strong>
          <small>Litres</small>
        </article>

        <article>
          <span>ALLOCATED WATER</span>
          <strong>{formatQuantity(result.total_allocated_water)}</strong>
          <small>Litres</small>
        </article>

        <article>
          <span>UNMET DEMAND</span>
          <strong>{formatQuantity(result.total_unmet_demand)}</strong>
          <small>Litres</small>
        </article>
      </div>

      <section className="experiment-allocation-chart">
        <div className="experiment-subheading">
          <h4>Water allocation by destination</h4>
          <span>Allocated vs unmet demand</span>
        </div>

        {result.destinations.length === 0 ? (
          <p className="experiment-no-data">
            No destination data is available for visualization.
          </p>
        ) : (
          <div className="experiment-allocation-chart-list">
            {result.destinations.map((destination) => {
              const required = Number(destination.required_water)
              const allocated = Number(destination.allocated_water)
              const unmet = Number(destination.unmet_demand)

              const hasDemand =
                Number.isFinite(required) &&
                Number.isFinite(allocated) &&
                Number.isFinite(unmet) &&
                required > 0

              const allocatedPercentage = hasDemand
                ? Math.min(100, Math.max(0, (allocated / required) * 100))
                : 0

              const unmetPercentage = hasDemand
                ? Math.min(100, Math.max(0, (unmet / required) * 100))
                : 0

              return (
                <article
                  className="experiment-allocation-chart-item"
                  key={destination.entity_id}
                >
                  <div className="experiment-allocation-chart-heading">
                    <strong>{destination.name}</strong>
                    <span>Priority {destination.priority}/10</span>
                  </div>

                  {hasDemand ? (
                    <>
                      <div
                        className="experiment-allocation-bar"
                        role="img"
                        aria-label={`${destination.name}: ${allocatedPercentage.toFixed(2)} percent allocated, ${unmetPercentage.toFixed(2)} percent unmet`}
                      >
                        <div
                          className="experiment-allocation-bar-allocated"
                          style={{
                            width: `${allocatedPercentage}%`,
                          }}
                        />
                        <div
                          className="experiment-allocation-bar-unmet"
                          style={{
                            width: `${unmetPercentage}%`,
                          }}
                        />
                      </div>

                      <div className="experiment-allocation-chart-values">
                        <span>
                          Allocated: {formatQuantity(destination.allocated_water)} L
                          ({allocatedPercentage.toFixed(2)}%)
                        </span>
                        <span>
                          Unmet: {formatQuantity(destination.unmet_demand)} L
                          ({unmetPercentage.toFixed(2)}%)
                        </span>
                      </div>
                    </>
                  ) : (
                    <p className="experiment-no-data">
                      No demand recorded for this destination.
                    </p>
                  )}
                </article>
              )
            })}
          </div>
        )}

        <div className="experiment-allocation-chart-legend">
          <span>
            <i className="experiment-allocation-legend-allocated" />
            Allocated
          </span>
          <span>
            <i className="experiment-allocation-legend-unmet" />
            Unmet demand
          </span>
        </div>
      </section>

      <section className="experiment-result-section">
        <div className="experiment-subheading">
          <h4>Destination allocation</h4>
          <span>{result.destinations.length} destinations</span>
        </div>

        {result.destinations.length === 0 ? (
          <p className="experiment-no-data">
            No destination results were returned.
          </p>
        ) : (
          <div className="experiment-table-wrap">
            <table className="experiment-table">
              <thead>
                <tr>
                  <th>Destination</th>
                  <th>Priority</th>
                  <th>Required (L)</th>
                  <th>Allocated (L)</th>
                  <th>Unmet (L)</th>
                </tr>
              </thead>

              <tbody>
                {result.destinations.map((destination) => (
                  <tr key={destination.entity_id}>
                    <td>{destination.name}</td>
                    <td>{destination.priority}/10</td>
                    <td>{formatQuantity(destination.required_water)}</td>
                    <td>{formatQuantity(destination.allocated_water)}</td>
                    <td>{formatQuantity(destination.unmet_demand)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="experiment-result-section">
        <div className="experiment-subheading">
          <h4>Constraint validation</h4>
          <span>
            {result.constraints.filter((item) => item.passed).length}
            {' / '}
            {result.constraints.length} passed
          </span>
        </div>

        <div className="experiment-constraint-list">
          {result.constraints.map((constraint) => (
            <article
              className="experiment-constraint"
              key={constraint.constraint_name}
            >
              <div>
                <strong>
                  {constraint.constraint_name.replaceAll('_', ' ')}
                </strong>
                <p>{constraint.explanation}</p>
              </div>

              <span
                className={
                  constraint.passed
                    ? 'constraint-passed'
                    : 'constraint-failed'
                }
              >
                {constraint.passed ? 'Passed' : 'Failed'}
              </span>
            </article>
          ))}
        </div>
      </section>
    </div>
  )
}

function ExperimentEvaluationReport({
  evaluation,
  isLoading,
  error,
}: {
  evaluation: ExperimentEvaluationResponse | null
  isLoading: boolean
  error: string
}) {
  function formatPercentage(value: string | null): string {
    return value === null ? '—' : `${value}%`
  }

  if (isLoading) {
    return (
      <section className="experiment-evaluation">
        <div className="experiment-subheading">
          <h4>Evaluation report</h4>
        </div>
        <div className="experiment-empty experiment-empty-compact">
          Loading saved evaluation metrics...
        </div>
      </section>
    )
  }



  if (error) {
    return (
      <section className="experiment-evaluation">
        <div className="experiment-subheading">
          <h4>Evaluation report</h4>
        </div>
        <div
          className="experiment-message experiment-message-error"
          role="alert"
        >
          {error}
        </div>
      </section>
    )
  }

  if (!evaluation || evaluation.runs.length === 0) {
    return (
      <section className="experiment-evaluation">
        <div className="experiment-subheading">
          <h4>Evaluation report</h4>
          <span>No evaluated runs</span>
        </div>
        <div className="experiment-empty experiment-empty-compact">
          <strong>No completed runs to evaluate</strong>
          <p>
            Complete a simulation run to generate its evaluation metrics.
          </p>
        </div>
      </section>
    )
  }

  return (
    <section className="experiment-evaluation">
      <div className="experiment-subheading">
        <h4>Evaluation report</h4>
        <span>{evaluation.runs.length} evaluated runs</span>
      </div>

      <p className="experiment-comparison-description">
        Metrics are calculated from saved simulation inputs and outputs.
        Evaluation version: {evaluation.evaluation_version}.
      </p>

      {evaluation.runs.map((run) => {
        const metrics = run.metrics

        return (
          <article
            className="experiment-evaluation-run"
            key={run.run_id}
          >
            <div className="experiment-subheading">
              <div>
                <h4>Run #{run.run_number}</h4>
                <span>{run.strategy_name}</span>
              </div>
              <span>{run.engine_version}</span>
            </div>

            <div className="experiment-metrics">
              <article>
                <span>REQUIRED WATER</span>
                <strong>
                  {formatQuantity(metrics.total_required_water)}
                </strong>
                <small>Litres</small>
              </article>

              <article>
                <span>ALLOCATED WATER</span>
                <strong>
                  {formatQuantity(metrics.total_allocated_water)}
                </strong>
                <small>Litres</small>
              </article>

              <article>
                <span>UNMET DEMAND</span>
                <strong>
                  {formatQuantity(metrics.total_unmet_demand)}
                </strong>
                <small>Litres</small>
              </article>

              <article>
                <span>OVERALL SATISFACTION</span>
                <strong>
                  {formatPercentage(
                    metrics.overall_demand_satisfaction_rate,
                  )}
                </strong>
                <small>Demand satisfied</small>
              </article>

              <article>
                <span>HOSPITAL SATISFACTION</span>
                <strong>
                  {formatPercentage(
                    metrics.hospital_demand_satisfaction_rate,
                  )}
                </strong>
                <small>Hospital demand satisfied</small>
              </article>

              <article>
                <span>ZONE SATISFACTION</span>
                <strong>
                  {formatPercentage(
                    metrics.zone_demand_satisfaction_rate,
                  )}
                </strong>
                <small>Zone demand satisfied</small>
              </article>

              <article>
                <span>WATER UTILIZATION</span>
                <strong>
                  {formatPercentage(metrics.water_utilization_rate)}
                </strong>
                <small>Available water allocated</small>
              </article>

              <article>
                <span>CONSTRAINT COMPLIANCE</span>
                <strong>
                  {formatPercentage(metrics.constraint_compliance_rate)}
                </strong>
                <small>
                  {metrics.constraints_passed}/{metrics.constraints_total}
                  {' '}constraints passed
                </small>
              </article>
            </div>
          </article>
        )
      })}
    </section>
  )
}

function SimulationComparison({
  runs,
  evaluation,
}: {
  runs: SimulationRunResponse[]
  evaluation: ExperimentEvaluationResponse | null
}) {
  const completedRuns = runs.filter(
    (run) => run.status === 'completed' && run.output !== null,
  )

  function formatPercentage(value: string | null | undefined): string {
    return value === null || value === undefined ? '—' : `${value}%`
  }

  if (completedRuns.length === 0) {
    return (
      <section className="experiment-comparison">
        <div className="experiment-subheading">
          <h4>Strategy comparison</h4>
          <span>0 comparable runs</span>
        </div>

        <div className="experiment-empty experiment-empty-compact">
          <strong>No completed results to compare</strong>
          <p>
            Complete at least one simulation run to see its actual results
            here.
          </p>
        </div>
      </section>
    )
  }

  return (
    <section className="experiment-comparison">
      <div className="experiment-subheading">
        <h4>Strategy comparison</h4>
        <span>{completedRuns.length} completed runs</span>
      </div>

      <p className="experiment-comparison-description">
        Results are taken from saved simulation runs and their evaluation
        metrics using the same experiment baseline.
      </p>

      <div className="experiment-table-wrap">
        <table className="experiment-table experiment-comparison-table">
          <thead>
            <tr>
              <th>Run</th>
              <th>Strategy</th>
              <th>Required (L)</th>
              <th>Allocated (L)</th>
              <th>Unmet demand (L)</th>
              <th>Overall satisfaction</th>
              <th>Hospital satisfaction</th>
              <th>Zone satisfaction</th>
              <th>Water utilization</th>
              <th>Constraint compliance</th>
              <th>Constraints</th>
            </tr>
          </thead>

          <tbody>
            {completedRuns.map((run) => {
              const output = run.output!
              const evaluationRun = evaluation?.runs.find(
                (item) => item.run_id === run.id,
              )
              const metrics = evaluationRun?.metrics

              const passedCount = output.constraints.filter(
                (constraint) => constraint.passed,
              ).length

              return (
                <tr key={run.id}>
                  <td>#{run.run_number}</td>
                  <td>{run.strategy_name}</td>
                  <td>
                    {metrics
                      ? formatQuantity(metrics.total_required_water)
                      : '—'}
                  </td>
                  <td>{formatQuantity(output.total_allocated_water)}</td>
                  <td>{formatQuantity(output.total_unmet_demand)}</td>
                  <td>
                    {formatPercentage(
                      metrics?.overall_demand_satisfaction_rate,
                    )}
                  </td>
                  <td>
                    {formatPercentage(
                      metrics?.hospital_demand_satisfaction_rate,
                    )}
                  </td>
                  <td>
                    {formatPercentage(
                      metrics?.zone_demand_satisfaction_rate,
                    )}
                  </td>
                  <td>
                    {formatPercentage(metrics?.water_utilization_rate)}
                  </td>
                  <td>
                    {formatPercentage(metrics?.constraint_compliance_rate)}
                  </td>
                  <td>
                    <span
                      className={
                        passedCount === output.constraints.length
                          ? 'constraint-passed'
                          : 'constraint-failed'
                      }
                    >
                      {passedCount}/{output.constraints.length} passed
                    </span>
                  </td>
                </tr>
              )
            })}
          </tbody>

        </table>
      </div>

      <div className="experiment-strategy-chart">
        <div className="experiment-subheading">
          <h4>Strategy performance visualization</h4>
          <span>Evaluation metrics (%)</span>
        </div>

        {completedRuns.map((run) => {
          const metrics = evaluation?.runs.find(
            (item) => item.run_id === run.id,
          )?.metrics

          const chartMetrics = [
            {
              label: 'Demand satisfaction',
              value: metrics?.overall_demand_satisfaction_rate,
              className: 'experiment-chart-satisfaction',
            },
            {
              label: 'Water utilization',
              value: metrics?.water_utilization_rate,
              className: 'experiment-chart-utilization',
            },
          ]

          return (
            <article
              className="experiment-strategy-chart-run"
              key={run.id}
            >
              <div className="experiment-strategy-chart-heading">
                <strong>
                  Run #{run.run_number} · {run.strategy_name}
                </strong>
              </div>

              {chartMetrics.map((metric) => {
                const value =
                  metric.value == null ? null : Number(metric.value)

                const validValue =
                  value !== null &&
                  Number.isFinite(value) &&
                  value >= 0 &&
                  value <= 100

                return (
                  <div
                    className="experiment-strategy-chart-metric"
                    key={metric.label}
                  >
                    <div className="experiment-strategy-chart-label">
                      <span>{metric.label}</span>
                      <strong>
                        {validValue ? `${value.toFixed(2)}%` : '—'}
                      </strong>
                    </div>

                    <div
                      className="experiment-strategy-chart-track"
                      role="img"
                      aria-label={
                        validValue
                          ? `${metric.label}: ${value.toFixed(2)} percent`
                          : `${metric.label}: unavailable`
                      }
                    >
                      {validValue && (
                        <div
                          className={metric.className}
                          style={{ width: `${value}%` }}
                        />
                      )}
                    </div>
                  </div>
                )
              })}
            </article>
          )
        })}

        <div className="experiment-strategy-chart-legend">
          <span>
            <i className="experiment-chart-satisfaction" />
            Demand satisfaction
          </span>
          <span>
            <i className="experiment-chart-utilization" />
            Water utilization
          </span>

        </div>
      </div>

      <div className="experiment-constraint-chart">
        <div className="experiment-subheading">
          <h4>Constraint compliance visualization</h4>
          <span>Passed vs failed constraints</span>
        </div>

        {completedRuns.map((run) => {
          const constraints = run.output!.constraints
          const total = constraints.length
          const passed = constraints.filter(
            (constraint) => constraint.passed,
          ).length
          const failed = total - passed

          const passedPercentage =
            total > 0 ? (passed / total) * 100 : 0
          const failedPercentage =
            total > 0 ? (failed / total) * 100 : 0

          return (
            <article
              className="experiment-constraint-chart-run"
              key={run.id}
            >
              <div className="experiment-strategy-chart-heading">
                <strong>
                  Run #{run.run_number} · {run.strategy_name}
                </strong>
                <span>
                  {total > 0 ? `${passed}/${total} passed` : 'No constraints'}
                </span>
              </div>

              {total > 0 ? (
                <>
                  <div
                    className="experiment-constraint-chart-track"
                    role="img"
                    aria-label={`${passed} constraints passed and ${failed} failed`}
                  >
                    <div
                      className="experiment-constraint-chart-passed"
                      style={{ width: `${passedPercentage}%` }}
                    />
                    <div
                      className="experiment-constraint-chart-failed"
                      style={{ width: `${failedPercentage}%` }}
                    />
                  </div>

                  <div className="experiment-constraint-chart-counts">
                    <span>
                      <i className="experiment-constraint-chart-passed" />
                      Passed: {passed}
                    </span>
                    <span>
                      <i className="experiment-constraint-chart-failed" />
                      Failed: {failed}
                    </span>
                  </div>
                </>
              ) : (
                <p className="experiment-constraint-chart-empty">
                  No constraints were recorded for this run.
                </p>
              )}
            </article>
          )
        })}
      </div>
    </section>
  )
}



function StrategyProposalCard({
  proposal,
  isDeciding,
  isRunning,
  onApprove,
  onReject,
  onRun,
}: {
  proposal: StrategyProposalResponse
  isDeciding: boolean
  isRunning: boolean
  onApprove: () => void
  onReject: () => void
  onRun: () => void
}) {
  return (
    <article className="experiment-proposal-card">
      <div className="experiment-proposal-header">
        <div>
          <h5>{proposal.strategy_name}</h5>
          <span>
            Proposal #{proposal.id} · {proposal.simulation_horizon_hours} hours
          </span>
        </div>

        <span
          className={`experiment-proposal-status experiment-proposal-status-${proposal.status}`}
        >
          {proposal.status.replace('_', ' ')}
        </span>
      </div>

      <div className="experiment-proposal-section">
        <strong>Objective</strong>
        <p>{proposal.objective}</p>
      </div>

      <div className="experiment-proposal-section">
        <strong>Rationale</strong>
        <p>{proposal.rationale}</p>
      </div>

      <div className="experiment-proposal-grid">
        <div className="experiment-proposal-section">
          <strong>Expected benefits</strong>
          {proposal.expected_benefits.length > 0 ? (
            <ul>
              {proposal.expected_benefits.map((benefit, index) => (
                <li key={`${proposal.id}-benefit-${index}`}>{benefit}</li>
              ))}
            </ul>
          ) : (
            <p>No benefits specified.</p>
          )}
        </div>

        <div className="experiment-proposal-section">
          <strong>Risks and trade-offs</strong>
          {proposal.risks.length > 0 ? (
            <ul>
              {proposal.risks.map((risk, index) => (
                <li key={`${proposal.id}-risk-${index}`}>{risk}</li>
              ))}
            </ul>
          ) : (
            <p>No risks specified.</p>
          )}
        </div>
      </div>

      <div className="experiment-proposal-section">
        <strong>Supporting evidence</strong>
        {proposal.supporting_evidence.length > 0 ? (
          <ul>
            {proposal.supporting_evidence.map((evidence, index) => (
              <li key={`${proposal.id}-evidence-${index}`}>{evidence}</li>
            ))}
          </ul>
        ) : (
          <p>No supporting evidence specified.</p>
        )}
      </div>

      <div className="experiment-proposal-provenance">
        <span>Observer: {proposal.observer_version}</span>
        <span>Research: {proposal.research_version}</span>
        <span>Strategist: {proposal.strategist_version}</span>
      </div>

      <div className="experiment-proposal-actions">
        {proposal.status === 'pending' && (
          <>
            <button
              type="button"
              className="primary-button"
              onClick={onApprove}
              disabled={isDeciding || isRunning}
            >
              {isDeciding ? 'Updating...' : 'Approve proposal'}
            </button>

            <button
              type="button"
              className="secondary-button"
              onClick={onReject}
              disabled={isDeciding || isRunning}
            >
              Reject
            </button>
          </>
        )}

        {proposal.status === 'approved' && (
          <button
            type="button"
            className="primary-button"
            onClick={onRun}
            disabled={isRunning || isDeciding}
          >
            {isRunning ? 'Executing...' : 'Execute approved strategy'}
          </button>
        )}

        {proposal.status === 'rejected' && (
          <span className="experiment-proposal-final-note">
            This proposal was rejected and cannot be executed.
          </span>
        )}
      </div>
    </article>
  )
}

interface ExperimentsPageProps {
  initialExperimentId?: number | null
  initialRunId?: number | null
}

export default function ExperimentsPage({
  initialExperimentId = null,
  initialRunId = null,
}: ExperimentsPageProps) {
  const executionInProgressRef = useRef(false)

  const [workspaces, setWorkspaces] = useState<Workspace[]>([])
  const [environments, setEnvironments] = useState<Environment[]>([])
  const [versions, setVersions] = useState<EnvironmentVersion[]>([])

  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState('')
  const [selectedEnvironmentId, setSelectedEnvironmentId] = useState('')
  const [selectedVersionId, setSelectedVersionId] = useState('')

  const [experiments, setExperiments] = useState<ExperimentResponse[]>([])
  const [selectedExperiment, setSelectedExperiment] =
    useState<ExperimentDetailResponse | null>(null)
  const [selectedRunId, setSelectedRunId] = useState<number | null>(null)

  const [evaluation, setEvaluation] =
    useState<ExperimentEvaluationResponse | null>(null)
  const [isEvaluationLoading, setIsEvaluationLoading] = useState(false)
  const [evaluationError, setEvaluationError] = useState('')

  const [replayResult, setReplayResult] =
    useState<SimulationReplayResponse | null>(null)
  const [isReplaying, setIsReplaying] = useState(false)
  const [replayError, setReplayError] = useState('')

  const [experimentName, setExperimentName] = useState('')
  const [experimentDescription, setExperimentDescription] = useState('')
  const [horizon, setHorizon] = useState('24')

  const [proposals, setProposals] = useState<StrategyProposalResponse[]>([])
  const [isGeneratingProposals, setIsGeneratingProposals] = useState(false)
  const [decisionProposalId, setDecisionProposalId] = useState<number | null>(null)
  const [runningProposalId, setRunningProposalId] = useState<number | null>(null)

  const [isLoading, setIsLoading] = useState(true)
  const [isEnvironmentLoading, setIsEnvironmentLoading] = useState(false)
  const [isVersionLoading, setIsVersionLoading] = useState(false)
  const [isCreating, setIsCreating] = useState(false)
  const [isDetailLoading, setIsDetailLoading] = useState(false)

  const [pageError, setPageError] = useState('')
  const [formError, setFormError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    let active = true

    async function loadInitialData() {
      try {
        const [workspaceData, experimentData] = await Promise.all([
          getWorkspaces(),
          getExperiments(),
        ])

        if (!active) return

        setWorkspaces(workspaceData)
        setExperiments(experimentData)

        if (workspaceData.length > 0) {
          setSelectedWorkspaceId(String(workspaceData[0].id))
        }
      } catch {
        if (active) {
          setPageError('Unable to load experiment data. Please try again.')
        }
      } finally {
        if (active) setIsLoading(false)
      }
    }

    void loadInitialData()

    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    if (!selectedWorkspaceId) {
      return
    }

    let active = true

    async function loadEnvironments() {
      setIsEnvironmentLoading(true)
      setEnvironments([])
      setSelectedEnvironmentId('')
      setVersions([])
      setSelectedVersionId('')

      try {
        const data = await getEnvironments(Number(selectedWorkspaceId))

        if (!active) return

        const activeEnvironments = data.filter(
          (environment) => !environment.is_archived,
        )

        setEnvironments(activeEnvironments)

        if (activeEnvironments.length > 0) {
          setSelectedEnvironmentId(String(activeEnvironments[0].id))
        }
      } catch {
        if (active) {
          setPageError('Unable to load environments for this workspace.')
        }
      } finally {
        if (active) setIsEnvironmentLoading(false)
      }
    }

    void loadEnvironments()

    return () => {
      active = false
    }
  }, [selectedWorkspaceId])

  useEffect(() => {
    if (!selectedEnvironmentId) {
      return
    }

    let active = true

    async function loadVersions() {
      setIsVersionLoading(true)
      setVersions([])
      setSelectedVersionId('')

      try {
        const data = await getEnvironmentVersions(
          Number(selectedEnvironmentId),
        )

        if (!active) return

        setVersions(data)

        if (data.length > 0) {
          const latest = data.reduce((current, item) =>
            item.version_number > current.version_number ? item : current,
          )

          setSelectedVersionId(String(latest.id))
        }
      } catch {
        if (active) {
          setPageError('Unable to load environment versions.')
        }
      } finally {
        if (active) setIsVersionLoading(false)
      }
    }

    void loadVersions()

    return () => {
      active = false
    }
  }, [selectedEnvironmentId])

  const selectedExperimentId = selectedExperiment?.id
  const selectedExperimentRunCount = selectedExperiment?.runs.length

  useEffect(() => {
    if (selectedExperimentId === undefined) return

    let active = true

    getStrategyProposals(selectedExperimentId)
      .then((data) => {
        if (active) {
          setProposals(data)
        }
      })
      .catch((error) => {
        if (active) {
          setPageError(
            error instanceof Error
              ? error.message
              : 'Unable to load strategy proposals.',
          )
        }
      })

    return () => {
      active = false
    }
  }, [selectedExperimentId])

  useEffect(() => {
    if (selectedExperimentId === undefined) return

    let active = true

    getExperimentEvaluation(selectedExperimentId)
      .then((data) => {
        if (active) {
          setEvaluation(data)
        }
      })
      .catch((error) => {
        if (active) {
          setEvaluationError(
            error instanceof Error
              ? error.message
              : 'Unable to load evaluation metrics.',
          )
        }
      })
      .finally(() => {
        if (active) {
          setIsEvaluationLoading(false)
        }
      })

    return () => {
      active = false
    }
  }, [selectedExperimentId, selectedExperimentRunCount])

  async function refreshExperiments() {
    const data = await getExperiments()
    setExperiments(data)
  }

  async function handleCreateExperiment(
    event: React.FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    const name = experimentName.trim()
    const description = experimentDescription.trim()

    if (name.length < 3) {
      setFormError('Experiment name must contain at least 3 characters.')
      return
    }

    if (!selectedVersionId) {
      setFormError('Select an environment version first.')
      return
    }

    setIsCreating(true)
    setFormError('')
    setPageError('')
    setNotice('')

    try {
      const created = await createExperiment({
        environment_version_id: Number(selectedVersionId),
        name,
        description: description || null,
      })

      await refreshExperiments()

      const details = await getExperiment(created.id)

      setProposals([])
      setEvaluation(null)
      setEvaluationError('')
      setIsEvaluationLoading(false)
      setSelectedExperiment(details)
      setSelectedRunId(null)
      setExperimentName('')
      setExperimentDescription('')
      setNotice('Experiment created successfully.')
    } catch (error) {
      setFormError(
        error instanceof Error
          ? error.message
          : 'Unable to create the experiment.',
      )
    } finally {
      setIsCreating(false)
    }
  }

  async function handleSelectExperiment(experiment: ExperimentResponse) {
    setSelectedExperiment(null)
    setSelectedRunId(null)
    setProposals([])
    setEvaluation(null)
    setEvaluationError('')
    setIsEvaluationLoading(false)
    setIsDetailLoading(true)
    setPageError('')
    setNotice('')

    try {
      const details = await getExperiment(experiment.id)

      setEvaluation(null)
      setEvaluationError('')
      setIsEvaluationLoading(true)
      setSelectedExperiment(details)
    } catch (error) {
      setPageError(
        error instanceof Error
          ? error.message
          : 'Unable to load experiment details.',
      )
    } finally {
      setIsDetailLoading(false)
    }
  }

  useEffect(() => {
    const experimentId = initialExperimentId

    if (experimentId === null) return

    let active = true

    async function openInitialExperiment() {
      setSelectedExperiment(null)
      setSelectedRunId(null)
      setProposals([])
      setEvaluation(null)
      setEvaluationError('')
      setIsEvaluationLoading(true)
      setPageError('')
      setNotice('')
      setIsDetailLoading(true)

      try {
        const details = await getExperiment(experimentId!)

        if (!active) return

        setSelectedExperiment(details)

        const requestedRun =
          initialRunId === null
            ? null
            : details.runs.find((run) => run.id === initialRunId)

        setSelectedRunId(requestedRun?.id ?? null)
      } catch (error) {
        if (active) {
          setPageError(
            error instanceof Error
              ? error.message
              : 'Unable to open the selected experiment.',
          )
        }
      } finally {
        if (active) {
          setIsDetailLoading(false)
        }
      }
    }

    void openInitialExperiment()

    return () => {
      active = false
    }
  }, [initialExperimentId, initialRunId])

  async function handleGenerateProposals(
    event: React.FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (!selectedExperiment) return

    const hours = Number(horizon)

    if (!Number.isInteger(hours) || hours < 1 || hours > 168) {
      setPageError('Enter a simulation horizon between 1 and 168 hours.')
      return
    }

    setIsGeneratingProposals(true)
    setPageError('')
    setNotice('')

    try {
      const generated = await generateStrategyProposals(
        selectedExperiment.id,
        {
          simulation_horizon_hours: hours,
        },
      )

      setProposals(generated)
      setNotice(
        `${generated.length} strategy proposals generated for review.`,
      )
    } catch (error) {
      setPageError(
        error instanceof Error
          ? error.message
          : 'Unable to generate strategy proposals.',
      )
    } finally {
      setIsGeneratingProposals(false)
    }
  }

  async function handleProposalDecision(
    proposalId: number,
    decision: 'approve' | 'reject',
  ) {
    if (!selectedExperiment) return

    setDecisionProposalId(proposalId)
    setPageError('')
    setNotice('')

    try {
      const updatedProposal =
        decision === 'approve'
          ? await approveStrategyProposal(
              selectedExperiment.id,
              proposalId,
            )
          : await rejectStrategyProposal(
              selectedExperiment.id,
              proposalId,
            )

      setProposals((current) =>
        current.map((proposal) =>
          proposal.id === updatedProposal.id
            ? updatedProposal
            : proposal,
        ),
      )

      setNotice(
        decision === 'approve'
          ? 'Strategy proposal approved. It is ready for execution.'
          : 'Strategy proposal rejected.',
      )
    } catch (error) {
      setPageError(
        error instanceof Error
          ? error.message
          : 'Unable to update the proposal decision.',
      )
    } finally {
      setDecisionProposalId(null)
    }
  }

  async function handleRunApprovedProposal(
    proposal: StrategyProposalResponse,
  ) {
    if (
      !selectedExperiment ||
      proposal.status !== 'approved' ||
      executionInProgressRef.current
    ) {
      return
    }

    executionInProgressRef.current = true
    setRunningProposalId(proposal.id)
    setPageError('')
    setNotice('')

    try {
      const createdRun = await createExperimentRun(
        selectedExperiment.id,
        {
          strategy_proposal_id: proposal.id,
        },
      )

      const refreshed = await getExperiment(selectedExperiment.id)

      setEvaluation(null)
      setEvaluationError('')
      setIsEvaluationLoading(true)
      setSelectedExperiment(refreshed)
      setSelectedRunId(createdRun.id)

      setNotice(
        `Run #${createdRun.run_number} was saved successfully.`,
      )
    } catch (error) {
      setPageError(
        error instanceof Error
          ? error.message
          : 'Unable to execute the approved proposal.',
      )
    } finally {
      executionInProgressRef.current = false
      setRunningProposalId(null)
    }
  }

  async function handleReplayRun() {
  const runToReplay =
    selectedExperiment?.runs.find(
      (run) => run.id === selectedRunId,
    ) ??
    selectedExperiment?.runs[
      (selectedExperiment?.runs.length ?? 0) - 1
    ] ??
    null

  if (
    !selectedExperiment ||
    !runToReplay ||
    runToReplay.status !== 'completed' ||
    !runToReplay.output ||
    isReplaying
  ) {
    return
  }

  setIsReplaying(true)
  setReplayError('')
  setReplayResult(null)

  try {
    const result = await replayExperimentRun(
      selectedExperiment.id,
      runToReplay.id,
    )

    setReplayResult(result)
  } catch (error) {
    setReplayError(
      error instanceof Error
        ? error.message
        : 'Unable to replay this simulation run.',
    )
  } finally {
    setIsReplaying(false)
  }
}

  const selectedRun: SimulationRunResponse | null =
    selectedExperiment?.runs.find(
      (run) => run.id === selectedRunId,
    ) ??
    selectedExperiment?.runs[
      selectedExperiment.runs.length - 1
    ] ??
    null

  const selectedWorkspace = workspaces.find(
    (workspace) => String(workspace.id) === selectedWorkspaceId,
  )

  const selectedEnvironment = environments.find(
    (environment) => String(environment.id) === selectedEnvironmentId,
  )

  const selectedVersion = versions.find(
    (version) => String(version.id) === selectedVersionId,
  )

  return (
    <section className="experiments-page">
      <div className="experiments-toolbar">
        <div>
          <span className="experiment-kicker">CONTROLLED EXECUTION</span>
          <h2>Experiments</h2>
          <p>
            Create repeatable experiments, review agent proposals,
            execute approved strategies, and inspect saved results.
          </p>
        </div>
      </div>

      {pageError && (
        <div
          className="experiment-message experiment-message-error"
          role="alert"
        >
          {pageError}
        </div>
      )}

      {notice && (
        <div
          className="experiment-message experiment-message-success"
          role="status"
        >
          {notice}
        </div>
      )}

      {isLoading ? (
        <section className="panel experiment-loading">
          Loading your experiments...
        </section>
      ) : (
        <>
          <section className="panel experiment-setup">
            <div className="experiment-panel-heading">
              <div>
                <span className="experiment-kicker">
                  EXPERIMENT SETUP
                </span>
                <h3>Create an experiment</h3>
                <p>
                  Choose the immutable environment version used as the
                  experiment baseline.
                </p>
              </div>
            </div>

            <div className="experiment-selection-grid">
              <label>
                Workspace
                <select
                  value={selectedWorkspaceId}
                  onChange={(event) => {
                    setSelectedWorkspaceId(event.target.value)
                    setEnvironments([])
                    setSelectedEnvironmentId('')
                    setVersions([])
                    setSelectedVersionId('')
                  }}
                >
                  <option value="">Select workspace</option>
                  {workspaces.map((workspace) => (
                    <option
                      key={workspace.id}
                      value={workspace.id}
                    >
                      {workspace.name}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                Environment
                <select
                  value={selectedEnvironmentId}
                  onChange={(event) => {
                    setSelectedEnvironmentId(event.target.value)
                    setVersions([])
                    setSelectedVersionId('')
                  }}
                  disabled={!selectedWorkspaceId || isEnvironmentLoading}
                >
                  <option value="">
                    {isEnvironmentLoading
                      ? 'Loading...'
                      : 'Select environment'}
                  </option>
                  {environments.map((environment) => (
                    <option
                      key={environment.id}
                      value={environment.id}
                    >
                      {environment.name}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                Baseline version
                <select
                  value={selectedVersionId}
                  onChange={(event) =>
                    setSelectedVersionId(event.target.value)
                  }
                  disabled={!selectedEnvironmentId || isVersionLoading}
                >
                  <option value="">
                    {isVersionLoading
                      ? 'Loading...'
                      : 'Select version'}
                  </option>
                  {versions.map((version) => (
                    <option
                      key={version.id}
                      value={version.id}
                    >
                      Version {version.version_number}
                      {version.version_number ===
                      Math.max(
                        ...versions.map((item) => item.version_number),
                      )
                        ? ' — Latest'
                        : ''}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            {selectedVersion && (
              <div className="experiment-baseline-note">
                <strong>Selected baseline:</strong>{' '}
                {selectedWorkspace?.name} / {selectedEnvironment?.name} /
                Version {selectedVersion.version_number}
                <span>
                  Runs will remain associated with this version.
                </span>
              </div>
            )}

            <form
              className="experiment-create-form"
              onSubmit={handleCreateExperiment}
            >
              <div className="experiment-form-grid">
                <label>
                  Experiment name
                  <input
                    value={experimentName}
                    onChange={(event) =>
                      setExperimentName(event.target.value)
                    }
                    placeholder="e.g. Priority allocation baseline"
                    minLength={3}
                    maxLength={100}
                    required
                  />
                </label>

                <label>
                  Description <span>(optional)</span>
                  <input
                    value={experimentDescription}
                    onChange={(event) =>
                      setExperimentDescription(event.target.value)
                    }
                    placeholder="What are you investigating?"
                    maxLength={1000}
                  />
                </label>
              </div>

              {formError && (
                <p className="experiment-inline-error" role="alert">
                  {formError}
                </p>
              )}

              <button
                type="submit"
                className="primary-button"
                disabled={isCreating || !selectedVersionId}
              >
                {isCreating
                  ? 'Creating experiment...'
                  : 'Create experiment'}
              </button>
            </form>
          </section>

          <div className="experiments-content-grid">
            <section className="panel experiment-list-panel">
              <div className="experiment-panel-heading">
                <div>
                  <span className="experiment-kicker">
                    SAVED RECORDS
                  </span>
                  <h3>Your experiments</h3>
                </div>
                <span className="experiment-count">
                  {experiments.length}
                </span>
              </div>

              {experiments.length === 0 ? (
                <div className="experiment-empty">
                  <strong>No experiments yet</strong>
                  <p>
                    Create an experiment above to start saving simulation
                    runs.
                  </p>
                </div>
              ) : (
                <div className="experiment-list">
                  {experiments.map((experiment) => (
                    <button
                      type="button"
                      key={experiment.id}
                      className={`experiment-list-item ${
                        selectedExperiment?.id === experiment.id
                          ? 'experiment-list-item-active'
                          : ''
                      }`}
                      onClick={() =>
                        void handleSelectExperiment(experiment)
                      }
                    >
                      <span className="experiment-list-item-title">
                        {experiment.name}
                      </span>
                      <span className="experiment-list-item-description">
                        {experiment.description || 'No description'}
                      </span>
                      <span className="experiment-list-item-meta">
                        Experiment #{experiment.id} ·{' '}
                        {formatDate(experiment.created_at)}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </section>

            <section className="panel experiment-detail-panel">
              {isDetailLoading ? (
                <div className="experiment-empty">
                  Loading experiment details...
                </div>
              ) : !selectedExperiment ? (
                <div className="experiment-empty">
                  <strong>Select an experiment</strong>
                  <p>
                    Choose a saved experiment to inspect its baseline and
                    run history.
                  </p>
                </div>
              ) : (
                <>
                  <div className="experiment-detail-heading">

<div className="experiment-export-actions">
  <button
    type="button"
    className="secondary-button"
    onClick={() =>
      exportExperimentCsv(selectedExperiment, evaluation)
    }
    disabled={
      selectedExperiment.runs.every(
        (run) => run.status !== 'completed' || run.output === null,
      )
    }
  >
    Export CSV
  </button>

  <button
    type="button"
    className="secondary-button"
    onClick={() =>
      exportExperimentHtmlReport(selectedExperiment, evaluation)
    }
  >
    Download report
  </button>
</div>

                    <div>
                      <span className="experiment-kicker">
                        EXPERIMENT #{selectedExperiment.id}
                      </span>
                      <h3>{selectedExperiment.name}</h3>
                      <p>
                        {selectedExperiment.description ||
                          'No description provided.'}
                      </p>
                    </div>

                    <span className="experiment-version-chip">
                      Version ID {selectedExperiment.environment_version_id}
                    </span>
                  </div>

                  <section className="experiment-run-panel">
                    <div>
                      <h4>Strategy proposal generation</h4>
                      <p>
                        Generate strategies for review before any
                        persistent simulation is executed.
                      </p>
                    </div>

                    <form onSubmit={handleGenerateProposals}>
                      <label>
                        Horizon
                        <span>Hours · 1–168</span>
                        <input
                          type="number"
                          min="1"
                          max="168"
                          step="1"
                          value={horizon}
                          onChange={(event) =>
                            setHorizon(event.target.value)
                          }
                          disabled={isGeneratingProposals}
                        />
                      </label>

                      <button
                        type="submit"
                        className="primary-button"
                        disabled={
                          isGeneratingProposals ||
                          decisionProposalId !== null ||
                          runningProposalId !== null
                        }
                      >
                        {isGeneratingProposals
                          ? 'Generating proposals...'
                          : 'Generate proposals'}
                      </button>
                    </form>

                    <p className="experiment-horizon-note">
                      Available water and connection capacities are treated
                      as total quantities for a run. The horizon is metadata,
                      not a time-stepped simulation.
                    </p>
                  </section>

                  <section className="experiment-proposals">
                    <div className="experiment-subheading">
                      <div>
                        <h4>Strategy proposals</h4>
                        <span>
                          Review and decide before execution
                        </span>
                      </div>
                      <span>{proposals.length} proposals</span>
                    </div>

                    {isGeneratingProposals ? (
                      <div className="experiment-empty experiment-empty-compact">
                        Generating strategy proposals...
                      </div>
                    ) : proposals.length === 0 ? (
                      <div className="experiment-empty experiment-empty-compact">
                        <strong>No proposals generated</strong>
                        <p>
                          Generate proposals to review the available
                          allocation strategies.
                        </p>
                      </div>
                    ) : (
                      <div className="experiment-proposal-list">
                        {proposals.map((proposal) => (
                          <StrategyProposalCard
                            key={proposal.id}
                            proposal={proposal}
                            isDeciding={
                              decisionProposalId === proposal.id
                            }
                            isRunning={runningProposalId !== null}
                            onApprove={() =>
                              void handleProposalDecision(
                                proposal.id,
                                'approve',
                              )
                            }
                            onReject={() =>
                              void handleProposalDecision(
                                proposal.id,
                                'reject',
                              )
                            }
                            onRun={() =>
                              void handleRunApprovedProposal(proposal)
                            }
                          />
                        ))}
                      </div>
                    )}
                  </section>

                  <section className="experiment-history">
                    <div className="experiment-subheading">
                      <h4>Run history</h4>
                      <span>
                        {selectedExperiment.runs.length} saved runs
                      </span>
                    </div>

                    {selectedExperiment.runs.length === 0 ? (
                      <div className="experiment-empty experiment-empty-compact">
                        <strong>No runs recorded</strong>
                        <p>
                          Approve a strategy proposal and execute it to
                          create the first persistent result.
                        </p>
                      </div>
                    ) : (
                      <div className="experiment-run-list">
                        {selectedExperiment.runs.map((run) => (
                          <button
                            type="button"
                            key={run.id}
                            className={`experiment-run-item ${
                              selectedRun?.id === run.id
                                ? 'experiment-run-item-active'
                                : ''
                            }`}
                            onClick={() => {
                              setSelectedRunId(run.id)
                            }}
                          >
                            <span>
                              <strong>Run #{run.run_number}</strong>
                              <small>{run.strategy_name}</small>
                            </span>

                            <span
                              className={`experiment-status experiment-status-${run.status}`}
                            >
                              {run.status}
                            </span>

                            <span className="experiment-run-date">
                              {formatDate(run.created_at)}
                            </span>
                          </button>
                        ))}
                      </div>
                    )}
                  </section>

                  <SimulationComparison
                    runs={selectedExperiment.runs}
                    evaluation={evaluation}
                  />

                  <ExperimentEvaluationReport
                    evaluation={evaluation}
                    isLoading={isEvaluationLoading}
                    error={evaluationError}
                  />

                  {selectedRun && (
                    <section className="experiment-selected-run">
                      <div className="experiment-subheading">
                        <h4>
                          Run #{selectedRun.run_number} details
                        </h4>
                        <span>{selectedRun.engine_version}</span>
                      </div>

                      <div className="experiment-run-metadata">
                        <div>
                          <span>Started</span>
                          <strong>
                            {formatDate(selectedRun.started_at)}
                          </strong>
                        </div>

                        <div>
                          <span>Completed</span>
                          <strong>
                            {formatDate(selectedRun.completed_at)}
                          </strong>
                        </div>

                        <div>
                          <span>Horizon</span>
                          <strong>
                            {selectedRun.simulation_horizon_hours} hours
                          </strong>
                        </div>

                        <div>
                          <span>Strategy proposal</span>
                          <strong>
                            {selectedRun.strategy_proposal_id
                              ? `#${selectedRun.strategy_proposal_id}`
                              : 'Not linked'}
                          </strong>
                        </div>
                      </div>

                      {selectedRun.status === 'completed' &&
                      selectedRun.output ? (
                        <SimulationResults result={selectedRun.output} />
                      ) : selectedRun.status === 'failed' ? (
                        <div className="experiment-message experiment-message-error">
                          {selectedRun.error_message ||
                            'This simulation run failed.'}
                        </div>
                      ) : (
                        <div className="experiment-empty">
                          This run has no completed output yet.
                        </div>
                      )}

                        {selectedRun.status === 'completed' &&
                          selectedRun.output && (
                            <div className="experiment-replay-panel">
                              <div className="experiment-replay-actions">
                                <div>
                                  <h5>Reproducibility check</h5>
                                  <p>
                                    Replay uses the saved input snapshot and does not
                                    create a new run.
                                  </p>
                                </div>

                                <button
                                  type="button"
                                  onClick={handleReplayRun}
                                  disabled={isReplaying}
                                >
                                  {isReplaying
                                    ? 'Replaying…'
                                    : 'Replay saved run'}
                                </button>
                              </div>

                              {replayError && (
                                <div
                                  className="experiment-message experiment-message-error"
                                  role="alert"
                                >
                                  {replayError}
                                </div>
                              )}

                              {replayResult?.run_id === selectedRun.id && (
                                <>
                                  <div
                                    className={`experiment-message ${
                                      replayResult.reproduced
                                        ? 'experiment-message-success'
                                        : 'experiment-message-error'
                                    }`}
                                    role="status"
                                    aria-live="polite"
                                  >
                                    {replayResult.reproduced
                                      ? 'Reproduced: replay output exactly matches the saved output.'
                                      : 'Mismatch: replay output differs from the saved output.'}
                                  </div>

                                  <div className="experiment-replay-comparison">
                                    <div>
                                      <h5>Original saved output</h5>
                                      <SimulationResults
                                        result={replayResult.original_output}
                                      />
                                    </div>

                                    <div>
                                      <h5>Replay output</h5>
                                      <SimulationResults
                                        result={replayResult.replay_output}
                                      />
                                    </div>
                                  </div>
                                </>
                              )}
                            </div>
                          )}
                    </section>
                  )}
                </>
              )}
            </section>
          </div>
        </>
      )}
    </section>
  )
}
