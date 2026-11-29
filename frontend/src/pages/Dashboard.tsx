import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import { Skeleton } from '@/components/ui/skeleton'
import { ArrowRight, GitBranch, FileText, CheckCircle, AlertCircle, Clock, Plus } from 'lucide-react'
import { formatRelativeTime, shortSha, cn } from '@/lib/utils'
import { queryKeys, getServices } from '@/api/client'
import type { ReviewRun, PullRequest, Repository } from '@/types/domain'

function ReviewRunCard({ run }: { run: ReviewRun }) {
  const getStatusColor = (status: ReviewRun['status']) => {
    switch (status) {
      case 'completed':
        return 'text-success bg-success-bg'
      case 'running':
        return 'text-info bg-info-bg'
      case 'failed':
        return 'text-error bg-error-bg'
      case 'cancelled':
        return 'text-text-dim bg-bg-hover'
      default:
        return 'text-warning bg-warning-bg'
    }
  }

  return (
    <Link to={`/reviews/${run.id}`} className="block">
      <Card className="hover:shadow-md transition-shadow">
        <CardContent className="p-4">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-2">
                <Badge variant="outline" className={getStatusColor(run.status)}>
                  {run.status.charAt(0).toUpperCase() + run.status.slice(1)}
                </Badge>
                <span className="text-xs text-text-muted">{formatRelativeTime(run.completedAt ?? run.startedAt)}</span>
              </div>
              <p className="font-medium text-text truncate">Review #{run.id.slice(-8)}</p>
              <p className="text-sm text-text-muted truncate mt-1">
                {run.baseSha ? `base: ${shortSha(run.baseSha)} → head: ${shortSha(run.headSha)}` : 'Pending...'}
              </p>
            </div>
            <ArrowRight className="h-5 w-5 text-text-muted shrink-0" aria-hidden="true" />
          </div>
          {run.status === 'completed' && (
            <div className="mt-4 flex items-center gap-4 text-sm">
              <div className="flex items-center gap-1 text-success">
                <CheckCircle className="h-4 w-4" aria-hidden="true" />
                <span>{run.patchesAccepted} accepted</span>
              </div>
              <div className="flex items-center gap-1 text-error">
                <AlertCircle className="h-4 w-4" aria-hidden="true" />
                <span>{run.patchesRejected} rejected</span>
              </div>
              <div className="flex items-center gap-1 text-text-muted">
                <FileText className="h-4 w-4" aria-hidden="true" />
                <span>{run.findingsCount} findings</span>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </Link>
  )
}

function StatsCard({ title, value, icon: Icon, trend, trendUp = true }: {
  title: string
  value: string | number
  icon: React.ComponentType<{ className?: string }>
  trend?: string
  trendUp?: boolean
}) {
  return (
    <Card>
      <CardContent className="p-4">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm text-text-muted">{title}</p>
            <p className="text-2xl font-bold text-text mt-1">{value}</p>
            {trend && (
              <p className={cn('text-xs mt-1 flex items-center gap-1', trendUp ? 'text-success' : 'text-error')}>
                <span className="h-1 w-1 rounded-full bg-current" aria-hidden="true" />
                {trend}
              </p>
            )}
          </div>
          <div className="h-10 w-10 rounded-lg bg-accent-bg flex items-center justify-center text-accent">
            <Icon className="h-5 w-5" aria-hidden="true" />
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

function RecentActivity() {
  const { data: reviews, isLoading } = useQuery({
    queryKey: queryKeys.reviews.all('all'),
    queryFn: async () => {
      const services = getServices()
      const allRuns: ReviewRun[] = []
      const repos = await services.repositories.listRepositories()
      for (const repo of repos) {
        const prs = await services.pullRequests.listPullRequests(repo.id)
        for (const pr of prs) {
          const runs = await services.reviews.listReviewRuns(pr.id)
          allRuns.push(...runs)
        }
      }
      return allRuns.sort((a, b) => new Date(b.startedAt ?? 0).getTime() - new Date(a.startedAt ?? 0).getTime()).slice(0, 5)
    },
  })

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">Recent Reviews</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {[1, 2, 3].map((i) => (
              <Skeleton key={i} className="h-20" />
            ))}
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="flex items-center gap-2">Recent Reviews</CardTitle>
        <Link to="/reviews" className="text-sm text-accent hover:underline">
          View all
        </Link>
      </CardHeader>
      <CardContent>
        {reviews?.length === 0 ? (
          <div className="text-center py-8 text-text-muted">
            <GitBranch className="h-12 w-12 mx-auto mb-3 opacity-50" aria-hidden="true" />
            <p>No reviews yet</p>
            <Link to="/repositories" className="mt-2 inline-block">
              <Button size="sm">Start a review</Button>
            </Link>
          </div>
        ) : (
          <div className="space-y-2">
            {reviews?.map((run) => (
              <ReviewRunCard key={run.id} run={run} />
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

function QuickActions() {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">Quick Actions</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <Link to="/repositories">
          <Button className="w-full justify-start gap-3" variant="outline">
            <GitBranch className="h-5 w-5" aria-hidden="true" />
            <span>Browse repositories</span>
          </Button>
        </Link>
        <Link to="/history">
          <Button className="w-full justify-start gap-3" variant="outline">
            <FileText className="h-5 w-5" aria-hidden="true" />
            <span>View review history</span>
          </Button>
        </Link>
        <Link to="/settings">
          <Button className="w-full justify-start gap-3" variant="outline">
            <Plus className="h-5 w-5" aria-hidden="true" />
            <span>Configure integrations</span>
          </Button>
        </Link>
      </CardContent>
    </Card>
  )
}

export function Dashboard() {
  const { data: repos } = useQuery({
    queryKey: queryKeys.repositories.all,
    queryFn: () => getServices().repositories.listRepositories(),
  })

  const { data: allReviews } = useQuery({
    queryKey: ['reviews', 'all'],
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
      return allRuns
    },
  })

  const completedReviews = allReviews?.filter((r) => r.status === 'completed') ?? []
  const runningReviews = allReviews?.filter((r) => r.status === 'running') ?? []
  const totalFindings = completedReviews.reduce((sum, r) => sum + r.findingsCount, 0)
  const totalAccepted = completedReviews.reduce((sum, r) => sum + r.patchesAccepted, 0)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-text">Dashboard</h1>
          <p className="text-text-muted mt-1">Overview of recent review activity and quick actions</p>
        </div>
        <Link to="/repositories">
          <Button>
            <Plus className="h-4 w-4" aria-hidden="true" />
            New Review
          </Button>
        </Link>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <StatsCard title="Repositories" value={repos?.length ?? 0} icon={GitBranch} />
        <StatsCard title="Active Reviews" value={runningReviews.length} icon={Clock} />
        <StatsCard title="Total Findings" value={totalFindings} icon={FileText} />
        <StatsCard title="Patches Accepted" value={totalAccepted} icon={CheckCircle} trend={`+${totalAccepted} this week`} />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <RecentActivity />
        </div>
        <div>
          <QuickActions />
        </div>
      </div>
    </div>
  )
}