import { forwardRef } from 'react'
import type { HTMLAttributes } from 'react'
import { AlertTriangle, X } from 'lucide-react'

import { isApiMode } from '@/api/client'
import { cn } from '@/lib/utils'


export interface DemoBannerProps extends HTMLAttributes<HTMLDivElement> {
  onDismiss?: () => void
}


const DemoBanner = forwardRef<HTMLDivElement, DemoBannerProps>(
  ({ className, onDismiss, ...props }, ref) => (
    <div
      ref={ref}
      className={cn(
        'flex items-center gap-3 rounded-lg border border-warning/50 bg-warning-bg px-4 py-3 text-sm',
        className
      )}
      role="status"
      aria-live="polite"
      {...props}
    >
      <div className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-warning/20 text-warning">
        <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
      </div>

      <div className="flex-1">
        {isApiMode ? (
          <>
            <p className="font-medium text-warning">
              <strong>Backend connected</strong> — Integration and validation
              availability depend on the backend and worker configuration.
            </p>

            <p className="mt-0.5 text-text-muted">
              Review individual results to see what happened. Local demo
              authentication is not suitable for production.
            </p>
          </>
        ) : (
          <>
            <p className="font-medium text-warning">
              <strong>Demo Mode</strong> — All data is simulated. No real GitHub
              operations, AI calls, or test executions occur.
            </p>

            <p className="mt-0.5 text-text-muted">
              Findings, patches, and check results are mock data for
              demonstration purposes only.
            </p>
          </>
        )}
      </div>

      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="flex shrink-0 items-center justify-center rounded-md p-1 text-text-muted transition-colors hover:bg-warning-bg/50 hover:text-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-warning"
          aria-label="Dismiss banner"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      )}
    </div>
  )
)

DemoBanner.displayName = 'DemoBanner'

export { DemoBanner }