'use client'

import { useTheme } from '@/lib/theme'
import { Button } from '@/components/ui/button'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger, DropdownMenuSeparator } from '@/components/ui/dropdown-menu'
import { Switch } from '@/components/ui/switch'
import { Label } from '@/components/ui/label'
import { Sun, Moon, Monitor, User, LogOut, Settings } from 'lucide-react'
import { cn } from '@/lib/utils'

export function TopBar() {
  const { theme, resolvedTheme, setTheme } = useTheme()

  return (
    <header className="sticky top-0 z-30 w-full h-16 border-b border-border bg-bg-elevated/95 backdrop-blur supports-[backdrop-filter]:bg-bg-elevated/80">
      <div className="flex h-full items-center justify-between px-4 ml-64">
        <div className="flex items-center gap-4">
          <h1 className="text-lg font-semibold text-text truncate max-w-[300px]">
            CodeSentry
          </h1>
        </div>

        <div className="flex items-center gap-3">
          <div className="hidden sm:flex items-center gap-2">
            <Label htmlFor="theme-select" className="text-xs text-text-muted">
              Theme
            </Label>
            <select
              id="theme-select"
              value={theme}
              onChange={(e) => setTheme(e.target.value as 'dark' | 'light' | 'system')}
              className="h-8 rounded-md border border-border bg-bg px-2 py-1 text-xs text-text focus:outline-none focus:ring-2 focus:ring-accent"
              aria-label="Select theme"
            >
              <option value="dark">Dark</option>
              <option value="light">Light</option>
              <option value="system">System</option>
            </select>
          </div>

          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="icon" className="relative h-9 w-9 rounded-full">
                <Avatar className="h-9 w-9">
                  <AvatarImage src="https://github.com/github.png" alt="" />
                  <AvatarFallback className="bg-accent text-white">GH</AvatarFallback>
                </Avatar>
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56">
              <div className="flex items-center gap-2 px-2 py-1">
                <User className="h-4 w-4 text-text-muted" aria-hidden="true" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-text truncate">Demo User</p>
                  <p className="text-xs text-text-muted truncate">demo@codesentry.example</p>
                </div>
              </div>
              <DropdownMenuSeparator />
              <DropdownMenuItem asChild>
                <a href="/settings" className="flex w-full items-center gap-2">
                  <Settings className="h-4 w-4" aria-hidden="true" />
                  Settings
                </a>
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem className="text-error focus:text-error">
                <LogOut className="h-4 w-4 mr-2" aria-hidden="true" />
                Sign out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>
    </header>
  )
}