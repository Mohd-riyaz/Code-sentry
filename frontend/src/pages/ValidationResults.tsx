import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Skeleton } from '@/components/ui/skeleton'
import { Separator } from '@/components/ui/separator'
import {
  GitBranch, FileText, Clock, ChevronRight, ExternalLink, ArrowLeft,
  AlertTriangle, CheckCircle, Info, XCircle, MinusCircle, Settings, Upload,
  Brain, Sparkles, FileCode, Terminal, Copy, Check, X, Loader2, ArrowRight,
  Database, Shield, Zap, Package, Circle, HelpCircle
} from 'lucide-react'
import { formatRelativeTime, formatDuration, shortSha, cn } from '@/lib/utils'
import { queryKeys, getServices } from '@/api/client'
import type { ValidationRun, CheckRun, CheckStatus, Patch } from '@/types/domain'
import { CHECK_STATUS_LABELS, CHECK_STATUS_COLORS, CHECK_STATUS_BG_COLORS } from '@/types/domain'
import { useState } from 'react'

function CheckStatusBadge({ status }: { status: CheckStatus }) {
  const Icon = STATUS_ICONS[status]
  return (
    <Badge
      variant="default"
      className={cn('gap-1', CHECK_STATUS_BG_COLORS[status], CHECK_STATUS_COLORS[status])}
    >
      {Icon && <Icon className="h-3 w-3" aria-hidden="true" />}
      {CHECK_STATUS_LABELS[status]}
    </Badge>
  )
}

const STATUS_ICONS: Record<CheckStatus, React.ComponentType<{ className?: string }>> = {
  passed: CheckCircle,
  failed: XCircle,
  skipped: MinusCircle,
  'timed-out': Clock,
  'not-configured': Settings,
  unavailable: HelpCircle,
}

function CheckRunRow({ run, check }: { run: CheckRun; check: import('@/types/domain').Check }) {
  const isRunning = run.status === 'passed' || run.status === 'failed' // For demo, we show completed

  return (
    <div className="p-4 rounded-lg border border-border hover:bg-bg-hover transition-colors">
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap mb-2">
            <h4 className="font-medium text-text">{check.name}</h4>
            <CheckStatusBadge status={run.status} />
            {check.category && (
              <Badge variant="secondary" size="sm">{check.category}</Badge>
            )}
          </div>
          <p className="text-sm text-text-muted">{check.description}</p>
          {run.output && (
            <div className="mt-2 p-2 rounded bg-bg-elevated border border-border">
              <p className="text-xs font-mono text-text-muted truncate max-w-[600px]">{run.output}</p>
            </div>
          )}
        </div>
        <div className="flex items-center gap-4 shrink-0 text-sm text-text-muted">
          <div className="flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{formatDuration(run.durationMs)}</span>
          </div>
          {run.startedAt && (
            <div className="flex items-center gap-1">
              <span>Started {formatRelativeTime(run.startedAt)}</span>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function OverallStatusCard({ validation }: { validation: ValidationRun }) {
  const isCompleted = validation.status === 'completed'
  const isRunning = validation.status === 'running'
  const isPending = validation.status === 'pending'

  const statusConfig = {
    passed: { label: 'All Checks Passed', icon: CheckCircle, color: 'text-success bg-success-bg', border: 'border-success-border' },
    failed: { label: 'Checks Failed', icon: XCircle, color: 'text-error bg-error-bg', border: 'border-error-border' },
    skipped: { label: 'Checks Skipped', icon: MinusCircle, color: 'text-warning bg-warning-bg', border: 'border-warning-border' },
    'timed-out': { label: 'Timed Out', icon: Clock, color: 'text-warning bg-warning-bg', border: 'border-warning-border' },
    'not-configured': { label: 'Not Configured', icon: Settings, color: 'text-text-dim bg-bg-hover', border: 'border-border' },
    unavailable: { label: 'Unavailable', icon: HelpCircle, color: 'text-text-dim bg-bg-hover', border: 'border-border' },
  } as const

  const config = isCompleted ? statusConfig[validation.overallStatus] : null

  return (
    <Card className={cn(
      'border-info-border/50 bg-info-bg/20',
      isCompleted && config && `border-${config.border.split('-')[1]}/50 bg-${config.color.split(' ')[1].split('-')[0]}-bg/20`
    )}>
      <CardContent className="p-6">
        <div className="flex items-center gap-4">
          <div className={cn(
            'h-12 w-12 rounded-xl flex items-center justify-center shrink-0',
            isRunning && 'bg-info-bg',
            isPending && 'bg-bg-hover',
            isCompleted && config && config.color.replace('text-', 'bg-').replace('bg-', 'bg-')
          )}>
            {isRunning && <Loader2 className="h-6 w-6 animate-spin text-info" aria-hidden="true" />}
            {isPending && <Circle className="h-6 w-6 text-text-muted" aria-hidden="true" />}
            {isCompleted && config && <config.icon className={cn('h-6 w-6', config.color.split(' ')[0])} aria-hidden="true" />}
          </div>
          <div className="flex-1">
            <h3 className="font-medium text-text">
              {isRunning && 'Validation Running'}
              {isPending && 'Validation Pending'}
              {isCompleted && config?.label}
            </h3>
            <p className="text-text-muted mt-1">
              {isRunning && 'Checks are executing. Results will appear here when complete.'}
              {isPending && 'Validation has not started yet.'}
              {isCompleted && config?.label === 'All Checks Passed' && 'All required checks passed. The patch is ready for merge approval.'}
              {isCompleted && config?.label === 'Checks Failed' && 'One or more required checks failed. Review the results below for details.'}
              {isCompleted && config?.label === 'Checks Skipped' && 'All checks were skipped. This may indicate a configuration issue.'}
            </p>
          </div>
          {isCompleted && validation.patchId && (
            <Link to={`/patches/${validation.patchId}`}>
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
                Back to Patch
              </Button>
            </Link>
          )}
        </div>
      </CardContent>
    </Card>
  )
}

export function ValidationResults() {
  const { validationId } = useParams<{ validationId: string }>()
  const navigate = useNavigate()

  const { data: validation, isLoading } = useQuery({
    queryKey: queryKeys.checks.validation(validationId!),
    queryFn: () => getServices().checks.getValidationRun(validationId!),
    enabled: !!validationId,
  })

  const { data: checks } = useQuery({
    queryKey: queryKeys.checks.all,
    queryFn: () => getServices().checks.listChecks(),
  })

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <Card><CardContent className="p-4"><Skeleton className="h-64" /></CardContent></Card>
      </div>
    )
  }

  if (!validation) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-text mb-2">Validation run not found</h2>
        <Button variant="outline" onClick={() => navigate('/')}>
          <ArrowLeft className="h-4 w-4 mr-2" aria-hidden="true" />
          Back to dashboard
        </Button>
      </div>
    )
  }

  const checkMap = new Map(checks?.map((c) => [c.id, c]) ?? [])
  const checkRuns = validation.checkRuns.map((run) => ({
    run,
    check: checkMap.get(run.checkId)!,
  })).filter((c) => c.check)

  const passedCount = checkRuns.filter((c) => c.run.status === 'passed').length
  const failedCount = checkRuns.filter((c) => c.run.status === 'failed').length
  const skippedCount = checkRuns.filter((c) => c.run.status === 'skipped').length
  const timedOutCount = checkRuns.filter((c) => c.run.status === 'timed-out').length
  const notConfiguredCount = checkRuns.filter((c) => c.run.status === 'not-configured').length
  const unavailableCount = checkRuns.filter((c) => c.run.status === 'unavailable').length

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-4">
          <Link to={validation.patchId ? `/patches/${validation.patchId}` : '/'} className="text-text-muted hover:text-text transition-colors">
            <ArrowLeft className="h-5 w-5" aria-hidden="true" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-text">Validation Results</h1>
            <p className="text-text-muted mt-1">Validation run #{validation.id.slice(-8)}</p>
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-4 text-sm text-text-muted">
        <div className="flex items-center gap-1">
          <span>Patch:</span>
          <span className="font-mono text-text">{validation.patchId?.slice(-8)}</span>
        </div>
        <div className="flex items-center gap-1">
          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Started {formatRelativeTime(validation.startedAt)}</span>
        </div>
        {validation.completedAt && (
          <div className="flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Completed {formatRelativeTime(validation.completedAt)}</span>
          </div>
        )}
        <div className="flex items-center gap-1">
          <span>Duration:</span>
          <span className="font-mono text-text">
            {validation.startedAt && validation.completedAt
              ? formatDuration(new Date(validation.completedAt).getTime() - new Date(validation.startedAt).getTime())
              : '—'}
          </span>
        </div>
      </div>

      <OverallStatusCard validation={validation} />

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardContent className="p-4 text-center">
            <p className="text-3xl font-bold text-success">{passedCount}</p>
            <p className="text-sm text-text-muted">Passed</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 text-center">
            <p className="text-3xl font-bold text-error">{failedCount}</p>
            <p className="text-sm text-text-muted">Failed</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 text-center">
            <p className="text-3xl font-bold text-text-muted">{skippedCount + timedOutCount + notConfiguredCount + unavailableCount}</p>
            <p className="text-sm text-text-muted">Other</p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">Check Results</CardTitle>
        </CardHeader>
        <CardContent>
          {checkRuns.length === 0 ? (
            <div className="text-center py-8 text-text-muted">
              <Shield className="h-12 w-12 mx-auto mb-3 opacity-50" aria-hidden="true" />
              <p>No check runs found</p>
            </div>
          ) : (
            <div className="space-y-3">
              {checkRuns.map(({ run, check }) => (
                <CheckRunRow key={run.id} run={run} check={check} />
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="border-warning-border/50 bg-warning-bg/20">
        <CardContent className="p-4">
          <div className="flex items-start gap-3">
            <div className="h-8 w-8 rounded-lg bg-warning-bg flex items-center justify-center shrink-0">
              <AlertTriangle className="h-4 w-4 text-warning" aria-hidden="true" />
            </div>
            <div className="flex-1">
              <h3 className="font-medium text-text">Demo Mode — Simulated Results</h3>
              <p className="text-text-muted mt-1">
                These validation results are simulated for demonstration purposes. No real tests were executed,
                no code was built, and no security scans were performed. Results do not guarantee correctness.
                <br />
                <strong className="text-text">A patch is only considered verified when all required checks pass.</strong>
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}