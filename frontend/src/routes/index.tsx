import { createBrowserRouter } from 'react-router-dom'
import { MainLayout } from '@/layouts/MainLayout'
import { Dashboard } from '@/pages/Dashboard'
import { Repositories } from '@/pages/Repositories'
import { RepositoryDetail } from '@/pages/RepositoryDetail'
import { PullRequestDetail } from '@/pages/PullRequestDetail'
import { ReviewDetail } from '@/pages/ReviewDetail'
import { FindingDetail } from '@/pages/FindingDetail'
import { PatchReview } from '@/pages/PatchReview'
import { ValidationResults } from '@/pages/ValidationResults'
import { History } from '@/pages/History'
import { Settings } from '@/pages/Settings'
import { NotFound } from '@/pages/NotFound'
import { Help } from '@/pages/Help'
import { LandingPage } from '@/pages/LandingPage'
export const router = createBrowserRouter([
  {
    path: '/',
    element: <LandingPage />,
  },
  {
    path: '/',
    element: <MainLayout />,
    children: [
      { path: 'dashboard', element: <Dashboard /> },
      { path: 'repositories', element: <Repositories /> },
      { path: 'repositories/:repoId', element: <RepositoryDetail /> },
      { path: 'repositories/:repoId/pull-requests/:prId', element: <PullRequestDetail /> },
      { path: 'reviews/:reviewId', element: <ReviewDetail /> },
      { path: 'findings/:findingId', element: <FindingDetail /> },
      { path: 'patches/:patchId', element: <PatchReview /> },
      { path: 'validations/:validationId', element: <ValidationResults /> },
      { path: 'history', element: <History /> },
      { path: 'settings', element: <Settings /> },
      { path: 'help', element: <Help /> },
      { path: '*', element: <NotFound /> },
    ],
  },
])