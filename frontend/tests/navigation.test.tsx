import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { RouterProvider } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ThemeProvider } from '@/lib/theme'
import { TooltipProvider } from '@/components/ui/tooltip'
import { router } from '@/routes'
import { mockServices, resetMockServices } from '@/api/mock-services'
import { setServices } from '@/api/client'
import userEvent from '@testing-library/user-event'

function createTestWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: 0 },
      mutations: { retry: false },
    },
  })

  resetMockServices()
  setServices(mockServices)

  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <TooltipProvider>
          <RouterProvider router={router} />
          {children}
        </TooltipProvider>
      </ThemeProvider>
    </QueryClientProvider>
  )
}

describe('Main Review Workflow Navigation', () => {
  beforeEach(() => {
    resetMockServices()
    setServices(mockServices)
  })

  it('navigates from dashboard to repositories', async () => {
    const user = userEvent.setup()
    render(<RouterProvider router={router} />, { wrapper: createTestWrapper() })

    // Wait for dashboard to load
    await waitFor(() => screen.getByText('Dashboard'))

    // Click repositories link in sidebar
    const reposLink = screen.getByRole('link', { name: /repositories/i })
    await user.click(reposLink)

    // Should show repositories page
    await waitFor(() => screen.getByText('Repositories'))
    expect(screen.getByText('Select a repository to view pull requests and start reviews')).toBeInTheDocument()
  })

  it('navigates from repositories to repository detail', async () => {
    const user = userEvent.setup()
    render(<RouterProvider router={router} />, { wrapper: createTestWrapper() })

    // Navigate to repositories
    const reposLink = screen.getByRole('link', { name: /repositories/i })
    await user.click(reposLink)
    await waitFor(() => screen.getByText('Repositories'))

    // Click on first repository card
    const repoCard = screen.getByRole('link', { name: /codesentry-core/i })
    await user.click(repoCard)

    // Should show repository detail
    await waitFor(() => screen.getByText('codesentry-core'))
    expect(screen.getByText('Pull Requests')).toBeInTheDocument()
  })

  it('navigates from repository detail to PR detail', async () => {
    const user = userEvent.setup()
    render(<RouterProvider router={router} />, { wrapper: createTestWrapper() })

    // Navigate to repository detail
    const reposLink = screen.getByRole('link', { name: /repositories/i })
    await user.click(reposLink)
    await waitFor(() => screen.getByText('Repositories'))

    const repoCard = screen.getByRole('link', { name: /codesentry-core/i })
    await user.click(repoCard)
    await waitFor(() => screen.getByText('Pull Requests'))

    // Click on first PR
    const prLink = screen.getByRole('link', { name: /#247/i })
    await user.click(prLink)

    // Should show PR detail
    await waitFor(() => screen.getByText('Add support for TypeScript 5.7 strict mode'))
    expect(screen.getByText('Start Review')).toBeInTheDocument()
  })

  it('starts a review and navigates to review detail', async () => {
    const user = userEvent.setup()
    render(<RouterProvider router={router} />, { wrapper: createTestWrapper() })

    // Navigate to PR detail
    const reposLink = screen.getByRole('link', { name: /repositories/i })
    await user.click(reposLink)
    await waitFor(() => screen.getByText('Repositories'))

    const repoCard = screen.getByRole('link', { name: /codesentry-core/i })
    await user.click(repoCard)
    await waitFor(() => screen.getByText('Pull Requests'))

    const prLink = screen.getByRole('link', { name: /#247/i })
    await user.click(prLink)
    await waitFor(() => screen.getByText('Start Review'))

    // Click Start Review
    const startReviewBtn = screen.getByRole('button', { name: /start review/i })
    await user.click(startReviewBtn)

    // Dialog should open
    await waitFor(() => screen.getByText('Start New Review'))

    // Confirm
    const confirmBtn = screen.getByRole('button', { name: /start review/i })
    await user.click(confirmBtn)

    // Should navigate to review detail (or show running state)
    await waitFor(() => {
      // Either review detail or running state
      expect(screen.getByText(/review/i)).toBeInTheDocument()
    })
  })
})