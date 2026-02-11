import { Component } from 'react'

type ErrorBoundaryProps = {
  children: React.ReactNode
}

type ErrorBoundaryState = {
  hasError: boolean
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  componentDidCatch() {
    // Intentionally no-op
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center p-8">
          <div className="max-w-md w-full bg-white border border-stone-200 rounded-xl p-6 text-center space-y-4">
            <h1 className="text-xl font-serif text-midnight-indigo">Something went wrong</h1>
            <p className="text-sm text-stone-500">
              Please refresh the page. If the problem persists, try again later.
            </p>
            <button
              className="px-4 py-2 bg-terracotta text-white rounded-lg hover:bg-terracotta-dark transition-colors"
              onClick={() => window.location.reload()}
            >
              Reload
            </button>
          </div>
        </div>
      )
    }

    return this.props.children
  }
}
