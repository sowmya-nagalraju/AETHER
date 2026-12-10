const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
).replace(/\/+$/, '')

export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(message: string, status: number, detail?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

interface ApiRequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown
}

export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  const { body, ...requestOptions } = options

  const headers = new Headers(requestOptions.headers)

  headers.set('Accept', 'application/json')

  let serializedBody: string | undefined

  if (body !== undefined) {
    headers.set('Content-Type', 'application/json')
    serializedBody = JSON.stringify(body)
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...requestOptions,
    headers,
    body: serializedBody,
    credentials: 'include',
  })

  const responseText = await response.text()

  let responseData: unknown

  if (responseText) {
    try {
      responseData = JSON.parse(responseText)
    } catch {
      responseData = responseText
    }
  }

  if (!response.ok) {
    const detail =
      typeof responseData === 'object' &&
      responseData !== null &&
      'detail' in responseData
        ? responseData.detail
        : undefined

    const message =
      typeof detail === 'string'
        ? detail
        : `Request failed with status ${response.status}.`

    throw new ApiError(message, response.status, detail)
  }

  return responseData as T
}