import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { UserOut } from '@/client'

export type ThemeMode = 'light' | 'dark'

export interface ToastMessage {
  id: string
  title: string
  description?: string
  variant: 'info' | 'success' | 'error'
}

interface AppState {
  accessToken: string | null
  refreshToken: string | null
  user: UserOut | null
  theme: ThemeMode
  selectedDatasetId: string | null
  selectedRunId: string | null
  toasts: ToastMessage[]
  setTokens: (accessToken: string, refreshToken: string) => void
  setUser: (user: UserOut | null) => void
  setAuth: (accessToken: string, refreshToken: string, user: UserOut) => void
  logout: () => void
  toggleTheme: () => void
  setTheme: (theme: ThemeMode) => void
  setSelectedDatasetId: (id: string | null) => void
  setSelectedRunId: (id: string | null) => void
  addToast: (toast: Omit<ToastMessage, 'id'>) => void
  dismissToast: (id: string) => void
}

function applyThemeClass(theme: ThemeMode) {
  if (typeof document === 'undefined') return
  const root = document.documentElement
  const styleEl = document.createElement('style')
  styleEl.textContent = '*, *::before, *::after { transition: none !important; }'
  document.head.appendChild(styleEl)
  if (theme === 'dark') {
    root.classList.add('dark')
  } else {
    root.classList.remove('dark')
  }
  void root.offsetHeight
  styleEl.remove()
}

export const useAppStore = create<AppState>()(
  persist(
    (set, get) => ({
      accessToken: null,
      refreshToken: null,
      user: null,
      theme: 'light',
      selectedDatasetId: null,
      selectedRunId: null,
      toasts: [],

      setTokens: (accessToken, refreshToken) => set({ accessToken, refreshToken }),
      setUser: (user) => set({ user }),
      setAuth: (accessToken, refreshToken, user) => set({ accessToken, refreshToken, user }),
      logout: () =>
        set({
          accessToken: null,
          refreshToken: null,
          user: null,
          selectedDatasetId: null,
          selectedRunId: null,
        }),
      toggleTheme: () => {
        const next: ThemeMode = get().theme === 'dark' ? 'light' : 'dark'
        applyThemeClass(next)
        set({ theme: next })
      },
      setTheme: (theme) => {
        applyThemeClass(theme)
        set({ theme })
      },
      setSelectedDatasetId: (selectedDatasetId) => set({ selectedDatasetId }),
      setSelectedRunId: (selectedRunId) => set({ selectedRunId }),
      addToast: (toast) => {
        const id = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
        set((state) => ({ toasts: [...state.toasts.slice(-4), { ...toast, id }] }))
        if (typeof window !== 'undefined') {
          window.setTimeout(() => {
            get().dismissToast(id)
          }, 5000)
        }
      },
      dismissToast: (id) =>
        set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) })),
    }),
    {
      name: 'aetheris-bi-storage',
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
        theme: state.theme,
        selectedDatasetId: state.selectedDatasetId,
        selectedRunId: state.selectedRunId,
      }),
      onRehydrateStorage: () => (state) => {
        if (state) {
          applyThemeClass(state.theme)
        }
      },
    },
  ),
)
