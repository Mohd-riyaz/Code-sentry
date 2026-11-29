import { HTMLAttributes, forwardRef } from 'react'
import { cn } from '@/lib/utils'

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: 'default' | 'secondary' | 'destructive' | 'outline' | 'success' | 'warning' | 'info'
  size?: 'default' | 'sm' | 'lg'
}

const Badge = forwardRef<HTMLSpanElement, BadgeProps>(
  ({ className, variant = 'default', size = 'default', ...props }, ref) => {
    const baseStyles = 'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-accent focus:ring-offset-2 focus:ring-offset-bg'

    const variants = {
      default: 'border-transparent bg-accent-bg text-accent hover:bg-accent-bg/80',
      secondary: 'border-transparent bg-bg-hover text-text-muted hover:bg-bg-hover/80',
      destructive: 'border-transparent bg-error-bg text-error hover:bg-error-bg/80',
      outline: 'border-border-strong text-text',
      success: 'border-transparent bg-success-bg text-success hover:bg-success-bg/80',
      warning: 'border-transparent bg-warning-bg text-warning hover:bg-warning-bg/80',
      info: 'border-transparent bg-info-bg text-info hover:bg-info-bg/80',
    }

    const sizes = {
      default: 'px-2.5 py-0.5 text-xs',
      sm: 'px-2 py-0.5 text-[10px]',
      lg: 'px-3 py-1 text-sm',
    }

    return (
      <span ref={ref} className={cn(baseStyles, variants[variant], sizes[size], className)} {...props} />
    )
  }
)

Badge.displayName = 'Badge'
export { Badge }