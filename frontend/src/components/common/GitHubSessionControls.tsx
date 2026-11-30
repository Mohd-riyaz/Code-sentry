import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { Button } from '@/components/ui/button'


interface CurrentUser {
    id: string
    displayName: string
    githubLogin: string | null
}


const apiBaseUrl = (
    import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'
).replace(/\/$/, '')


async function getCurrentUser(): Promise<CurrentUser | null> {
    const response = await fetch(`${apiBaseUrl}/api/me`, {
        credentials: 'include',
    })

    if (response.status === 401) {
        return null
    }

    if (!response.ok) {
        throw new Error('Could not check the GitHub session.')
    }

    return response.json() as Promise<CurrentUser>
}


async function signOut(): Promise<void> {
    const response = await fetch(`${apiBaseUrl}/api/auth/github/logout`, {
        method: 'POST',
        credentials: 'include',
    })

    if (!response.ok) {
        throw new Error('Could not sign out. Please try again.')
    }
}


export function GitHubSessionControls() {
    const queryClient = useQueryClient()

    const userQuery = useQuery({
        queryKey: ['github-session-user'],
        queryFn: getCurrentUser,
        retry: false,
    })

    const logout = useMutation({
        mutationFn: signOut,
        onSuccess: () => {
            // Clear cached repository and user data from the previous session.
            queryClient.clear()
            window.location.assign('/')
        },
    })

    if (userQuery.isLoading) {
        return (
            <span className="text-sm text-text-muted">
                Checking sign-in…
            </span>
        )
    }

    if (userQuery.isError) {
        return (
            <div className="flex items-center gap-2">
                <span className="text-sm text-error" role="alert">
                    Could not check sign-in.
                </span>

                <Button
                    variant="outline"
                    size="sm"
                    onClick={() => userQuery.refetch()}
                >
                    Retry
                </Button>
            </div>
        )
    }

    if (!userQuery.data) {
        return (
            <Button variant="outline" size="sm" asChild>
                <a href={`${apiBaseUrl}/api/auth/github/login`}>
                    Sign in with GitHub
                </a>
            </Button>
        )
    }

    const label =
        userQuery.data.githubLogin ||
        userQuery.data.displayName ||
        'GitHub account'

    return (
        <div className="flex items-center gap-2">
            <span className="max-w-40 truncate text-sm text-text-muted">
                {label}
            </span>

            <Button
                variant="outline"
                size="sm"
                onClick={() => logout.mutate()}
                disabled={logout.isPending}
            >
                {logout.isPending ? 'Signing out…' : 'Sign out'}
            </Button>

            {logout.isError && (
                <span className="text-sm text-error" role="alert">
                    Could not sign out.
                </span>
            )}
        </div>
    )
}