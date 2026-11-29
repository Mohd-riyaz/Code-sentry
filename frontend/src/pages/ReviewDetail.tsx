import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Skeleton } from '@/components/ui/skeleton'
import { Separator } from '@/components/ui/separator'
import { DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator } from '@/components/ui/dropdown-menu'
import {
  GitBranch, FileText, Clock, ChevronRight, ExternalLink, ArrowLeft,
  Filter, Search, AlertTriangle, CheckCircle, Info, XCircle, MinusCircle,
  Download, Upload, Settings
} from 'lucide-react'
import { formatRelativeTime, shortSha, cn } from '@/lib/utils'
import { queryKeys, getServices } from '@/api/client'
import type { ReviewRun, Finding, Severity, FindingSource, FindingStatus } from '@/types/domain'
import { useState, useMemo } from 'react'
import { SEVERITY_LABELS, SEVERITY_COLORS, SEVERITY_BG_COLORS, REVIEW_STATUS_LABELS } from '@/types/domain'

const SEVERITY_OPTIONS: { value: Severity; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { value: 'critical', label: 'Critical', icon: XCircle },
  { value: 'high', label: 'High', icon: AlertTriangle },
  { value: 'medium', label: 'Medium', icon: MinusCircle },
  { value: 'low', label: 'Low', icon: Info },
  { value: 'info', label: 'Info', icon: CheckCircle },
]

const SOURCE_OPTIONS: { value: FindingSource; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { value: 'static-analysis', label: 'Static Analysis', icon: Settings },
  { value: 'ai-suggestion', label: 'AI Suggestion', icon: Upload },
]

function FindingRow({
  finding,
  onClick,
}: {
  finding: Finding
  onClick: () => void
}) {
  const isAI = finding.source === 'ai-suggestion'

  return (
    <button
      onClick={onClick}
      className="w-full text-left p-3 rounded-lg hover:bg-bg-hover transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent group"
      aria-label={`View finding: ${finding.title}`}
    >
      <div className="flex items-start gap-3">
        <div className={cn(
          'flex-shrink-0 h-8 w-8 rounded-lg flex items-center justify-center',
          SEVERITY_BG_COLORS[finding.severity]
        )}>
          {(() => {
            const Icon = SEVERITY_OPTIONS.find((s) => s.value === finding.severity)?.icon
            return Icon ? <Icon className={cn('h-4 w-4', SEVERITY_COLORS[finding.severity])} aria-hidden="true" /> : null
          })()}
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h4 className="font-medium text-text truncate">{finding.title}</h4>
            <Badge
              variant={isAI ? 'outline' : 'default'}
              className={cn(
                'text-xs',
                isAI ? 'bg-accent-bg text-accent border-accent-border' : ''
              )}
            >
              {isAI ? 'AI' : finding.sourceTool}
            </Badge>
            <Badge variant="secondary" size="sm" className={cn(SEVERITY_BG_COLORS[finding.severity], SEVERITY_COLORS[finding.severity])}>
              {SEVERITY_LABELS[finding.severity]}
            </Badge>
          </div>
          <p className="text-sm text-text-muted truncate mt-1">{finding.description}</p>
          <div className="mt-2 flex items-center gap-3 text-xs text-text-muted">
            <span className="font-mono truncate max-w-[200px]">{finding.filePath}</span>
            {finding.lineNumber && (
              <span className="font-mono">:{finding.lineNumber}</span>
            )}
          </div>
        </div>
        <ChevronRight className="h-5 w-5 text-text-muted shrink-0 opacity-0 group-hover:opacity-100 transition-opacity" aria-hidden="true" />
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
  options: { value: T; label: string; icon: React.ComponentType<{ className?: string }> }[]
  selected: T[]
  onChange: (values: T[]) => void
  icon: React.ComponentType<{ className?: string }>
}) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="outline" size="sm" className="gap-1">
          <Icon className="h-4 w-4" aria-hidden="true" />
          <span>{label}</span>
          {selected.length > 0 && (
            <span className="h-1.5 w-1.5 rounded-full bg-accent" aria-hidden="true" />
          )}
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent className="w-56">
        {options.map((option) => (
          <DropdownMenuItem
            key={option.value}
            onSelect={() => {
              const newSelected = selected.includes(option.value)
                ? selected.filter((v) => v !== option.value)
                : [...selected, option.value]
              onChange(newSelected)
            }}
            className="flex items-center gap-2"
          >
            <option.icon className={cn('h-3.5 w-3.5', selected.includes(option.value) ? 'text-accent' : 'text-text-muted')} aria-hidden="true" />
            {option.label}
            {selected.includes(option.value) && (
              <span className="ml-auto h-3.5 w-3.5">
                <CheckCircle className="h-3.5 w-3.5 text-accent" aria-hidden="true" />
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
  const [statusFilter, setStatusFilter] = useState<FindingStatus[]>([])

  const { data: review, isLoading } = useQuery({
    queryKey: queryKeys.reviews.detail(reviewId!),
    queryFn: () => getServices().reviews.getReviewRun(reviewId!),
    enabled: !!reviewId,
  })

  const { data: findings, isLoading: findingsLoading } = useQuery({
    queryKey: queryKeys.findings.all(reviewId!),
    queryFn: () => getServices().findings.listFindings(reviewId!),
    enabled: !!reviewId,
  })

  const filteredFindings = useMemo(() => {
    if (!findings) return []
    return findings.filter((f) => {
      if (severityFilter.length && !severityFilter.includes(f.severity)) return false
      if (sourceFilter.length && !sourceFilter.includes(f.source)) return false
      if (statusFilter.length && !statusFilter.includes(f.status)) return false
      if (searchQuery) {
        const query = searchQuery.toLowerCase()
        if (!f.title.toLowerCase().includes(query) &&
            !f.description.toLowerCase().includes(query) &&
            !f.filePath.toLowerCase().includes(query)) {
          return false
        }
      }
      return true
    })
  }, [findings, severityFilter, sourceFilter, statusFilter, searchQuery])

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <div className="grid gap-4 md:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Card key={i}><CardContent className="p-4"><Skeleton className="h-20" /></CardContent></Card>
          ))}
        </div>
        <Card><CardContent className="p-4"><Skeleton className="h-64" /></CardContent></Card>
      </div>
    )
  }

  if (!review) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-text mb-2">Review not found</h2>
        <Button variant="outline" onClick={() => navigate('/')}>
          <ArrowLeft className="h-4 w-4 mr-2" aria-hidden="true" />
          Back to dashboard
        </Button>
      </div>
    )
  }

  const stats = {
    critical: filteredFindings.filter((f) => f.severity === 'critical').length,
    high: filteredFindings.filter((f) => f.severity === 'high').length,
    medium: filteredFindings.filter((f) => f.severity === 'medium').length,
    low: filteredFindings.filter((f) => f.severity === 'low').length,
    info: filteredFindings.filter((f) => f.severity === 'info').length,
    ai: filteredFindings.filter((f) => f.source === 'ai-suggestion').length,
    static: filteredFindings.filter((f) => f.source === 'static-analysis').length,
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-4">
          <Link to={`/repositories/${review.pullRequestId}`} className="text-text-muted hover:text-text transition-colors">
            <ArrowLeft className="h-5 w-5" aria-hidden="true" />
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <Badge variant="outline" className={cn(
                review.status === 'completed' && 'bg-success-bg text-success',
                review.status === 'running' && 'bg-info-bg text-info',
                review.status === 'failed' && 'bg-error-bg text-error',
              )}>
                {REVIEW_STATUS_LABELS[review.status]}
              </Badge>
              {review.status === 'running' && (
                <span className="h-2 w-2 rounded-full bg-info animate-pulse" aria-hidden="true" />
              )}
            </div>
            <h1 className="text-2xl font-bold text-text mt-1">Review #{review.id.slice(-8)}</h1>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" asChild>
            <a href="#" className="flex items-center gap-1">
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              Export
            </a>
          </Button>
        </div>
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
            <span>Completed {formatRelativeTime(review.completedAt)}</span>
          </div>
        )}
        <div className="flex items-center gap-1">
          <span>Triggered by: <span className="font-medium text-text">{review.triggeredBy}</span></span>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-text-muted">Total Findings</p>
                <p className="text-2xl font-bold text-text">{filteredFindings.length}</p>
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
                <p className="text-2xl font-bold text-error">{stats.critical + stats.high}</p>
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
                <p className="text-2xl font-bold text-accent">{stats.ai}</p>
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
                <p className="text-2xl font-bold text-info">{stats.static}</p>
              </div>
              <Settings className="h-8 w-8 text-info" aria-hidden="true" />
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">Findings</CardTitle>
          <div className="flex items-center gap-2">
            <div className="relative flex-1 max-w-xs">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted" aria-hidden="true" />
              <input
                type="search"
                placeholder="Search findings..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full h-9 pl-10 pr-4 rounded-md border border-border bg-bg-elevated text-text placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-accent text-sm"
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
              {[1, 2, 3, 4, 5].map((i) => (
                <Skeleton key={i} className="h-16" />
              ))}
            </div>
          ) : filteredFindings.length === 0 ? (
            <div className="text-center py-8 text-text-muted">
              <FileText className="h-12 w-12 mx-auto mb-3 opacity-50" aria-hidden="true" />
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