import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'

import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Skeleton } from '@/components/ui/skeleton'

import {
  GitBranch,
  Lock,
  Globe,
  ExternalLink,
  Plus,
  Search,
} from 'lucide-react'

import {
  cn,
  formatRelativeTime,
  getInitials,
  generateAvatarColor,
} from '@/lib/utils'
import { queryKeys, getServices } from '@/api/client'
import type { Repository } from '@/types/domain'


function RepositoryCard({ repo }: { repo: Repository }) {
  return (
    <Link
      to={`/repositories/${repo.id}`}
      className="block min-w-0"
    >
      <Card className="group h-full transition-shadow hover:shadow-md">
        <CardContent className="p-4">
          <div className="flex min-w-0 items-start justify-between gap-4">
            <div className="flex min-w-0 flex-1 items-start gap-3">
              <div
                className={cn(
                  'flex h-10 w-10 shrink-0 items-center justify-center rounded-lg font-medium text-white',
                  generateAvatarColor(repo.name),
                )}
              >
                {getInitials(repo.name)}
              </div>

              <div className="min-w-0 flex-1">
                <div className="flex min-w-0 items-center gap-2">
                  <h3 className="min-w-0 truncate font-semibold text-text">
                    {repo.name}
                  </h3>

                  {repo.visibility === 'private' ? (
                    <Badge
                      variant="secondary"
                      size="sm"
                      className="shrink-0"
                    >
                      <Lock
                        className="mr-1 h-3 w-3"
                        aria-hidden="true"
                      />
                      Private
                    </Badge>
                  ) : (
                    <Badge
                      variant="outline"
                      size="sm"
                      className="shrink-0"
                    >
                      <Globe
                        className="mr-1 h-3 w-3"
                        aria-hidden="true"
                      />
                      Public
                    </Badge>
                  )}
                </div>

                <p className="mt-1 line-clamp-2 text-sm text-text-muted [overflow-wrap:anywhere]">
                  {repo.description ?? 'No description'}
                </p>
              </div>
            </div>

            <div className="flex shrink-0 items-center gap-2">
              <ExternalLink
                className="h-4 w-4 text-text-muted transition-colors group-hover:text-text"
                aria-hidden="true"
              />
            </div>
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-4 text-sm text-text-muted">
            <div className="flex min-w-0 items-center gap-1">
              <GitBranch
                className="h-3.5 w-3.5 shrink-0"
                aria-hidden="true"
              />
              <span className="break-all">
                {repo.defaultBranch}
              </span>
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
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-text">
            Repositories
          </h1>

          <p className="mt-1 text-text-muted">
            Select a repository to view pull requests and start reviews
          </p>
        </div>

        <Button disabled className="opacity-50">
          <Plus className="h-4 w-4" aria-hidden="true" />
          Add Repository
        </Button>
      </div>

      <div className="flex gap-2">
        <div className="relative max-w-md flex-1">
          <Search
            className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-muted"
            aria-hidden="true"
          />

          <input
            type="search"
            placeholder="Search repositories..."
            className="h-10 w-full rounded-md border border-border bg-bg-elevated pl-10 pr-4 text-text placeholder:text-text-muted focus:outline-none focus:ring-2 focus:ring-accent"
            aria-label="Search repositories"
          />
        </div>
      </div>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3, 4, 5, 6].map((item) => (
            <Card key={item}>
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
            <GitBranch
              className="mx-auto mb-4 h-16 w-16 opacity-50"
              aria-hidden="true"
            />

            <h3 className="mb-2 text-lg font-medium text-text">
              No repositories found
            </h3>

            <p className="mb-4 text-text-muted">
              Connect your GitHub account in Settings to see repositories here.
            </p>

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