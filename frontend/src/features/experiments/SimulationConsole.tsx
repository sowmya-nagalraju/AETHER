
import { useState } from 'react'

import { runWaterAllocationSimulation } from '../../api/simulations'
import type { WaterAllocationOutput } from './simulationTypes'

import './SimulationConsole.css'

interface SimulationConsoleProps {
  versionId: number
}

function formatQuantity(value: string): string {
  const [integerPart, decimalPart] = value.split('.')

  const formattedInteger = integerPart.replace(
    /\B(?=(\d{3})+(?!\d))/g,
    ',',
  )

  const formattedDecimal = decimalPart?.replace(/0+$/, '')

  return formattedDecimal
    ? `${formattedInteger}.${formattedDecimal}`
    : formattedInteger
}

export default function SimulationConsole({
  versionId,
}: SimulationConsoleProps) {
  const [horizon, setHorizon] = useState('24')
  const [result, setResult] = useState<WaterAllocationOutput | null>(null)
  const [isRunning, setIsRunning] = useState(false)
  const [error, setError] = useState('')

  async function handleRunSimulation() {
    const hours = Number(horizon)

    if (!Number.isInteger(hours) || hours < 1 || hours > 168) {
      setError('Enter a simulation horizon between 1 and 168 hours.')
      return
    }

    setIsRunning(true)
    setError('')
    setResult(null)

    try {
      const data = await runWaterAllocationSimulation(versionId, {
        simulation_horizon_hours: hours,
      })

      setResult(data)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to execute the simulation.',
      )
    } finally {
      setIsRunning(false)
    }
  }

  return (
    <section className="simulation-console">
      <div className="simulation-console-header">
        <div>
          <span className="world-model-kicker">DETERMINISTIC ENGINE</span>
          <h3>Simulation Console</h3>
          <p>
            Execute a water-allocation simulation against the selected
            environment version.
          </p>
        </div>

        <span className="simulation-version-label">
          Version #{versionId}
        </span>
      </div>

      <div className="simulation-run-controls">
        <label htmlFor="simulation-horizon">
          Simulation horizon
          <span className="simulation-input-unit">Hours · 1–168</span>
        </label>

        <input
          id="simulation-horizon"
          type="number"
          min="1"
          max="168"
          step="1"
          value={horizon}
          onChange={(event) => setHorizon(event.target.value)}
          disabled={isRunning}
        />

        <button
          type="button"
          className="primary-button"
          onClick={handleRunSimulation}
          disabled={isRunning}
        >
          {isRunning ? 'Running simulation...' : 'Run simulation'}
        </button>
      </div>

      <p className="simulation-horizon-note">
        The current engine treats available water and connection capacities
        as total quantities for the run. The horizon is recorded as metadata;
        this is not yet a time-stepped simulation.
      </p>

      {error && (
        <div className="simulation-error" role="alert">
          {error}
        </div>
      )}

      {isRunning && (
        <div className="simulation-loading" role="status">
          Executing deterministic water-allocation model...
        </div>
      )}

      {!result && !isRunning && !error && (
        <div className="simulation-empty">
          <strong>No simulation results yet</strong>
          <span>
            Configure the horizon and run the engine to inspect allocation
            results and constraint checks.
          </span>
        </div>
      )}

      {result && (
        <div className="simulation-results">
          <div className="simulation-results-heading">
            <div>
              <h4>Simulation results</h4>
              <p>
                Calculated from environment version #{result.environment_version_id}
                {' '}· {result.simulation_horizon_hours} hours
              </p>
            </div>

            <span className="simulation-result-status">
              Execution completed
            </span>
          </div>

          <div className="simulation-metrics">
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

          <section className="simulation-result-section">
            <div className="simulation-section-heading">
              <h4>Destination allocation</h4>
              <span>{result.destinations.length} destinations</span>
            </div>

            {result.destinations.length === 0 ? (
              <p className="simulation-no-data">
                No destination results were returned.
              </p>
            ) : (
              <div className="simulation-table-wrapper">
                <table className="simulation-table">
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

          <section className="simulation-result-section">
            <div className="simulation-section-heading">
              <h4>Constraint validation</h4>
              <span>
                {result.constraints.filter((item) => item.passed).length}
                {' / '}
                {result.constraints.length} passed
              </span>
            </div>

            <div className="simulation-constraint-list">
              {result.constraints.map((constraint) => (
                <article
                  className="simulation-constraint"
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

          <p className="simulation-disclaimer">
            Results are calculated outputs for this run and are not saved as
            an experiment. Re-running the simulation replaces the displayed
            result.
          </p>
        </div>
      )}
    </section>
  )
}
