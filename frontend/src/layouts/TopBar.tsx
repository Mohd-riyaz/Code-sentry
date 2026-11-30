import { LogOut, Settings, User } from 'lucide-react'

import { isApiMode } from '@/api/client'
import { GitHubSessionControls } from '@/components/common/GitHubSessionControls'
import {
  Avatar,
  AvatarFallback,
  AvatarImage,
} from '@/components/ui/avatar'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Label } from '@/components/ui/label'
import { useTheme } from '@/lib/theme'


export function TopBar() {
  const { theme, setTheme } = useTheme()

  const useGitHubSession =
    isApiMode && import.meta.env.VITE_USE_SESSION === 'true'

  return (
    <header className="cs-topbar sticky top-0 z-30 h-16 w-full border-b border-border bg-bg-elevated/95 backdrop-blur">
      <div className="ml-64 flex h-full items-center justify-between px-4">
        <div className="flex min-w-0 items-center gap-4">
          <h1 className="max-w-[300px] truncate text-lg font-semibold text-text">
            CodeSentry
          </h1>
        </div>

        <div className="flex items-center gap-3">
          <div className="hidden items-center gap-2 sm:flex">
            <Label
              htmlFor="theme-select"
              className="text-xs text-text-muted"
            >
              Theme
            </Label>

            <select
              id="theme-select"
              value={theme}
              onChange={(event) =>
                setTheme(
                  event.target.value as 'dark' | 'light' | 'system',
                )
              }
              className="h-9 rounded-lg border border-border bg-bg px-3 py-1 text-xs text-text transition-colors hover:border-border-strong focus:outline-none focus:ring-2 focus:ring-accent"
              aria-label="Select theme"
            >
              <option value="dark">Dark</option>
              <option value="light">Light</option>
              <option value="system">System</option>
            </select>
          </div>

          {useGitHubSession ? (
            <GitHubSessionControls />
          ) : (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className="relative h-9 w-9 rounded-full"
                  aria-label="Open user menu"
                >
                  <Avatar className="h-9 w-9">
                    <AvatarImage
                      src="https://github.com/github.png"
                      alt=""
                    />

                    <AvatarFallback className="bg-accent text-white">
                      GH
                    </AvatarFallback>
                  </Avatar>
                </Button>
              </DropdownMenuTrigger>

              <DropdownMenuContent align="end" className="w-56">
                <div className="flex items-center gap-2 px-2 py-1">
                  <User
                    className="h-4 w-4 text-text-muted"
                    aria-hidden="true"
                  />

                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-text">
                      Demo User
                    </p>

                    <p className="truncate text-xs text-text-muted">
                      Local demo session
                    </p>
                  </div>
                </div>

                <DropdownMenuSeparator />

                <DropdownMenuItem asChild>
                  <a
                    href="/settings"
                    className="flex w-full items-center gap-2"
                  >
                    <Settings
                      className="h-4 w-4"
                      aria-hidden="true"
                    />
                    Settings
                  </a>
                </DropdownMenuItem>

                <DropdownMenuSeparator />

                <DropdownMenuItem
                  disabled
                  className="text-text-muted"
                >
                  <LogOut
                    className="mr-2 h-4 w-4"
                    aria-hidden="true"
                  />
                  Demo sign-out unavailable
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          )}
        </div>
      </div>
    </header>
  )
}