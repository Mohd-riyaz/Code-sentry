import { Link } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Home, Search, ArrowLeft } from 'lucide-react'

export function NotFound() {
  return (
    <div className="flex min-h-[60vh] items-center justify-center">
      <div className="text-center space-y-6">
        <h1 className="text-9xl font-bold text-text-muted/20">404</h1>
        <div className="space-y-2">
          <h2 className="text-2xl font-bold text-text">Page Not Found</h2>
          <p className="text-text-muted max-w-md mx-auto">
            The page you're looking for doesn't exist or has been moved.
          </p>
        </div>
        <div className="flex items-center justify-center gap-4">
          <Button variant="outline" asChild>
            <Link to="/">
              <ArrowLeft className="h-4 w-4 mr-2" aria-hidden="true" />
              Go Home
            </Link>
          </Button>
          <Button asChild>
            <Link to="/repositories">
              <Search className="h-4 w-4 mr-2" aria-hidden="true" />
              Browse Repositories
            </Link>
          </Button>
        </div>
      </div>
    </div>
  )
}