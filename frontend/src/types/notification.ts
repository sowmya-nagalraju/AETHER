export interface Notification {
  id: number
  recipient_user_id: number
  workspace_id: number | null
  notification_type: string
  title: string
  message: string
  resource_type: string | null
  resource_id: number | null
  metadata: Record<string, unknown>
  read_at: string | null
  created_at: string
}

export interface NotificationListResponse {
  items: Notification[]
  total: number
  unread_count: number
  limit: number
  offset: number
}

export interface NotificationQueryParams {
  offset?: number
  limit?: number
  unread_only?: boolean
}

export interface NotificationReadAllResponse {
  updated_count: number
  message: string
}