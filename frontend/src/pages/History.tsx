import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { Separator } from '@/components/ui/separator'
import { GitBranch, FileText, Clock, ChevronRight, ExternalLink, ArrowLeft, Search, Filter } from 'lucide-react'
import { formatRelativeTime, shortSha, cn } from '@/lib/utils'
import { queryKeys, getServices } from '@/api/client'
import type { ReviewRun, ReviewStatus, Repository, PullRequest } from '@/types/domain'
import { REVIEW_STATUS_LABELS, SEVERITY_LABELS } from '@/types/domain'
import { useState, useMemo } from 'react'

type BadgeVariant = 'default' | 'secondary' | 'destructive' | 'outline' | 'success' | 'warning' | 'info'

function ReviewHistoryRow({
  run,
  repository,
  pullRequest,
}: {
  run: ReviewRun
  repository: Repository | undefined
  pullRequest: PullRequest | undefined
}) {
  const getStatusVariant = (status: ReviewStatus): BadgeVariant => {
    switch (status) {
      case 'completed': return 'success'
      case 'running': return 'info'
      case 'failed': return 'destructive'
      case 'cancelled': return 'secondary'
      default: return 'secondary'
    }
  }

  return (
    <Link to={`/reviews/${run.id}`} className="block">
      <Card className="hover:shadow-md transition-shadow">
        <CardContent className="p-4">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 flex-wrap mb-2">
                <Badge variant={getStatusVariant(run.status)}>
                  {REVIEW_STATUS_LABELS[run.status]}
                </Badge>
                <span className="text-xs text-text-muted font-mono">#{run.id.slice(-8)}</span>
                {pullRequest && (
                  <span className="text-xs text-text-muted font-mono">PR #{pullRequest.number}</span>
                )}
                {repository && (
                  <span className="text-xs text-text-muted">{repository.name}</span>
                )}
              </div>
              <div className="flex flex-wrap items-center gap-4 text-sm text-text-muted">
                <div className="flex items-center gap-1 font-mono">
                  <span>base: {shortSha(run.baseSha)}</span>
                  <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>head: {shortSha(run.headSha)}</span>
                </div>
                <div className="flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>{formatRelativeTime(run.completedAt ?? run.startedAt)}</span>
                </div>
                <div className="flex items-center gap-1">
                  <span>by {run.triggeredBy}</span>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-4 shrink-0 text-sm">
              {run.status === 'completed' && (
                <>
                  <span className="flex items-center gap-1 text-success">
                    <FileText className="h-3.5 w-3.5" aria-hidden="true" />
                    {run.findingsCount} findings
                  </span>
                  <span className="flex items-center gap-1 text-success">
                    <FileText className="h-3.5 w-3.5" aria-hidden="true" />
                    {run.patchesAccepted} accepted
                  </span>
                  <span className="flex items-center gap-1 text-error">
                    <FileText className="h-3.5 w-3.5" aria-hidden="true" />
                    {run.patchesRejected} rejected
                  </span>
                </>
              )}
              <ChevronRight className="h-5 w-5 text-text-muted" aria-hidden="true" />
            </div>
          </div>
        </CardContent>
      </Card>
    </Link>
  )
}

export function History() {
  const [searchQuery, setSearchQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState<ReviewStatus[]>([])
  const [repoFilter, setRepoFilter] = useState<string>('all')

  const { data: allReviews, isLoading } = useQuery({
    queryKey: ['history', 'all'],
    queryFn: async () => {
      const services = getServices()
      const allRuns: ReviewRun[] = []
      const repositories = await services.repositories.listRepositories()
      for (const repo of repositories) {
        const prs = await services.pullRequests.listPullRequests(repo.id)
        for (const pr of prs) {
          const runs = await services.reviews.listReviewRuns(pr.id)
          allRuns.push(...runs)
        }
      }
      return allRuns.sort((a, b) => new Date(b.startedAt ?? 0).getTime() - new Date(a.startedAt ?? 0).getTime())
    },
  })

  const { data: repositories } = useQuery({
    queryKey: queryKeys.repositories.all,
    queryFn: () => getServices().repositories.listRepositories(),
  })

  const filteredReviews = useMemo(() => {
    if (!allReviews) return []
    return allReviews.filter((run) => {
      if (statusFilter.length && !statusFilter.includes(run.status)) return false
      if (repoFilter !== 'all') {
        // We'd need to check the PR's repository, simplified for demo
        return true
      }
      if (searchQuery) {
        const query = searchQuery.toLowerCase()
        // In real app, we'd search PR title, repo name, etc.
        if (!run.id.toLowerCase().includes(query) && !run.triggeredBy.toLowerCase().includes(query)) {
          return false
        }
      }
      return true
    })
  }, [allReviews, searchQuery, statusFilter, repoFilter])

  const STATUS_OPTIONS: { value: ReviewStatus; label: string }[] = [
    { value: 'completed', label: 'Completed' },
    { value: 'running', label: 'Running' },
    { value: 'failed', label: 'Failed' },
    { value: 'cancelled', label: 'Cancelled' },
    { value: 'queued', label: 'Queued' },
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-text">Review History</h1>
          <p className="text-text-muted mt-1">Browse and search past review runs</p>
        </div>
      </div>

      <Card>
        <CardContent className="p-4">
          <div className="flex flex-wrap items-center gap-4">
            <div className="relative flex-1 min-w-[200px] max-w-md">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted" aria-hidden="true" />
              <input
                type="search"
                placeholder="Search reviews..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full h-10 pl-10 pr-4 rounded-md border border-border bg-bg-elevated text-text placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-accent text-sm"
                aria-label="Search reviews"
              />
            </div>

            <div className="flex items-center gap-2">
              <Label htmlFor="status-filter" className="text-sm text-text-muted">Status:</Label>
              <select
                id="status-filter"
                value={statusFilter.join(',')}
                onChange={(e) => {
                  const selected = Array.from(e.target.selectedOptions, (opt) => opt.value)
                  setStatusFilter(selected as ReviewStatus[])
                }}
                className="h-10 rounded-md border border-border bg-bg-elevated px-3 text-sm text-text focus:outline-none focus:ring-2 focus:ring-accent"
                multiple
                aria-label="Filter by status"
              >
                {STATUS_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>

            <div className="flex items-center gap-2">
              <Label htmlFor="repo-filter" className="text-sm text-text-muted">Repository:</Label>
              <select
                id="repo-filter"
                value={repoFilter}
                onChange={(e) => setRepoFilter(e.target.value)}
                className="h-10 rounded-md border border-border bg-bg-elevated px-3 text-sm text-text focus:outline-none focus:ring-2 focus:ring-accent"
                aria-label="Filter by repository"
              >
                <option value="all">All Repositories</option>
                {repositories?.map((repo) => (
                  <option key={repo.id} value={repo.id}>{repo.name}</option>
                ))}
              </select>
            </div>
          </div>
        </CardContent>
      </Card>

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4, 5].map((i) => <Skeleton key={i} className="h-28" />)}
        </div>
      ) : filteredReviews.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <FileText className="h-16 w-16 mx-auto mb-4 opacity-50" aria-hidden="true" />
            <h3 className="text-lg font-medium text-text mb-2">No reviews found</h3>
            <p className="text-text-muted mb-4">Try adjusting your filters or start a new review.</p>
            <Link to="/repositories">
              <Button>Browse Repositories</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {filteredReviews.map((run) => (
            <ReviewHistoryRow key={run.id} run={run} repository={undefined} pullRequest={undefined} />
          ))}
        </div>
      )}
    </div>
  )
}

// Need Label
import { Label } from '@/components/ui/label'