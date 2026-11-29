'use client'

import { NavLink, useLocation } from 'react-router-dom'
import {
  LayoutDashboard,
  GitBranch,
  FileText,
  Search,
  History,
  Settings,
  HelpCircle,
} from 'lucide-react'
import { cn } from '@/lib/utils'

const navigation = [
  { name: 'Dashboard', href: '/', icon: LayoutDashboard },
  { name: 'Repositories', href: '/repositories', icon: GitBranch },
  { name: 'Reviews', href: '/reviews', icon: FileText },
  { name: 'Findings', href: '/findings', icon: Search },
  { name: 'History', href: '/history', icon: History },
  { name: 'Settings', href: '/settings', icon: Settings },
]

export function Sidebar() {
  const location = useLocation()

  return (
    <aside
      className="fixed left-0 top-0 z-40 h-full w-64 border-r border-border bg-bg-elevated flex flex-col transition-all duration-200"
      aria-label="Main navigation"
    >
      <div className="flex h-16 items-center justify-between px-4 border-b border-border">
        <NavLink to="/" className="flex items-center gap-2 font-semibold text-lg text-text">
          <span className="relative flex h-8 w-8 items-center justify-center rounded-lg bg-accent">
            <GitBranch className="h-5 w-5 text-white" aria-hidden="true" />
          </span>
          <span>CodeSentry</span>
        </NavLink>
      </div>

      <nav className="flex-1 overflow-y-auto p-3 space-y-1" role="navigation" aria-label="Main">
        <ul className="space-y-1" role="list">
          {navigation.map((item) => {
            const isActive = location.pathname === item.href ||
              (item.href !== '/' && location.pathname.startsWith(item.href))
            return (
              <li key={item.name}>
                <NavLink
                  to={item.href}
                  className={cn(
                    'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-accent-bg text-accent'
                      : 'text-text-muted hover:bg-bg-hover hover:text-text'
                  )}
                  aria-current={isActive ? 'page' : undefined}
                >
                  <item.icon className="h-5 w-5 shrink-0" aria-hidden="true" />
                  {item.name}
                </NavLink>
              </li>
            )
          })}
        </ul>
      </nav>

      <div className="border-t border-border p-3">
        <NavLink
          to="/help"
          className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-text-muted hover:bg-bg-hover hover:text-text transition-colors"
        >
          <HelpCircle className="h-5 w-5 shrink-0" aria-hidden="true" />
          Help & Docs
        </NavLink>
      </div>
    </aside>
  )
}