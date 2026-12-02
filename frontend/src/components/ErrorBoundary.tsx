import { Component, type ErrorInfo, type ReactNode } from 'react'
import { AlertTriangle, RefreshCw } from 'lucide-react'
import { Button } from '@/components/ui/button'

interface Props {
  children: ReactNode
}

interface State {
  hasError: boolean
  message: string
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, message: '' }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message || 'Unexpected rendering error' }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('UI ErrorBoundary caught error:', error, info)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-[320px] flex flex-col items-center justify-center rounded-2xl border border-destructive/30 bg-card p-8 text-center">
          <div className="size-12 rounded-full bg-destructive/10 text-destructive flex items-center justify-center mb-4">
            <AlertTriangle className="size-6" />
          </div>
          <h2 className="text-lg font-semibold">Something went wrong in this view</h2>
          <p className="text-sm text-muted-foreground mt-1 max-w-md">{this.state.message}</p>
          <Button
            className="mt-5 gap-2"
            variant="outline"
            onClick={() => this.setState({ hasError: false, message: '' })}
          >
            <RefreshCw className="size-4" />
            Try Again
          </Button>
        </div>
      )
    }
    return this.props.children
  }
}
