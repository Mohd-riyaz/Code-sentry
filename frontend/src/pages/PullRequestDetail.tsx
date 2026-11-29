import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { Separator } from '@/components/ui/separator'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter, DialogTrigger } from '@/components/ui/dialog'
import { GitBranch, FileText, Clock, ChevronRight, ExternalLink, ArrowLeft, Play, Loader2, AlertTriangle } from 'lucide-react'
import { formatRelativeTime, shortSha, cn } from '@/lib/utils'
import { queryKeys, getServices } from '@/api/client'
import type { PullRequest, ReviewRun, ReviewStatus } from '@/types/domain'
import { useState } from 'react'

type BadgeVariant = 'default' | 'secondary' | 'destructive' | 'outline' | 'success' | 'warning' | 'info'

function StatusBadge({ status }: { status: ReviewStatus }) {
  const variants: Record<ReviewStatus, BadgeVariant> = {
    queued: 'secondary',
    running: 'info',
    completed: 'success',
    failed: 'destructive',
    cancelled: 'secondary',
  }
  const icons: Record<ReviewStatus, React.ComponentType<{ className?: string }>> = {
    queued: Clock,
    running: Loader2,
    completed: FileText,
    failed: AlertTriangle,
    cancelled: Clock,
  }
  const Icon = icons[status]
  return (
    <Badge variant={variants[status]} className="gap-1">
      <Icon className="h-3 w-3" aria-hidden="true" />
      {status.charAt(0).toUpperCase() + status.slice(1)}
    </Badge>
  )
}

function ReviewRunCard({ run, onStartReview }: { run: ReviewRun; onStartReview: () => void }) {
  const isRunning = run.status === 'running' || run.status === 'queued'

  return (
    <Card className={cn('hover:shadow-md transition-shadow', isRunning && 'ring-2 ring-info/50')}>
      <CardContent className="p-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-2">
              <StatusBadge status={run.status} />
              <span className="text-xs text-text-muted">
                {run.completedAt ? formatRelativeTime(run.completedAt) : run.startedAt ? formatRelativeTime(run.startedAt) : 'Pending'}
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-4 text-sm text-text-muted">
              <div className="flex items-center gap-1 font-mono">
                <span>base: {shortSha(run.baseSha)}</span>
                <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                <span>head: {shortSha(run.headSha)}</span>
              </div>
              <div className="flex items-center gap-1">
                <span>by {run.triggeredBy}</span>
              </div>
            </div>
            {run.status === 'completed' && (
              <div className="mt-3 flex items-center gap-4 text-sm">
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
              </div>
            )}
          </div>
          <div className="flex items-center gap-2 shrink-0">
            {run.status === 'completed' && (
              <Button variant="outline" size="sm" asChild>
                <a href={`/reviews/${run.id}`} className="flex items-center gap-1">
                  View Results
                </a>
              </Button>
            )}
            {isRunning && (
              <Button variant="outline" size="sm" disabled>
                <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                <span>Running...</span>
              </Button>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

export function PullRequestDetail() {
  const { repoId, prId } = useParams<{ repoId: string; prId: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [showStartDialog, setShowStartDialog] = useState(false)
  const [selectedBaseSha, setSelectedBaseSha] = useState('')
  const [selectedHeadSha, setSelectedHeadSha] = useState('')

  const { data: pr, isLoading: prLoading } = useQuery({
    queryKey: queryKeys.pullRequests.detail(prId!),
    queryFn: () => getServices().pullRequests.getPullRequest(prId!),
    enabled: !!prId,
  })

  const { data: reviews, isLoading: reviewsLoading } = useQuery({
    queryKey: queryKeys.reviews.all(prId!),
    queryFn: () => getServices().reviews.listReviewRuns(prId!),
    enabled: !!prId,
  })

  const startReviewMutation = useMutation({
    mutationFn: ({ baseSha, headSha }: { baseSha: string; headSha: string }) =>
      getServices().reviews.startReview(prId!, baseSha, headSha),
    onSuccess: (newRun) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.reviews.all(prId!) })
      setShowStartDialog(false)
      navigate(`/reviews/${newRun.id}`)
    },
    onError: (error) => {
      console.error('Failed to start review:', error)
      alert('Failed to start review. Please try again.')
    },
  })

  const handleStartReview = (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedBaseSha || !selectedHeadSha) return
    startReviewMutation.mutate({ baseSha: selectedBaseSha, headSha: selectedHeadSha })
  }

  if (prLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <div className="grid gap-4 md:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <Card key={i}><CardContent className="p-4"><Skeleton className="h-28" /></CardContent></Card>
          ))}
        </div>
      </div>
    )
  }

  if (!pr) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-text mb-2">Pull request not found</h2>
        <Button variant="outline" onClick={() => navigate(`/repositories/${repoId}`)}>
          <ArrowLeft className="h-4 w-4 mr-2" aria-hidden="true" />
          Back to repository
        </Button>
      </div>
    )
  }

  const latestReview = reviews?.[0]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-4">
          <Link to={`/repositories/${repoId}`} className="text-text-muted hover:text-text transition-colors">
            <ArrowLeft className="h-5 w-5" aria-hidden="true" />
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-text-muted font-mono">#{pr.number}</span>
              <h1 className="text-2xl font-bold text-text truncate max-w-2xl">{pr.title}</h1>
            </div>
            <p className="text-text-muted mt-1">{pr.description ?? 'No description'}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild>
            <a href={pr.url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1">
              <ExternalLink className="h-4 w-4" aria-hidden="true" />
              View on GitHub
            </a>
          </Button>
          <Dialog open={showStartDialog} onOpenChange={setShowStartDialog}>
            <DialogTrigger asChild>
              <Button>
                <Play className="h-4 w-4 mr-2" aria-hidden="true" />
                Start Review
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Start New Review</DialogTitle>
                <DialogDescription>
                  Configure the review parameters. The review will analyze the changes between the base and head commits.
                </DialogDescription>
              </DialogHeader>
              <form onSubmit={handleStartReview}>
                <div className="space-y-4 py-4">
                  <div>
                    <label htmlFor="baseSha" className="block text-sm font-medium mb-1">
                      Base SHA
                    </label>
                    <input
                      id="baseSha"
                      type="text"
                      value={selectedBaseSha || pr.baseSha}
                      onChange={(e) => setSelectedBaseSha(e.target.value)}
                      className="w-full h-10 rounded-md border border-border bg-bg-elevated px-3 text-sm text-text placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-accent font-mono"
                      placeholder={pr.baseSha}
                      readOnly={!selectedBaseSha}
                    />
                    <p className="text-xs text-text-muted mt-1">Default: {pr.baseSha}</p>
                  </div>
                  <div>
                    <label htmlFor="headSha" className="block text-sm font-medium mb-1">
                      Head SHA
                    </label>
                    <input
                      id="headSha"
                      type="text"
                      value={selectedHeadSha || pr.headSha}
                      onChange={(e) => setSelectedHeadSha(e.target.value)}
                      className="w-full h-10 rounded-md border border-border bg-bg-elevated px-3 text-sm text-text placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-accent font-mono"
                      placeholder={pr.headSha}
                      readOnly={!selectedHeadSha}
                    />
                    <p className="text-xs text-text-muted mt-1">Default: {pr.headSha}</p>
                  </div>
                </div>
                <DialogFooter>
                  <Button type="button" variant="outline" onClick={() => setShowStartDialog(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={startReviewMutation.isPending}>
                    {startReviewMutation.isPending ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin mr-2" aria-hidden="true" />
                        Starting...
                      </>
                    ) : (
                      <>
                        <Play className="h-4 w-4 mr-2" aria-hidden="true" />
                        Start Review
                      </>
                    )}
                  </Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-4 text-sm text-text-muted">
        <div className="flex items-center gap-1">
          <GitBranch className="h-4 w-4" aria-hidden="true" />
          <span>
            <code className="font-mono">{pr.baseBranch}</code> ← <code className="font-mono">{pr.headBranch}</code>
          </span>
        </div>
        <div className="flex items-center gap-1">
          <span>Author:</span>
          <span className="font-medium text-text">{pr.author}</span>
        </div>
        <div className="flex items-center gap-1">
          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Updated {formatRelativeTime(pr.updatedAt)}</span>
        </div>
        <div className="flex items-center gap-1 font-mono">
          <span>base: {shortSha(pr.baseSha)}</span>
          <span>→</span>
          <span>head: {shortSha(pr.headSha)}</span>
        </div>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">Review Runs</CardTitle>
          <div className="flex items-center gap-2">
            <Dialog open={showStartDialog} onOpenChange={setShowStartDialog}>
              <DialogTrigger asChild>
                <Button size="sm">
                  <Play className="h-4 w-4 mr-2" aria-hidden="true" />
                  New Review
                </Button>
              </DialogTrigger>
            </Dialog>
          </div>
        </CardHeader>
        <CardContent>
          {reviewsLoading ? (
            <div className="space-y-3">
              {[1, 2, 3].map((i) => <Skeleton key={i} className="h-28" />)}
            </div>
          ) : reviews?.length === 0 ? (
            <div className="text-center py-8">
              <FileText className="h-12 w-12 mx-auto mb-3 opacity-50" aria-hidden="true" />
              <p className="text-text-muted mb-4">No review runs yet</p>
              <Button onClick={() => setShowStartDialog(true)}>
                <Play className="h-4 w-4 mr-2" aria-hidden="true" />
                Start First Review
              </Button>
            </div>
          ) : (
            <div className="space-y-3">
              {reviews?.map((run) => (
                <ReviewRunCard key={run.id} run={run} onStartReview={() => setShowStartDialog(true)} />
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

// Need to import Link
import { Link } from 'react-router-dom'