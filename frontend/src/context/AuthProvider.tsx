import {
  useCallback,
  useEffect,
  useState,
} from 'react'

import {
  getCurrentUser,
  loginUser,
  logoutUser,
  registerUser,
} from '../api/auth'

import { ApiError } from '../api/client'

import type { User } from '../types/auth'

import { AuthContext } from './AuthContext'

export function AuthProvider({
  children,
}: {
  children: React.ReactNode
}) {
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    let isMounted = true

    async function restoreSession() {
      try {
        const currentUser = await getCurrentUser()

        if (isMounted) {
          setUser(currentUser)
        }
      } catch (error) {
        if (isMounted) {
          setUser(null)

          if (!(error instanceof ApiError) || error.status !== 401) {
            console.error(
              'Unable to restore authentication session:',
              error,
            )
          }
        }
      } finally {
        if (isMounted) {
          setIsLoading(false)
        }
      }
    }

    void restoreSession()

    return () => {
      isMounted = false
    }
  }, [])

  const login = useCallback(async (credentials: Parameters<typeof loginUser>[0]) => {
    const authenticatedUser = await loginUser(credentials)
    setUser(authenticatedUser)
  }, [])

  const register = useCallback(async (credentials: Parameters<typeof registerUser>[0]) => {
    await registerUser(credentials)

    const authenticatedUser = await loginUser({
      email: credentials.email,
      password: credentials.password,
    })

    setUser(authenticatedUser)
  }, [])

  const logout = useCallback(async () => {
    await logoutUser()
    setUser(null)
  }, [])

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}