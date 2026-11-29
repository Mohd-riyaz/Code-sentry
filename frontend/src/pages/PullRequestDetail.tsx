import { useState } from 'react'
import type { ComponentType, FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { getServices, queryKeys } from '@/api/client'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Skeleton } from '@/components/ui/skeleton'
import { cn, formatRelativeTime, shortSha } from '@/lib/utils'
import type { ReviewRun, ReviewStatus } from '@/types/domain'

import {
  AlertTriangle,
  ArrowLeft,
  ChevronRight,
  Clock,
  ExternalLink,
  FileText,
  GitBranch,
  Loader2,
  Play,
} from 'lucide-react'

type BadgeVariant =
  | 'default'
  | 'secondary'
  | 'destructive'
  | 'outline'
  | 'success'
  | 'warning'
  | 'info'

function StatusBadge({ status }: { status: ReviewStatus }) {
  const variants: Record<ReviewStatus, BadgeVariant> = {
    queued: 'secondary',
    running: 'info',
    completed: 'success',
    failed: 'destructive',
    cancelled: 'secondary',
  }

  const icons: Record<ReviewStatus, ComponentType<{ className?: string }>> = {
    queued: Clock,
    running: Loader2,
    completed: FileText,
    failed: AlertTriangle,
    cancelled: Clock,
  }

  const Icon = icons[status]

  return (
    <Badge variant={variants[status]} className="gap-1">
      <Icon
        className={cn('h-3 w-3', status === 'running' && 'animate-spin')}
        aria-hidden="true"
      />
      {status.charAt(0).toUpperCase() + status.slice(1)}
    </Badge>
  )
}

function ReviewRunCard({ run }: { run: ReviewRun }) {
  const isRunning = run.status === 'running' || run.status === 'queued'

  return (
    <Card
      className={cn(
        'hover:shadow-md transition-shadow',
        isRunning && 'ring-2 ring-info/50'
      )}
    >
      <CardContent className="p-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-2">
              <StatusBadge status={run.status} />

              <span className="text-xs text-text-muted">
                {run.completedAt
                  ? formatRelativeTime(run.completedAt)
                  : run.startedAt
                    ? formatRelativeTime(run.startedAt)
                    : 'Pending'}
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-4 text-sm text-text-muted">
              <div className="flex items-center gap-1 font-mono">
                <span>base: {shortSha(run.baseSha)}</span>
                <ChevronRight
                  className="h-3.5 w-3.5"
                  aria-hidden="true"
                />
                <span>head: {shortSha(run.headSha)}</span>
              </div>

              <div className="flex items-center gap-1">
                <span>by {run.triggeredBy}</span>
              </div>
            </div>

            {run.status === 'completed' && (
              <div className="mt-3 flex items-center gap-4 text-sm">
                <span className="flex items-center gap-1 text-success">
                  <FileText
                    className="h-3.5 w-3.5"
                    aria-hidden="true"
                  />
                  {run.findingsCount} findings
                </span>

                <span className="flex items-center gap-1 text-success">
                  <FileText
                    className="h-3.5 w-3.5"
                    aria-hidden="true"
                  />
                  {run.patchesAccepted} accepted
                </span>

                <span className="flex items-center gap-1 text-error">
                  <FileText
                    className="h-3.5 w-3.5"
                    aria-hidden="true"
                  />
                  {run.patchesRejected} rejected
                </span>
              </div>
            )}
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {run.status === 'completed' && (
              <Button variant="outline" size="sm" asChild>
                <Link
                  to={`/reviews/${run.id}`}
                  className="flex items-center gap-1"
                >
                  View Results
                </Link>
              </Button>
            )}

            {isRunning && (
              <Button variant="outline" size="sm" disabled>
                <Loader2
                  className="h-3.5 w-3.5 animate-spin"
                  aria-hidden="true"
                />
                <span>Running...</span>
              </Button>
            )}

            {run.status === 'failed' && (
              <Button variant="outline" size="sm" asChild>
                <Link to={`/reviews/${run.id}`}>View Details</Link>
              </Button>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

export function PullRequestDetail() {
  const { repoId, prId } = useParams<{
    repoId: string
    prId: string
  }>()

  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const [showStartDialog, setShowStartDialog] = useState(false)
  const [startError, setStartError] = useState('')

  const {
    data: pr,
    isLoading: prLoading,
    isError: prError,
  } = useQuery({
    queryKey: queryKeys.pullRequests.detail(prId!),
    queryFn: () => getServices().pullRequests.getPullRequest(prId!),
    enabled: !!prId,
  })

  const {
    data: reviews,
    isLoading: reviewsLoading,
    isError: reviewsError,
  } = useQuery({
    queryKey: queryKeys.reviews.all(prId!),
    queryFn: () => getServices().reviews.listReviewRuns(prId!),
    enabled: !!prId,
    refetchInterval: (query) => {
      const runs = query.state.data

      return runs?.some(
        (run) => run.status === 'queued' || run.status === 'running'
      )
        ? 3000
        : false
    },
  })

  const startReviewMutation = useMutation({
    mutationFn: ({
      baseSha,
      headSha,
    }: {
      baseSha: string
      headSha: string
    }) => getServices().reviews.startReview(prId!, baseSha, headSha),

    onSuccess: (newRun) => {
      queryClient.invalidateQueries({
        queryKey: queryKeys.reviews.all(prId!),
      })

      setShowStartDialog(false)
      setStartError('')
      navigate(`/reviews/${newRun.id}`)
    },

    onError: (error) => {
      console.error('Failed to start review:', error)

      setStartError(
        error instanceof Error
          ? error.message
          : 'Failed to start review. Please try again.'
      )
    },
  })

  const openStartDialog = () => {
    setStartError('')
    setShowStartDialog(true)
  }

  const handleStartReview = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setStartError('')

    if (!prId || !pr) {
      setStartError('Pull request information is not available.')
      return
    }

    const baseSha = pr.baseSha?.trim()
    const headSha = pr.headSha?.trim()

    if (!baseSha || !headSha) {
      setStartError('The pull request is missing a base or head commit SHA.')
      return
    }

    startReviewMutation.mutate({ baseSha, headSha })
  }

  if (prLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />

        <div className="grid gap-4 md:grid-cols-3">
          {[1, 2, 3].map((item) => (
            <Card key={item}>
              <CardContent className="p-4">
                <Skeleton className="h-28" />
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    )
  }

  if (prError || !pr) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-text mb-2">
          {prError ? 'Could not load pull request' : 'Pull request not found'}
        </h2>

        {prError && (
          <p className="text-text-muted mb-4">
            Check the backend connection and try again.
          </p>
        )}

        <Button
          variant="outline"
          onClick={() => navigate(`/repositories/${repoId}`)}
        >
          <ArrowLeft className="h-4 w-4 mr-2" aria-hidden="true" />
          Back to repository
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-4">
          <Link
            to={`/repositories/${repoId}`}
            className="text-text-muted hover:text-text transition-colors"
            aria-label="Back to repository"
          >
            <ArrowLeft className="h-5 w-5" aria-hidden="true" />
          </Link>

          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-text-muted font-mono">
                #{pr.number}
              </span>

              <h1 className="text-2xl font-bold text-text truncate max-w-2xl">
                {pr.title}
              </h1>
            </div>

            <p className="text-text-muted mt-1">
              {pr.description ?? 'No description'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button variant="outline" asChild>
            <a
              href={pr.url}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-1"
            >
              <ExternalLink className="h-4 w-4" aria-hidden="true" />
              View on GitHub
            </a>
          </Button>

          <Button onClick={openStartDialog}>
            <Play className="h-4 w-4 mr-2" aria-hidden="true" />
            Start Review
          </Button>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-4 text-sm text-text-muted">
        <div className="flex items-center gap-1">
          <GitBranch className="h-4 w-4" aria-hidden="true" />
          <span>
            <code className="font-mono">{pr.baseBranch}</code>
            {' ← '}
            <code className="font-mono">{pr.headBranch}</code>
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
          <CardTitle className="flex items-center gap-2">
            Review Runs
          </CardTitle>

          <Button size="sm" onClick={openStartDialog}>
            <Play className="h-4 w-4 mr-2" aria-hidden="true" />
            New Review
          </Button>
        </CardHeader>

        <CardContent>
          {reviewsLoading ? (
            <div className="space-y-3">
              {[1, 2, 3].map((item) => (
                <Skeleton key={item} className="h-28" />
              ))}
            </div>
          ) : reviewsError ? (
            <div className="text-center py-8">
              <p className="text-error">
                Could not load review history. Please try again.
              </p>
            </div>
          ) : reviews?.length === 0 ? (
            <div className="text-center py-8">
              <FileText
                className="h-12 w-12 mx-auto mb-3 opacity-50"
                aria-hidden="true"
              />

              <p className="text-text-muted mb-4">
                No review runs yet
              </p>

              <Button onClick={openStartDialog}>
                <Play className="h-4 w-4 mr-2" aria-hidden="true" />
                Start First Review
              </Button>
            </div>
          ) : (
            <div className="space-y-3">
              {reviews?.map((run) => (
                <ReviewRunCard key={run.id} run={run} />
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Dialog
        open={showStartDialog}
        onOpenChange={(open) => {
          setShowStartDialog(open)

          if (!open) {
            setStartError('')
          }
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Start New Review</DialogTitle>

            <DialogDescription>
              The review will analyze the changes between these pull request
              commits.
            </DialogDescription>
          </DialogHeader>

          <form onSubmit={handleStartReview}>
            <div className="space-y-4 py-4">
              <div>
                <label
                  htmlFor="baseSha"
                  className="block text-sm font-medium mb-1"
                >
                  Base SHA
                </label>

                <input
                  id="baseSha"
                  type="text"
                  value={pr.baseSha}
                  readOnly
                  className="w-full h-10 rounded-md border border-border bg-bg-elevated px-3 text-sm text-text font-mono"
                />
              </div>

              <div>
                <label
                  htmlFor="headSha"
                  className="block text-sm font-medium mb-1"
                >
                  Head SHA
                </label>

                <input
                  id="headSha"
                  type="text"
                  value={pr.headSha}
                  readOnly
                  className="w-full h-10 rounded-md border border-border bg-bg-elevated px-3 text-sm text-text font-mono"
                />
              </div>

              {startError && (
                <p
                  role="alert"
                  className="text-sm text-error"
                >
                  {startError}
                </p>
              )}
            </div>

            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowStartDialog(false)}
                disabled={startReviewMutation.isPending}
              >
                Cancel
              </Button>

              <Button
                type="submit"
                disabled={startReviewMutation.isPending}
              >
                {startReviewMutation.isPending ? (
                  <>
                    <Loader2
                      className="h-4 w-4 animate-spin mr-2"
                      aria-hidden="true"
                    />
                    Starting...
                  </>
                ) : (
                  <>
                    <Play
                      className="h-4 w-4 mr-2"
                      aria-hidden="true"
                    />
                    Start Review
                  </>
                )}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  )
}