import { useEffect, useState } from 'react'

import {
  getNotifications,
  markAllNotificationsAsRead,
  markNotificationAsRead,
} from '../../api/notifications'

import type { Notification } from '../../types/notification'

import './NotificationCenter.css'

const PAGE_SIZE = 10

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

function formatNotificationType(value: string) {
  return value
    .replaceAll('_', ' ')
    .replaceAll('.', ' ')
    .replace(/\b\w/g, (character) => character.toUpperCase())
}

export default function NotificationCenter() {
  const [isOpen, setIsOpen] = useState(false)
  const [notifications, setNotifications] = useState<Notification[]>([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [total, setTotal] = useState(0)
  const [isLoading, setIsLoading] = useState(true)
  const [isUpdating, setIsUpdating] = useState(false)
  const [error, setError] = useState('')

  async function loadNotifications() {
    setIsLoading(true)
    setError('')

    try {
      const response = await getNotifications({
        offset: 0,
        limit: PAGE_SIZE,
      })

      setNotifications(response.items)
      setUnreadCount(response.unread_count)
      setTotal(response.total)
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : 'Unable to load notifications.',
      )
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    let isMounted = true

    async function loadInitialNotifications() {
      try {
        const response = await getNotifications({
          offset: 0,
          limit: PAGE_SIZE,
        })

        if (isMounted) {
          setNotifications(response.items)
          setUnreadCount(response.unread_count)
          setTotal(response.total)
        }
      } catch (requestError) {
        if (isMounted) {
          setError(
            requestError instanceof Error
              ? requestError.message
              : 'Unable to load notifications.',
          )
        }
      } finally {
        if (isMounted) {
          setIsLoading(false)
        }
      }
    }

    void loadInitialNotifications()

    return () => {
      isMounted = false
    }
  }, [])

  async function handleToggle() {
    const nextOpen = !isOpen
    setIsOpen(nextOpen)

    if (nextOpen) {
      await loadNotifications()
    }
  }

  async function handleMarkAsRead(notificationId: number) {
    setIsUpdating(true)
    setError('')

    try {
      const updated = await markNotificationAsRead(notificationId)

      setNotifications((current) =>
        current.map((item) =>
          item.id === updated.id ? updated : item,
        ),
      )

      const wasUnread = notifications.some(
        (item) => item.id === updated.id && item.read_at === null,
      )

      if (wasUnread && updated.read_at) {
        setUnreadCount((current) => Math.max(0, current - 1))
      }
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : 'Unable to update this notification.',
      )
    } finally {
      setIsUpdating(false)
    }
  }

  async function handleMarkAllAsRead() {
    setIsUpdating(true)
    setError('')

    try {
      await markAllNotificationsAsRead()

      const readAt = new Date().toISOString()

      setNotifications((current) =>
        current.map((item) => ({
          ...item,
          read_at: item.read_at ?? readAt,
        })),
      )

      setUnreadCount(0)
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : 'Unable to mark notifications as read.',
      )
    } finally {
      setIsUpdating(false)
    }
  }

  return (
    <div className="notification-center">
      <button
        type="button"
        className="icon-button notification-trigger"
        aria-label={
          unreadCount > 0
            ? `Notifications, ${unreadCount} unread`
            : 'Notifications'
        }
        title="Notifications"
        aria-expanded={isOpen}
        aria-controls="notification-dropdown"
        onClick={() => void handleToggle()}
      >
        <svg
          width="19"
          height="19"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.7"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
          <path d="M10 21h4" />
        </svg>

        {unreadCount > 0 && (
          <span className="notification-badge">
            {unreadCount > 99 ? '99+' : unreadCount}
          </span>
        )}
      </button>

      {isOpen && (
        <section
          id="notification-dropdown"
          className="notification-dropdown"
          aria-label="Notifications"
        >
          <div className="notification-header">
            <div>
              <h3>Notifications</h3>
              <p>
                {unreadCount} unread
              </p>
            </div>

            <div className="notification-header-actions">
              <button
                type="button"
                onClick={() => void loadNotifications()}
                disabled={isLoading || isUpdating}
              >
                Refresh
              </button>

              <button
                type="button"
                onClick={() => void handleMarkAllAsRead()}
                disabled={unreadCount === 0 || isUpdating}
              >
                Mark all read
              </button>
            </div>
          </div>

          {error && (
            <p className="notification-error" role="alert">
              {error}
            </p>
          )}

          {isLoading ? (
            <p className="notification-status" role="status">
              Loading notifications...
            </p>
          ) : notifications.length === 0 ? (
            <div className="notification-empty">
              <span className="notification-empty-icon">
                <svg
                  width="25"
                  height="25"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
                  <path d="M10 21h4" />
                </svg>
              </span>

              <strong>You're all caught up</strong>
              <p>
                New notifications will appear here when events
                occur in AETHER.
              </p>
            </div>
          ) : (
            <div className="notification-list">
              {notifications.map((notification) => (
                <article
                  className={`notification-item ${
                    notification.read_at
                      ? 'is-read'
                      : 'is-unread'
                  }`}
                  key={notification.id}
                >
                  <div className="notification-item-content">
                    <div className="notification-item-heading">
                      <strong>{notification.title}</strong>

                      {!notification.read_at && (
                        <span
                          className="notification-unread-dot"
                          aria-label="Unread"
                        />
                      )}
                    </div>

                    <p>{notification.message}</p>

                    <span className="notification-type">
                      {formatNotificationType(
                        notification.notification_type,
                      )}
                    </span>

                    <time dateTime={notification.created_at}>
                      {formatTimestamp(notification.created_at)}
                    </time>

                    {!notification.read_at && (
                      <button
                        type="button"
                        className="notification-mark-read"
                        onClick={() =>
                          void handleMarkAsRead(notification.id)
                        }
                        disabled={isUpdating}
                      >
                        Mark as read
                      </button>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}

          {!isLoading && total > 0 && (
            <p className="notification-footer">
              Showing {notifications.length} of {total} notifications
            </p>
          )}
        </section>
      )}
    </div>
  )
}