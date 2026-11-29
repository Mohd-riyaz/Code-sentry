# CodeSentry Frontend

AI-assisted code review and repair platform frontend built with React, TypeScript, Vite, and Tailwind CSS.

## Features

- **Dashboard** - Overview of recent review runs, pending patches, and check outcomes
- **Repository & PR Selection** - Browse mock repositories and pull requests with full details
- **Review Details** - View findings with severity, source (static analysis vs AI), filtering, and search
- **Finding Details** - Source context, AI explanations, evidence, and patch request actions
- **Patch Review** - Side-by-side diff viewer with accept/reject actions and validation
- **Validation Results** - Individual check statuses (passed, failed, skipped, timed out, not configured, unavailable)
- **Review History** - Previous review runs with filtering and search
- **Settings** - Theme toggle, demo mode, notifications, and integration placeholders
- **Demo Mode** - Clearly labeled simulated data throughout

## Tech Stack

- **React 19** + **TypeScript 7** + **Vite 8**
- **React Router 7** for routing
- **TanStack Query 5** for data fetching and mutations
- **Tailwind CSS 4** with custom design tokens
- **Radix UI** primitives for accessible components
- **lucide-react** for icons
- **react-diff-viewer-continued** for unified diffs
- **Vitest** + **React Testing Library** for testing
- **oxlint** for linting

## Project Structure

```
frontend/
├── public/                 # Static assets
├── src/
│   ├── api/                # Service interfaces and mock implementations
│   │   ├── client.ts       # API client with React Query keys
│   │   ├── mock-data.ts    # Realistic mock data
│   │   ├── mock-services.ts # Mock service implementations with latency
│   │   └── services.ts     # Service interfaces (FastAPI-ready)
│   ├── components/
│   │   ├── ui/             # Reusable UI primitives (Button, Card, Dialog, etc.)
│   │   └── common/         # Shared components (DemoBanner)
│   ├── features/           # Feature-based organization (empty - pages used instead)
│   ├── layouts/            # Layout components (Sidebar, TopBar, MainLayout)
│   ├── lib/                # Utilities (theme, cn, formatters)
│   ├── pages/              # Page components
│   ├── routes/             # React Router configuration
│   ├── types/              # TypeScript domain types
│   ├── App.tsx             # App entry with providers
│   ├── main.tsx            # React entry point
│   └── index.css           # Global styles + Tailwind theme
├── tests/                  # Vitest tests
├── index.html
├── package.json
├── tsconfig.json
├── tsconfig.app.json
├── tsconfig.node.json
├── vite.config.ts
└── README.md
```

## Commands

```bash
# Install dependencies
npm install

# Development server
npm run dev

# Production build
npm run build

# Preview production build
npm run preview

# Linting
npm run lint

# Run tests
npm run test

# Run tests in watch mode
npm run test:watch
```

## Mock Data & Backend Integration

### What's Mocked

All data is synthetic and clearly labeled as **Demo Mode**:

- **Repositories** - 4 mock repositories (codesentry-core, payment-service, user-dashboard, api-gateway)
- **Pull Requests** - 5 PRs with titles, descriptions, branches, SHAs, authors
- **Review Runs** - 7 review runs with statuses, findings counts, patch decisions
- **Findings** - 16 findings mixing static analysis (ESLint, TypeScript, SonarJS) and AI suggestions
- **Patches** - 7 patches with unified diffs, statuses (pending/accepted/rejected/validated)
- **Checks** - 7 check types (TypeScript, ESLint, Unit Tests, Integration Tests, Security, Build, Bundle Size)
- **Validation Runs** - 4 validation runs with realistic check outcomes
- **Audit Events** - 5 audit trail events
- **GitHub Write Preview** - Placeholder for future commit/branch/PR creation

### Service Interfaces

The `src/api/services.ts` defines interfaces that both the mock implementation and a future FastAPI client must satisfy:

- `RepositoriesService` - List/get repositories
- `PullRequestsService` - List/get PRs per repository
- `ReviewsService` - List/get review runs, start/cancel reviews
- `FindingsService` - List/get findings, filter by severity/source/status
- `PatchesService` - List/get patches, request/accept/reject patches
- `ChecksService` - List checks, run/get validation, list check runs
- `AuditService` - List audit events
- `GitHubWriteService` - Preview/approve/execute GitHub writes
- `UserService` - Preferences and session state

### Connecting a Real Backend

1. Create a new implementation of the service interfaces in `src/api/real-services.ts`
2. Implement HTTP calls to your FastAPI backend
3. Replace the mock services in `src/api/client.ts`:

```typescript
import { realServices } from './real-services'
setServices(realServices)
```

4. Update environment variables for API base URL
5. Remove demo mode banners by setting `demoMode: false` in preferences

## Design System

### Theme

- **Dark mode** by default with CSS custom properties
- **Light mode** and **System** preference support
- Theme tokens in `src/index.css` under `@theme`

### Color Palette

| Purpose | Dark | Light |
|---------|------|-------|
| Background | `#0d0e13` | `#ffffff` |
| Elevated | `#14151d` | `#f8f9fa` |
| Border | `#2a2d3a` | `#e5e7eb` |
| Text | `#e4e4e7` | `#18181b` |
| Accent | `#8b5cf6` | `#7c3aed` |
| Success | `#22c55e` | `#16a34a` |
| Warning | `#f59e0b` | `#d97706` |
| Error | `#ef4444` | `#dc2626` |
| Info | `#3b82f6` | `#2563eb` |

### Components

All UI primitives in `src/components/ui/` follow shadcn/ui patterns:
- Consistent `cn()` utility for class merging
- `class-variance-authority` for variant props
- Radix UI for accessibility
- Full dark mode support

## Accessibility

- Semantic HTML and ARIA attributes
- Keyboard navigation throughout
- Visible focus states
- Color-independent status indicators (icons + text)
- Screen reader friendly labels

## Testing

```bash
# Run all tests
npm run test

# Run with coverage
npm run test -- --coverage

# Watch mode
npm run test:watch
```

Test files in `tests/` cover:
- Navigation workflows
- AI vs static analysis finding distinction
- Patch accept/reject without GitHub writes
- Validation result display (failed/unconfigured/unavailable)
- Demo mode labeling

## License

MIT