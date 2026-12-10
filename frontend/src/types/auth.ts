export interface User {
  id: number
  full_name: string
  email: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface RegisterCredentials {
  full_name: string
  email: string
  password: string
}

export interface LoginCredentials {
  email: string
  password: string
}

export interface LogoutResponse {
  message: string
}