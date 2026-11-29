import { Outlet } from 'react-router-dom'
import { Sidebar } from './Sidebar'
import { TopBar } from './TopBar'
import { DemoBanner } from '@/components/common/DemoBanner'

export function MainLayout() {
  return (
    <div className="min-h-screen bg-bg">
      <Sidebar />
      <div className="ml-64 min-h-screen flex flex-col">
        <TopBar />
        <main className="flex-1 p-4 md:p-6 lg:p-8">
          <div className="max-w-7xl mx-auto w-full">
            <DemoBanner />
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}