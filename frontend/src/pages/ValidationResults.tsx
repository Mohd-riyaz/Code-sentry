import type { ComponentType } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle,
  Clock,
  HelpCircle,
  Loader2,
  MinusCircle,
  Settings,
  Shield,
  XCircle,
} from 'lucide-react'

import { getServices, queryKeys } from '@/api/client'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { cn, formatDuration, formatRelativeTime } from '@/lib/utils'
import type {
  Check,
  CheckRun,
  CheckStatus,
  ValidationRun,
} from '@/types/domain'
import {
  CHECK_STATUS_BG_COLORS,
  CHECK_STATUS_COLORS,
  CHECK_STATUS_LABELS,
} from '@/types/domain'


const STATUS_ICONS: Record<
  CheckStatus,
  ComponentType<{ className?: string; 'aria-hidden'?: boolean }>
> = {
  passed: CheckCircle,
  failed: XCircle,
  skipped: MinusCircle,
  'timed-out': Clock,
  'not-configured': Settings,
  unavailable: HelpCircle,
}


function CheckStatusBadge({ status }: { status: CheckStatus }) {
  const Icon = STATUS_ICONS[status]

  return (
    <Badge
      variant="default"
      className={cn(
        'gap-1',
        CHECK_STATUS_BG_COLORS[status],
        CHECK_STATUS_COLORS[status]
      )}
    >
      {Icon && (
        <Icon
          className="h-3 w-3"
          aria-hidden={true}
        />
      )}
      {CHECK_STATUS_LABELS[status]}
    </Badge>
  )
}


function CheckRunRow({
  run,
  check,
}: {
  run: CheckRun
  check: Check
}) {
  return (
    <div className="rounded-lg border border-border p-4 transition-colors hover:bg-bg-hover">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <h4 className="font-medium text-text">
              {check.name}
            </h4>

            <CheckStatusBadge status={run.status} />

            {check.category && (
              <Badge variant="secondary" size="sm">
                {check.category}
              </Badge>
            )}
          </div>

          <p className="text-sm text-text-muted">
            {check.description}
          </p>

          {run.output && (
            <div className="mt-2 rounded border border-border bg-bg-elevated p-2">
              <pre className="max-h-64 overflow-auto whitespace-pre-wrap break-words font-mono text-xs text-text-muted">
                {run.output}
              </pre>
            </div>
          )}
        </div>

        <div className="flex shrink-0 items-center gap-4 text-sm text-text-muted">
          <div className="flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{formatDuration(run.durationMs)}</span>
          </div>

          {run.startedAt && (
            <span>
              Started {formatRelativeTime(run.startedAt)}
            </span>
          )}
        </div>
      </div>
    </div>
  )
}


function OverallStatusCard({
  validation,
}: {
  validation: ValidationRun
}) {
  const isCompleted = validation.status === 'completed'
  const isRunning = validation.status === 'running'
  const isPending = validation.status === 'pending'
  const isFailed = validation.status === 'failed'

  const statusConfig = {
    passed: {
      label: 'Checks Passed',
      description: 'Review the individual check results below.',
      icon: CheckCircle,
      color: 'text-success',
      background: 'bg-success-bg',
      border: 'border-success-border',
    },
    failed: {
      label: 'Checks Failed',
      description: 'One or more checks failed. Review their output below.',
      icon: XCircle,
      color: 'text-error',
      background: 'bg-error-bg',
      border: 'border-error',
    },
    skipped: {
      label: 'Checks Skipped',
      description: 'One or more checks were skipped.',
      icon: MinusCircle,
      color: 'text-warning',
      background: 'bg-warning-bg',
      border: 'border-warning-border',
    },
    'timed-out': {
      label: 'Checks Timed Out',
      description: 'A check exceeded its time limit.',
      icon: Clock,
      color: 'text-warning',
      background: 'bg-warning-bg',
      border: 'border-warning-border',
    },
    'not-configured': {
      label: 'Checks Not Configured',
      description: 'One or more checks have not been configured.',
      icon: Settings,
      color: 'text-text-muted',
      background: 'bg-bg-hover',
      border: 'border-border',
    },
    unavailable: {
      label: 'Checks Unavailable',
      description: 'One or more checks could not be run.',
      icon: HelpCircle,
      color: 'text-text-muted',
      background: 'bg-bg-hover',
      border: 'border-border',
    },
  } as const

  const config = isCompleted
    ? statusConfig[validation.overallStatus]
    : null

  const StatusIcon = config?.icon

  return (
    <Card
      className={cn(
        'border-info-border/50 bg-info-bg/20',
        config?.border,
        isFailed && 'border-error'
      )}
    >
      <CardContent className="p-6">
        <div className="flex flex-wrap items-center gap-4">
          <div
            className={cn(
              'flex h-12 w-12 shrink-0 items-center justify-center rounded-xl',
              isRunning && 'bg-info-bg',
              isPending && 'bg-bg-hover',
              isFailed && 'bg-error-bg',
              config?.background
            )}
          >
            {isRunning && (
              <Loader2
                className="h-6 w-6 animate-spin text-info"
                aria-hidden="true"
              />
            )}

            {isPending && (
              <Clock
                className="h-6 w-6 text-text-muted"
                aria-hidden="true"
              />
            )}

            {isFailed && (
              <XCircle
                className="h-6 w-6 text-error"
                aria-hidden="true"
              />
            )}

            {StatusIcon && config && (
              <StatusIcon
                className={cn('h-6 w-6', config.color)}
                aria-hidden="true"
              />
            )}
          </div>

          <div className="min-w-0 flex-1">
            <h3 className="font-medium text-text">
              {isRunning && 'Validation Running'}
              {isPending && 'Validation Pending'}
              {isFailed && 'Validation Failed'}
              {isCompleted && (config?.label ?? 'Validation Completed')}
            </h3>

            <p className="mt-1 text-text-muted">
              {isRunning && 'Checks are running.'}
              {isPending && 'Validation has not started yet.'}
              {isFailed && 'Validation could not complete. Review the available results and worker logs.'}
              {isCompleted && config?.description}
            </p>
          </div>

          {validation.patchId && (
            <Button variant="outline" size="sm" asChild>
              <Link to={`/patches/${validation.patchId}`}>
                <ArrowLeft
                  className="mr-1 h-3.5 w-3.5"
                  aria-hidden="true"
                />
                Back to Patch
              </Link>
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  )
}


export function ValidationResults() {
  const { validationId } = useParams<{ validationId: string }>()
  const navigate = useNavigate()

  const {
    data: validation,
    isLoading,
    isError,
  } = useQuery({
    queryKey: queryKeys.checks.validation(validationId!),
    queryFn: () => getServices().checks.getValidationRun(validationId!),
    enabled: !!validationId,
    refetchInterval: (query) => {
      const current = query.state.data

      return current?.status === 'pending' || current?.status === 'running'
        ? 3000
        : false
    },
  })

  const { data: checks } = useQuery({
    queryKey: queryKeys.checks.all,
    queryFn: () => getServices().checks.listChecks(),
  })

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />

        <Card>
          <CardContent className="p-4">
            <Skeleton className="h-64" />
          </CardContent>
        </Card>
      </div>
    )
  }

  if (isError || !validation) {
    return (
      <div className="py-12 text-center">
        <h2 className="mb-2 text-xl font-semibold text-text">
          {isError
            ? 'Could not load validation results'
            : 'Validation run not found'}
        </h2>

        {isError && (
          <p className="mb-4 text-text-muted">
            Check the backend connection and try again.
          </p>
        )}

        <Button variant="outline" onClick={() => navigate('/')}>
          <ArrowLeft className="mr-2 h-4 w-4" aria-hidden="true" />
          Back to dashboard
        </Button>
      </div>
    )
  }

  const checkMap = new Map(
    checks?.map((check) => [check.id, check]) ?? []
  )

  const checkRuns = validation.checkRuns
    .map((run) => ({
      run,
      check: checkMap.get(run.checkId),
    }))
    .filter(
      (item): item is { run: CheckRun; check: Check } =>
        item.check !== undefined
    )

  const passedCount = checkRuns.filter(
    ({ run }) => run.status === 'passed'
  ).length

  const failedCount = checkRuns.filter(
    ({ run }) => run.status === 'failed'
  ).length

  const otherCount = checkRuns.filter(
    ({ run }) => run.status !== 'passed' && run.status !== 'failed'
  ).length

  const duration =
    validation.startedAt && validation.completedAt
      ? formatDuration(
        new Date(validation.completedAt).getTime()
        - new Date(validation.startedAt).getTime()
      )
      : '—'

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link
            to={validation.patchId ? `/patches/${validation.patchId}` : '/'}
            className="text-text-muted transition-colors hover:text-text"
            aria-label="Back to patch"
          >
            <ArrowLeft className="h-5 w-5" aria-hidden="true" />
          </Link>

          <div>
            <h1 className="text-2xl font-bold text-text">
              Validation Results
            </h1>

            <p className="mt-1 text-text-muted">
              Validation run #{validation.id.slice(-8)}
            </p>
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-4 text-sm text-text-muted">
        <div className="flex items-center gap-1">
          <span>Patch:</span>
          <span className="font-mono text-text">
            {validation.patchId?.slice(-8)}
          </span>
        </div>

        <div className="flex items-center gap-1">
          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
          <span>
            {validation.startedAt
              ? `Started ${formatRelativeTime(validation.startedAt)}`
              : 'Not started'}
          </span>
        </div>

        {validation.completedAt && (
          <div className="flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            <span>
              Completed {formatRelativeTime(validation.completedAt)}
            </span>
          </div>
        )}

        <div className="flex items-center gap-1">
          <span>Duration:</span>
          <span className="font-mono text-text">{duration}</span>
        </div>
      </div>

      <OverallStatusCard validation={validation} />

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardContent className="p-4 text-center">
            <p className="text-3xl font-bold text-success">
              {passedCount}
            </p>
            <p className="text-sm text-text-muted">Passed</p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4 text-center">
            <p className="text-3xl font-bold text-error">
              {failedCount}
            </p>
            <p className="text-sm text-text-muted">Failed</p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4 text-center">
            <p className="text-3xl font-bold text-text-muted">
              {otherCount}
            </p>
            <p className="text-sm text-text-muted">Other</p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Check Results</CardTitle>
        </CardHeader>

        <CardContent>
          {checkRuns.length === 0 ? (
            <div className="py-8 text-center text-text-muted">
              <Shield
                className="mx-auto mb-3 h-12 w-12 opacity-50"
                aria-hidden="true"
              />
              <p>No check runs available.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {checkRuns.map(({ run, check }) => (
                <CheckRunRow
                  key={run.id}
                  run={run}
                  check={check}
                />
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="border-warning-border/50 bg-warning-bg/20">
        <CardContent className="p-4">
          <div className="flex items-start gap-3">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-warning-bg">
              <AlertTriangle
                className="h-4 w-4 text-warning"
                aria-hidden="true"
              />
            </div>

            <div className="flex-1">
              <h3 className="font-medium text-text">
                Validation status
              </h3>

              <p className="mt-1 text-text-muted">
                Review the individual check results above. Checks may be
                simulated, unavailable, or not configured. Passing checks
                do not guarantee that a patch is correct.
                <br />
                <strong className="text-text">
                  Patch verification is currently disabled.
                </strong>
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}