'use client'

import React, { createContext, useContext, useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { apiService } from '@/lib/api'

interface User {
  id: number
  email: string
  name: string
  profile_picture?: string
  created_at: string
  last_login: string
}

interface AuthContextType {
  user: User | null
  loading: boolean
  signup: (email: string, name: string, password: string) => Promise<void>
  login: (email: string, password: string) => Promise<void>
  signOut: () => Promise<void>
  getCurrentUser: () => User | null
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const router = useRouter()

  useEffect(() => {
    // Check if user is stored in localStorage
    // NOTE: Storing user data in localStorage is not ideal for production
    // Consider implementing HttpOnly cookies with JWT tokens instead
    const checkStoredUser = () => {
      try {
        const storedUser = localStorage.getItem('labmate_user')
        if (storedUser) {
          const userData = JSON.parse(storedUser)
          
          // Validate userData structure to prevent XSS
          if (userData && typeof userData === 'object' && 
              userData.id && userData.email && userData.name) {
            setUser(userData)
          } else {
            // Invalid data structure, clear storage
            console.warn('Invalid user data structure, clearing storage')
            localStorage.removeItem('labmate_user')
          }
        }
      } catch (error) {
        console.error('Error loading stored user:', error)
        localStorage.removeItem('labmate_user')
      } finally {
        setLoading(false)
      }
    }

    checkStoredUser()
  }, [])

  const signup = async (email: string, name: string, password: string) => {
    try {
      setLoading(true)
      const userData = await apiService.signup(email, name, password)
      
      // Sanitize user data before storing
      const sanitizedUserData = {
        id: userData.id,
        email: userData.email,
        name: userData.name.replace(/[<>]/g, ''), // Remove potential XSS characters
        profile_picture: userData.profile_picture,
        created_at: userData.created_at,
        last_login: userData.last_login
      }
      
      // Store user in localStorage (consider using HttpOnly cookies in production)
      localStorage.setItem('labmate_user', JSON.stringify(sanitizedUserData))
      setUser(sanitizedUserData)
      
      // Redirect to dashboard
      router.push('/dashboard')
    } catch (error: any) {
      // FIXED: Extract error message properly from axios error
      const errorMessage = error?.response?.data?.detail || 
                          error?.response?.data?.message || 
                          error?.message || 
                          'Signup failed. Please check your information and try again.'
      console.error('Signup failed:', errorMessage, error)
      // Create a new error with the proper message
      const signupError = new Error(errorMessage)
      throw signupError
    } finally {
      setLoading(false)
    }
  }

  const login = async (email: string, password: string) => {
    try {
      setLoading(true)
      const userData = await apiService.login(email, password)
      
      // Sanitize user data before storing (prevent XSS)
      const sanitizedUserData = {
        id: userData.id,
        email: userData.email,
        name: userData.name.replace(/[<>]/g, ''), // Remove potential XSS characters
        profile_picture: userData.profile_picture,
        created_at: userData.created_at,
        last_login: userData.last_login
      }
      
      // Store user in localStorage (consider using HttpOnly cookies in production)
      localStorage.setItem('labmate_user', JSON.stringify(sanitizedUserData))
      setUser(sanitizedUserData)
      
      // Redirect to dashboard
      router.push('/dashboard')
    } catch (error: any) {
      // FIXED: Extract error message properly from axios error
      const errorMessage = error?.response?.data?.detail || 
                          error?.response?.data?.message || 
                          error?.message || 
                          'Login failed. Please check your credentials and try again.'
      console.error('Login failed:', errorMessage, error)
      // Create a new error with the proper message
      const loginError = new Error(errorMessage)
      throw loginError
    } finally {
      setLoading(false)
    }
  }

  const signOut = async () => {
    try {
      setLoading(true)
      
      // Remove user from localStorage
      localStorage.removeItem('labmate_user')
      setUser(null)
      
      // Redirect to homepage
      router.push('/')
    } catch (error) {
      console.error('Signout failed:', error)
    } finally {
      setLoading(false)
    }
  }

  const getCurrentUser = () => {
    return user
  }

  const value = {
    user,
    loading,
    signup,
    login,
    signOut,
    getCurrentUser
  }

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
