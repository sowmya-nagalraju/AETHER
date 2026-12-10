import { apiRequest } from './client'

import type {
  LoginCredentials,
  LogoutResponse,
  RegisterCredentials,
  User,
} from '../types/auth'

export function registerUser(
  credentials: RegisterCredentials,
): Promise<User> {
  return apiRequest<User>('/api/auth/register', {
    method: 'POST',
    body: credentials,
  })
}

export function loginUser(
  credentials: LoginCredentials,
): Promise<User> {
  return apiRequest<User>('/api/auth/login', {
    method: 'POST',
    body: credentials,
  })
}

export function getCurrentUser(): Promise<User> {
  return apiRequest<User>('/api/auth/me')
}

export function logoutUser(): Promise<LogoutResponse> {
  return apiRequest<LogoutResponse>('/api/auth/logout', {
    method: 'POST',
  })
}