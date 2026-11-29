import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'
import { GitBranch, Lock, Globe, ExternalLink, Plus, Search } from 'lucide-react'
import { formatRelativeTime, getInitials, generateAvatarColor } from '@/lib/utils'
import { queryKeys, getServices } from '@/api/client'
import type { Repository } from '@/types/domain'
import { cn } from '@/lib/utils'

function RepositoryCard({ repo }: { repo: Repository }) {
  return (
    <Link to={`/repositories/${repo.id}`} className="block">
      <Card className="hover:shadow-md transition-shadow group">
        <CardContent className="p-4">
          <div className="flex items-start justify-between gap-4">
            <div className="flex items-center gap-3">
              <div
                className={cn(
                  'h-10 w-10 rounded-lg flex items-center justify-center text-white font-medium shrink-0',
                  generateAvatarColor(repo.name)
                )}
              >
                {getInitials(repo.name)}
              </div>
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <h3 className="font-semibold text-text truncate">{repo.name}</h3>
                  {repo.visibility === 'private' ? (
                    <Badge variant="secondary" size="sm">
                      <Lock className="h-3 w-3 mr-1" aria-hidden="true" />
                      Private
                    </Badge>
                  ) : (
                    <Badge variant="outline" size="sm">
                      <Globe className="h-3 w-3 mr-1" aria-hidden="true" />
                      Public
                    </Badge>
                  )}
                </div>
                <p className="text-sm text-text-muted truncate mt-1">{repo.description ?? 'No description'}</p>
              </div>
            </div>
            <div className="flex items-center gap-2 shrink-0">
              <ExternalLink className="h-4 w-4 text-text-muted group-hover:text-text transition-colors" aria-hidden="true" />
            </div>
          </div>
          <div className="mt-4 flex flex-wrap items-center gap-4 text-sm text-text-muted">
            <div className="flex items-center gap-1">
              <GitBranch className="h-3.5 w-3.5" aria-hidden="true" />
              <span>{repo.defaultBranch}</span>
            </div>
            <div className="flex items-center gap-1">
              <span>Updated</span>
              <span>{formatRelativeTime(repo.updatedAt)}</span>
            </div>
          </div>
        </CardContent>
      </Card>
    </Link>
  )
}

export function Repositories() {
  const { data: repositories, isLoading } = useQuery({
    queryKey: queryKeys.repositories.all,
    queryFn: () => getServices().repositories.listRepositories(),
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-text">Repositories</h1>
          <p className="text-text-muted mt-1">Select a repository to view pull requests and start reviews</p>
        </div>
        <Button disabled className="opacity-50">
          <Plus className="h-4 w-4" aria-hidden="true" />
          Add Repository
        </Button>
      </div>

      <div className="flex gap-2">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted" aria-hidden="true" />
          <input
            type="search"
            placeholder="Search repositories..."
            className="w-full h-10 pl-10 pr-4 rounded-md border border-border bg-bg-elevated text-text placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-accent"
            aria-label="Search repositories"
          />
        </div>
      </div>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <Card key={i}>
              <CardContent className="p-4">
                <Skeleton className="h-10 w-10 rounded-lg" />
                <div className="mt-3 space-y-2">
                  <Skeleton className="h-4 w-3/4" />
                  <Skeleton className="h-4 w-1/2" />
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : repositories?.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <GitBranch className="h-16 w-16 mx-auto mb-4 opacity-50" aria-hidden="true" />
            <h3 className="text-lg font-medium text-text mb-2">No repositories found</h3>
            <p className="text-text-muted mb-4">Connect your GitHub account in Settings to see repositories here.</p>
            <Link to="/settings">
              <Button>Go to Settings</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {repositories?.map((repo) => (
            <RepositoryCard key={repo.id} repo={repo} />
          ))}
        </div>
      )}
    </div>
  )
}