import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { Separator } from '@/components/ui/separator'
import { GitBranch, FileText, Clock, ChevronRight, ExternalLink, ArrowLeft } from 'lucide-react'
import { formatRelativeTime, shortSha, getInitials, generateAvatarColor } from '@/lib/utils'
import { queryKeys, getServices } from '@/api/client'
import type { PullRequest, Repository } from '@/types/domain'
import { cn } from '@/lib/utils'

function PullRequestCard({ pr }: { pr: PullRequest }) {
  const getStateBadge = (state: PullRequest['state'], draft: boolean) => {
    if (draft) return <Badge variant="secondary">Draft</Badge>
    switch (state) {
      case 'open':
        return <Badge variant="outline" className="bg-info-bg text-info border-info-border">Open</Badge>
      case 'closed':
        return <Badge variant="destructive">Closed</Badge>
      case 'merged':
        return <Badge variant="success">Merged</Badge>
    }
  }

  return (
    <Link to={`/repositories/${pr.repositoryId}/pull-requests/${pr.id}`} className="block">
      <Card className="hover:shadow-md transition-shadow">
        <CardContent className="p-4">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-3 flex-wrap">
                <span className="text-sm text-text-muted font-mono">#{pr.number}</span>
                <h3 className="font-medium text-text truncate">{pr.title}</h3>
                {getStateBadge(pr.state, pr.draft)}
              </div>
              <p className="text-sm text-text-muted truncate mt-2">{pr.description ?? 'No description'}</p>
              <div className="mt-3 flex flex-wrap items-center gap-4 text-sm text-text-muted">
                <div className="flex items-center gap-1">
                  <GitBranch className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>{pr.baseBranch} ← {pr.headBranch}</span>
                </div>
                <div className="flex items-center gap-1">
                  <span>by</span>
                  <span className="font-medium text-text">{pr.author}</span>
                </div>
                <div className="flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>{formatRelativeTime(pr.updatedAt)}</span>
                </div>
              </div>
            </div>
            <ChevronRight className="h-5 w-5 text-text-muted shrink-0" aria-hidden="true" />
          </div>
          <Separator className="my-3" />
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs text-text-muted font-mono">
              <span>base: {shortSha(pr.baseSha)}</span>
              <span>→</span>
              <span>head: {shortSha(pr.headSha)}</span>
            </div>
            <Button variant="ghost" size="sm" asChild>
              <a href={pr.url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1">
                <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                <span>View on GitHub</span>
              </a>
            </Button>
          </div>
        </CardContent>
      </Card>
    </Link>
  )
}

export function RepositoryDetail() {
  const { repoId } = useParams<{ repoId: string }>()
  const navigate = useNavigate()

  const { data: repository, isLoading: repoLoading } = useQuery({
    queryKey: queryKeys.repositories.detail(repoId!),
    queryFn: () => getServices().repositories.getRepository(repoId!),
    enabled: !!repoId,
  })

  const { data: pullRequests, isLoading: prsLoading } = useQuery({
    queryKey: queryKeys.pullRequests.all(repoId!),
    queryFn: () => getServices().pullRequests.listPullRequests(repoId!),
    enabled: !!repoId,
  })

  if (repoLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-4 w-64" />
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <Card key={i}>
              <CardContent className="p-4">
                <Skeleton className="h-6 w-3/4" />
                <Skeleton className="h-4 w-1/2 mt-2" />
                <Skeleton className="h-4 w-1/3 mt-2" />
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    )
  }

  if (!repository) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold text-text mb-2">Repository not found</h2>
        <Button variant="outline" onClick={() => navigate('/repositories')}>
          <ArrowLeft className="h-4 w-4 mr-2" aria-hidden="true" />
          Back to repositories
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-4">
          <Link to="/repositories" className="text-text-muted hover:text-text transition-colors">
            <ArrowLeft className="h-5 w-5" aria-hidden="true" />
          </Link>
          <div
            className={cn(
              'h-12 w-12 rounded-lg flex items-center justify-center text-white font-medium',
              generateAvatarColor(repository.name)
            )}
          >
            {getInitials(repository.name)}
          </div>
          <div>
            <h1 className="text-2xl font-bold text-text">{repository.name}</h1>
            <p className="text-text-muted">{repository.fullName}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild>
            <a href={repository.url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1">
              <ExternalLink className="h-4 w-4" aria-hidden="true" />
              View on GitHub
            </a>
          </Button>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-4 text-sm text-text-muted">
        <div className="flex items-center gap-1">
          <GitBranch className="h-4 w-4" aria-hidden="true" />
          <span>Default branch: <code className="font-mono">{repository.defaultBranch}</code></span>
        </div>
        <div className="flex items-center gap-1">
          {repository.visibility === 'private' ? (
            <>
              <span className="h-4 w-4" aria-hidden="true">🔒</span>
              <span>Private</span>
            </>
          ) : (
            <>
              <span className="h-4 w-4" aria-hidden="true">🌐</span>
              <span>Public</span>
            </>
          )}
        </div>
        <div className="flex items-center gap-1">
          <span>Updated {formatRelativeTime(repository.updatedAt)}</span>
        </div>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">Pull Requests</CardTitle>
          <span className="text-sm text-text-muted">{pullRequests?.length ?? 0} pull requests</span>
        </CardHeader>
        <CardContent>
          {prsLoading ? (
            <div className="space-y-3">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-28" />
              ))}
            </div>
          ) : pullRequests?.length === 0 ? (
            <div className="text-center py-8 text-text-muted">
              <FileText className="h-12 w-12 mx-auto mb-3 opacity-50" aria-hidden="true" />
              <p>No pull requests found</p>
            </div>
          ) : (
            <div className="space-y-3">
              {pullRequests?.map((pr) => (
                <PullRequestCard key={pr.id} pr={pr} />
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}