import { AlertTriangle, X } from 'lucide-react'
import { cn } from '@/lib/utils'
import { forwardRef, HTMLAttributes } from 'react'
import { isApiMode } from '@/api/client'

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
      <div className="flex shrink-0 items-center justify-center h-5 w-5 rounded-full bg-warning/20 text-warning">
        <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
      </div>
      <div className="flex-1">
        {isApiMode ? (
          <>
            <p className="font-medium text-warning">
              <strong>Demo Backend</strong> — Mock GitHub data and simulated validation. No real GitHub operations, AI calls, or test executions occur.
            </p>
            <p className="text-text-muted mt-0.5">
              Repositories are synthetic, validation results are simulated, and GitHub write operations are disabled.
            </p>
          </>
        ) : (
          <>
            <p className="font-medium text-warning">
              <strong>Demo Mode</strong> — All data is simulated. No real GitHub operations, AI calls, or test executions occur.
            </p>
            <p className="text-text-muted mt-0.5">
              Findings, patches, and check results are mock data for demonstration purposes only.
            </p>
          </>
        )}
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="flex shrink-0 items-center justify-center rounded-md p-1 text-text-muted hover:text-text hover:bg-warning-bg/50 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-warning"
          aria-label="Dismiss demo banner"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      )}
    </div>
  )
)

DemoBanner.displayName = 'DemoBanner'
export { DemoBanner }