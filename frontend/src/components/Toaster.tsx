import { CheckCircle2, AlertCircle, Info, X } from 'lucide-react'
import { useAppStore } from '@/store/useAppStore'

export function Toaster() {
  const { toasts, dismissToast } = useAppStore()

  if (toasts.length === 0) return null

  return (
    <div
      aria-live="polite"
      className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm w-full pointer-events-none px-4 sm:px-0"
    >
      {toasts.map((t) => {
        const Icon =
          t.variant === 'success'
            ? CheckCircle2
            : t.variant === 'error'
              ? AlertCircle
              : Info
        const ring =
          t.variant === 'success'
            ? 'border-emerald-500/40 bg-emerald-50 text-emerald-950 dark:bg-emerald-950/90 dark:text-emerald-100'
            : t.variant === 'error'
              ? 'border-destructive/50 bg-red-50 text-red-950 dark:bg-red-950/90 dark:text-red-100'
              : 'border-border bg-card text-card-foreground'
        return (
          <div
            key={t.id}
            className={`pointer-events-auto flex items-start gap-3 rounded-xl border p-3.5 shadow-lg backdrop-blur-md transition-all ${ring}`}
          >
            <Icon className="size-4 mt-0.5 shrink-0" />
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold leading-tight">{t.title}</p>
              {t.description && (
                <p className="text-xs opacity-85 mt-1 break-words">{t.description}</p>
              )}
            </div>
            <button
              type="button"
              aria-label="Dismiss notification"
              onClick={() => dismissToast(t.id)}
              className="opacity-60 hover:opacity-100 transition-opacity"
            >
              <X className="size-4" />
            </button>
          </div>
        )
      })}
    </div>
  )
}
