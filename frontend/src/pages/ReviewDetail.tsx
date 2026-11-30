import { useMemo, useState } from 'react'
import type { ComponentType } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Skeleton } from '@/components/ui/skeleton'

import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle,
  ChevronRight,
  Clock,
  Download,
  FileText,
  Filter,
  Info,
  MinusCircle,
  Search,
  Settings,
  Upload,
  XCircle,
} from 'lucide-react'

import { getServices, queryKeys } from '@/api/client'
import { cn, formatRelativeTime, shortSha } from '@/lib/utils'
import type {
  Finding,
  FindingSource,
  Severity,
} from '@/types/domain'
import {
  REVIEW_STATUS_LABELS,
  SEVERITY_BG_COLORS,
  SEVERITY_COLORS,
  SEVERITY_LABELS,
} from '@/types/domain'


type Option<T extends string> = {
  value: T
  label: string
  icon: ComponentType<{ className?: string }>
}


const SEVERITY_OPTIONS: Option<Severity>[] = [
  { value: 'critical', label: 'Critical', icon: XCircle },
  { value: 'high', label: 'High', icon: AlertTriangle },
  { value: 'medium', label: 'Medium', icon: MinusCircle },
  { value: 'low', label: 'Low', icon: Info },
  { value: 'info', label: 'Info', icon: CheckCircle },
]


const SOURCE_OPTIONS: Option<FindingSource>[] = [
  {
    value: 'static-analysis',
    label: 'Static Analysis',
    icon: Settings,
  },
  {
    value: 'ai-suggestion',
    label: 'AI Suggestion',
    icon: Upload,
  },
]


function FindingRow({
  finding,
  onClick,
}: {
  finding: Finding
  onClick: () => void
}) {
  const isAI = finding.source === 'ai-suggestion'

  const SeverityIcon = SEVERITY_OPTIONS.find(
    (option) => option.value === finding.severity,
  )?.icon

  return (
    <button
      type="button"
      onClick={onClick}
      className="group w-full rounded-lg p-3 text-left transition-colors hover:bg-bg-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
      aria-label={`View finding: ${finding.title}`}
    >
      <div className="flex items-start gap-3">
        <div
          className={cn(
            'flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg',
            SEVERITY_BG_COLORS[finding.severity],
          )}
        >
          {SeverityIcon && (
            <SeverityIcon
              className={cn(
                'h-4 w-4',
                SEVERITY_COLORS[finding.severity],
              )}
              aria-hidden="true"
            />
          )}
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h4 className="truncate font-medium text-text">
              {finding.title}
            </h4>

            <Badge
              variant={isAI ? 'outline' : 'default'}
              className={cn(
                'text-xs',
                isAI &&
                'border-accent-border bg-accent-bg text-accent',
              )}
            >
              {isAI ? 'AI' : finding.sourceTool}
            </Badge>

            <Badge
              variant="secondary"
              size="sm"
              className={cn(
                SEVERITY_BG_COLORS[finding.severity],
                SEVERITY_COLORS[finding.severity],
              )}
            >
              {SEVERITY_LABELS[finding.severity]}
            </Badge>
          </div>

          <p className="mt-1 truncate text-sm text-text-muted">
            {finding.description}
          </p>

          <div className="mt-2 flex items-center gap-3 text-xs text-text-muted">
            <span className="max-w-[200px] truncate font-mono">
              {finding.filePath}
            </span>

            {finding.lineNumber != null && (
              <span className="font-mono">
                :{finding.lineNumber}
              </span>
            )}
          </div>
        </div>

        <ChevronRight
          className="h-5 w-5 shrink-0 text-text-muted opacity-0 transition-opacity group-hover:opacity-100"
          aria-hidden="true"
        />
      </div>
    </button>
  )
}


function FilterDropdown<T extends string>({
  label,
  options,
  selected,
  onChange,
  icon: Icon,
}: {
  label: string
  options: Option<T>[]
  selected: T[]
  onChange: (values: T[]) => void
  icon: ComponentType<{ className?: string }>
}) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="outline" size="sm" className="gap-1">
          <Icon className="h-4 w-4" aria-hidden="true" />
          <span>{label}</span>

          {selected.length > 0 && (
            <span
              className="h-1.5 w-1.5 rounded-full bg-accent"
              aria-hidden="true"
            />
          )}
        </Button>
      </DropdownMenuTrigger>

      <DropdownMenuContent className="w-56">
        {options.map((option) => (
          <DropdownMenuItem
            key={option.value}
            onSelect={() => {
              const values = selected.includes(option.value)
                ? selected.filter((value) => value !== option.value)
                : [...selected, option.value]

              onChange(values)
            }}
            className="flex items-center gap-2"
          >
            <option.icon
              className={cn(
                'h-3.5 w-3.5',
                selected.includes(option.value)
                  ? 'text-accent'
                  : 'text-text-muted',
              )}
              aria-hidden="true"
            />

            {option.label}

            {selected.includes(option.value) && (
              <span className="ml-auto h-3.5 w-3.5">
                <CheckCircle
                  className="h-3.5 w-3.5 text-accent"
                  aria-hidden="true"
                />
              </span>
            )}
          </DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}


export function ReviewDetail() {
  const { reviewId } = useParams<{ reviewId: string }>()
  const navigate = useNavigate()

  const [severityFilter, setSeverityFilter] = useState<Severity[]>([])
  const [sourceFilter, setSourceFilter] = useState<FindingSource[]>([])
  const [searchQuery, setSearchQuery] = useState('')

  const {
    data: review,
    isLoading,
    isError: reviewError,
    refetch: refetchReview,
  } = useQuery({
    queryKey: queryKeys.reviews.detail(reviewId!),
    queryFn: () => getServices().reviews.getReviewRun(reviewId!),
    enabled: !!reviewId,
  })

  const {
    data: findings,
    isLoading: findingsLoading,
    isError: findingsError,
    refetch: refetchFindings,
  } = useQuery({
    queryKey: queryKeys.findings.all(reviewId!),
    queryFn: () => getServices().findings.listFindings(reviewId!),
    enabled: !!reviewId,
  })

  const filteredFindings = useMemo(() => {
    if (!findings) return []

    return findings.filter((finding) => {
      if (
        severityFilter.length > 0 &&
        !severityFilter.includes(finding.severity)
      ) {
        return false
      }

      if (
        sourceFilter.length > 0 &&
        !sourceFilter.includes(finding.source)
      ) {
        return false
      }

      if (searchQuery) {
        const query = searchQuery.toLowerCase()

        if (
          !finding.title.toLowerCase().includes(query) &&
          !finding.description.toLowerCase().includes(query) &&
          !finding.filePath.toLowerCase().includes(query)
        ) {
          return false
        }
      }

      return true
    })
  }, [findings, severityFilter, sourceFilter, searchQuery])

  if (isLoading && reviewId) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />

        <div className="grid gap-4 md:grid-cols-4">
          {[1, 2, 3, 4].map((item) => (
            <Card key={item}>
              <CardContent className="p-4">
                <Skeleton className="h-20" />
              </CardContent>
            </Card>
          ))}
        </div>

        <Card>
          <CardContent className="p-4">
            <Skeleton className="h-64" />
          </CardContent>
        </Card>
      </div>
    )
  }

  if (reviewError && !review) {
    return (
      <div className="py-12 text-center">
        <h2 className="mb-2 text-xl font-semibold text-text">
          Could not load this review
        </h2>

        <p className="mb-4 text-text-muted">
          Check your connection and sign-in status, then try again.
        </p>

        <Button
          variant="outline"
          onClick={() => void refetchReview()}
        >
          Try again
        </Button>
      </div>
    )
  }

  if (!review) {
    return (
      <div className="py-12 text-center">
        <h2 className="mb-2 text-xl font-semibold text-text">
          Review not found
        </h2>

        <Button variant="outline" onClick={() => navigate('/')}>
          <ArrowLeft
            className="mr-2 h-4 w-4"
            aria-hidden="true"
          />
          Back to dashboard
        </Button>
      </div>
    )
  }

  const stats = {
    critical: filteredFindings.filter(
      (finding) => finding.severity === 'critical',
    ).length,
    high: filteredFindings.filter(
      (finding) => finding.severity === 'high',
    ).length,
    ai: filteredFindings.filter(
      (finding) => finding.source === 'ai-suggestion',
    ).length,
    static: filteredFindings.filter(
      (finding) => finding.source === 'static-analysis',
    ).length,
  }

  const countsUnavailable = findingsLoading || findingsError

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link
            to={`/repositories/${review.pullRequestId}`}
            className="text-text-muted transition-colors hover:text-text"
            aria-label="Go back"
          >
            <ArrowLeft className="h-5 w-5" aria-hidden="true" />
          </Link>

          <div>
            <div className="flex items-center gap-2">
              <Badge
                variant="outline"
                className={cn(
                  review.status === 'completed' &&
                  'bg-success-bg text-success',
                  review.status === 'running' &&
                  'bg-info-bg text-info',
                  review.status === 'failed' &&
                  'bg-error-bg text-error',
                )}
              >
                {REVIEW_STATUS_LABELS[review.status]}
              </Badge>

              {review.status === 'running' && (
                <span
                  className="h-2 w-2 animate-pulse rounded-full bg-info"
                  aria-hidden="true"
                />
              )}
            </div>

            <h1 className="mt-1 text-2xl font-bold text-text">
              Review #{review.id.slice(-8)}
            </h1>
          </div>
        </div>

        <Button variant="outline" size="sm" asChild>
          <a href="#" className="flex items-center gap-1">
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            Export
          </a>
        </Button>
      </div>

      <div className="flex flex-wrap items-center gap-4 text-sm text-text-muted">
        <div className="flex items-center gap-1 font-mono">
          <span>base: {shortSha(review.baseSha)}</span>
          <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
          <span>head: {shortSha(review.headSha)}</span>
        </div>

        <div className="flex items-center gap-1">
          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Started {formatRelativeTime(review.startedAt)}</span>
        </div>

        {review.completedAt && (
          <div className="flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            <span>
              Completed {formatRelativeTime(review.completedAt)}
            </span>
          </div>
        )}

        <div>
          Triggered by:{' '}
          <span className="font-medium text-text">
            {review.triggeredBy}
          </span>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-text-muted">Total Findings</p>
                <p className="text-2xl font-bold text-text">
                  {countsUnavailable ? '—' : filteredFindings.length}
                </p>
              </div>
              <FileText className="h-8 w-8 text-text-muted" aria-hidden="true" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-text-muted">Critical / High</p>
                <p className="text-2xl font-bold text-error">
                  {countsUnavailable ? '—' : stats.critical + stats.high}
                </p>
              </div>
              <AlertTriangle className="h-8 w-8 text-error" aria-hidden="true" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-text-muted">AI Suggestions</p>
                <p className="text-2xl font-bold text-accent">
                  {countsUnavailable ? '—' : stats.ai}
                </p>
              </div>
              <Upload className="h-8 w-8 text-accent" aria-hidden="true" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-text-muted">Static Analysis</p>
                <p className="text-2xl font-bold text-info">
                  {countsUnavailable ? '—' : stats.static}
                </p>
              </div>
              <Settings className="h-8 w-8 text-info" aria-hidden="true" />
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            Findings
          </CardTitle>

          <div className="flex items-center gap-2">
            <div className="relative flex-1 max-w-xs">
              <Search
                className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-muted"
                aria-hidden="true"
              />

              <input
                type="search"
                placeholder="Search findings..."
                value={searchQuery}
                onChange={(event) => setSearchQuery(event.target.value)}
                className="h-9 w-full rounded-md border border-border bg-bg-elevated pl-10 pr-4 text-sm text-text placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-accent"
                aria-label="Search findings"
              />
            </div>

            <FilterDropdown
              label="Severity"
              options={SEVERITY_OPTIONS}
              selected={severityFilter}
              onChange={setSeverityFilter}
              icon={Filter}
            />

            <FilterDropdown
              label="Source"
              options={SOURCE_OPTIONS}
              selected={sourceFilter}
              onChange={setSourceFilter}
              icon={Settings}
            />
          </div>
        </CardHeader>

        <CardContent>
          {findingsLoading ? (
            <div className="space-y-2">
              {[1, 2, 3, 4, 5].map((item) => (
                <Skeleton key={item} className="h-16" />
              ))}
            </div>
          ) : findingsError ? (
            <div
              className="py-8 text-center text-text-muted"
              role="alert"
            >
              <p>Could not load findings for this review.</p>

              <Button
                variant="outline"
                size="sm"
                className="mt-3"
                onClick={() => void refetchFindings()}
              >
                Try again
              </Button>
            </div>
          ) : filteredFindings.length === 0 ? (
            <div className="py-8 text-center text-text-muted">
              <FileText
                className="mx-auto mb-3 h-12 w-12 opacity-50"
                aria-hidden="true"
              />
              <p>No findings match the current filters</p>
            </div>
          ) : (
            <div className="space-y-2">
              {filteredFindings.map((finding) => (
                <FindingRow
                  key={finding.id}
                  finding={finding}
                  onClick={() => navigate(`/findings/${finding.id}`)}
                />
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}