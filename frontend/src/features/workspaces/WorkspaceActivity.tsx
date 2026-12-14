
import { useEffect, useRef, useState } from 'react'

import { getWorkspaceActivity } from '../../api/audit'

import type { AuditEvent } from '../../types/audit'

import './WorkspaceActivity.css'

interface WorkspaceActivityProps {
  workspaceId: number
}

interface WorkspaceActivityState {
  workspaceId: number
  events: AuditEvent[]
  isLoading: boolean
  isLoadingMore: boolean
  error: string
  hasMore: boolean
}

const PAGE_SIZE = 20

export default function WorkspaceActivity({
  workspaceId,
}: WorkspaceActivityProps) {
  const requestId = useRef(0)

  const [activity, setActivity] = useState<WorkspaceActivityState>(
    () => ({
      workspaceId,
      events: [],
      isLoading: true,
      isLoadingMore: false,
      error: '',
      hasMore: false,
    }),
  )

  useEffect(() => {
    const currentRequestId = ++requestId.current
    let isActive = true

    async function loadActivity() {
      try {
        const data = await getWorkspaceActivity(workspaceId, {
          offset: 0,
          limit: PAGE_SIZE,
        })

        if (isActive && requestId.current === currentRequestId) {
          setActivity({
            workspaceId,
            events: data,
            isLoading: false,
            isLoadingMore: false,
            error: '',
            hasMore: data.length === PAGE_SIZE,
          })
        }
      } catch (requestError) {
        if (isActive && requestId.current === currentRequestId) {
          setActivity({
            workspaceId,
            events: [],
            isLoading: false,
            isLoadingMore: false,
            error:
              requestError instanceof Error
                ? requestError.message
                : 'Unable to load workspace activity.',
            hasMore: false,
          })
        }
      }
    }

    void loadActivity()

    return () => {
      isActive = false
      requestId.current += 1
    }
  }, [workspaceId])

  async function handleRefresh() {
    const currentRequestId = ++requestId.current

    setActivity((current) => ({
      workspaceId,
      events:
        current.workspaceId === workspaceId ? current.events : [],
      isLoading: true,
      isLoadingMore: false,
      error: '',
      hasMore:
        current.workspaceId === workspaceId
          ? current.hasMore
          : false,
    }))

    try {
      const data = await getWorkspaceActivity(workspaceId, {
        offset: 0,
        limit: PAGE_SIZE,
      })

      if (requestId.current === currentRequestId) {
        setActivity({
          workspaceId,
          events: data,
          isLoading: false,
          isLoadingMore: false,
          error: '',
          hasMore: data.length === PAGE_SIZE,
        })
      }
    } catch (requestError) {
      if (requestId.current === currentRequestId) {
        setActivity((current) => ({
          ...current,
          isLoading: false,
          error:
            requestError instanceof Error
              ? requestError.message
              : 'Unable to refresh workspace activity.',
        }))
      }
    }
  }

  async function handleLoadMore() {
    const currentEvents =
      activity.workspaceId === workspaceId ? activity.events : []

    const currentRequestId = ++requestId.current
    const currentOffset = currentEvents.length

    setActivity((current) => ({
      ...current,
      isLoadingMore: true,
      error: '',
    }))

    try {
      const data = await getWorkspaceActivity(workspaceId, {
        offset: currentOffset,
        limit: PAGE_SIZE,
      })

      if (requestId.current === currentRequestId) {
        setActivity((current) => ({
          ...current,
          events: [...current.events, ...data],
          isLoadingMore: false,
          hasMore: data.length === PAGE_SIZE,
        }))
      }
    } catch (requestError) {
      if (requestId.current === currentRequestId) {
        setActivity((current) => ({
          ...current,
          isLoadingMore: false,
          error:
            requestError instanceof Error
              ? requestError.message
              : 'Unable to load more activity.',
        }))
      }
    }
  }

  function formatTimestamp(value: string) {
    const date = new Date(value)

    if (Number.isNaN(date.getTime())) {
      return 'Unknown date'
    }

    return new Intl.DateTimeFormat(undefined, {
      dateStyle: 'medium',
      timeStyle: 'short',
    }).format(date)
  }

  function formatAction(value: string) {
    return value
      .split('.')
      .map((part) =>
        part
          .replaceAll('_', ' ')
          .replace(/\b\w/g, (character) =>
            character.toUpperCase(),
          ),
      )
      .join(' · ')
  }

  const isCurrentWorkspace = activity.workspaceId === workspaceId
  const events = isCurrentWorkspace ? activity.events : []
  const isLoading = !isCurrentWorkspace || activity.isLoading
  const isLoadingMore =
    isCurrentWorkspace && activity.isLoadingMore
  const error = isCurrentWorkspace ? activity.error : ''
  const hasMore = isCurrentWorkspace && activity.hasMore

  return (
    <section
      className="workspace-activity-panel"
      aria-labelledby="workspace-activity-title"
    >
      <div className="workspace-activity-heading">
        <div>
          <span className="workspace-section-label">
            WORKSPACE HISTORY
          </span>

          <h3 id="workspace-activity-title">
            Recent activity
          </h3>

          <p>
            A record of important changes and actions in this
            workspace.
          </p>
        </div>

        <button
          type="button"
          className="workspace-activity-refresh"
          onClick={() => void handleRefresh()}
          disabled={isLoading || isLoadingMore}
        >
          Refresh
        </button>
      </div>

      {error && (
        <p className="workspace-activity-error" role="alert">
          {error}
        </p>
      )}

      {isLoading ? (
        <p className="workspace-activity-muted" role="status">
          Loading workspace activity...
        </p>
      ) : events.length === 0 ? (
        <div className="workspace-activity-empty">
          <p>No activity has been recorded yet.</p>
          <span>
            Workspace changes and experiment actions will appear
            here.
          </span>
        </div>
      ) : (
        <>
          <div className="workspace-activity-list">
            {events.map((event) => (
              <article
                className="workspace-activity-item"
                key={event.id}
              >
                <div
                  className="workspace-activity-marker"
                  aria-hidden="true"
                >
                  <span />
                </div>

                <div className="workspace-activity-content">
                  <div className="workspace-activity-event-heading">
                    <strong>{event.description}</strong>

                    <span className="workspace-activity-action">
                      {formatAction(event.action)}
                    </span>
                  </div>

                  <div className="workspace-activity-meta">
                    <span>
                      {event.resource_type} #{event.resource_id}
                    </span>

                    <span>
                      {event.actor_id === null
                        ? 'System'
                        : `User #${event.actor_id}`}
                    </span>
                  </div>

                  <time
                    className="workspace-activity-time"
                    dateTime={event.created_at}
                  >
                    {formatTimestamp(event.created_at)}
                  </time>
                </div>
              </article>
            ))}
          </div>

          {hasMore && (
            <button
              type="button"
              className="workspace-activity-load-more"
              onClick={() => void handleLoadMore()}
              disabled={isLoadingMore}
            >
              {isLoadingMore
                ? 'Loading...'
                : 'Load older activity'}
            </button>
          )}

          <p className="workspace-activity-count">
            Showing {events.length} activity events
          </p>
        </>
      )}
    </section>
  )
}
