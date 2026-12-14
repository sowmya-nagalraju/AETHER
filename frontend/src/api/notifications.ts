import { apiRequest } from './client'

import type {
  Notification,
  NotificationListResponse,
  NotificationQueryParams,
  NotificationReadAllResponse,
} from '../types/notification'

export function getNotifications(
  params: NotificationQueryParams = {},
): Promise<NotificationListResponse> {
  const query = new URLSearchParams()

  if (params.offset !== undefined) {
    query.set('offset', String(params.offset))
  }

  if (params.limit !== undefined) {
    query.set('limit', String(params.limit))
  }

  if (params.unread_only !== undefined) {
    query.set('unread_only', String(params.unread_only))
  }

  const queryString = query.toString()

  return apiRequest<NotificationListResponse>(
    `/api/notifications${queryString ? `?${queryString}` : ''}`,
  )
}

export function markNotificationAsRead(
  notificationId: number,
): Promise<Notification> {
  return apiRequest<Notification>(
    `/api/notifications/${notificationId}/read`,
    {
      method: 'PATCH',
    },
  )
}

export function markAllNotificationsAsRead():
  Promise<NotificationReadAllResponse> {
  return apiRequest<NotificationReadAllResponse>(
    '/api/notifications/read-all',
    {
      method: 'POST',
    },
  )
}