import { Link, useLocation } from 'react-router-dom'
import { Button } from './ui/button'
import { Workflow, MessageSquare, Package } from 'lucide-react'

interface LayoutProps {
  children: React.ReactNode
}

export default function Layout({ children }: LayoutProps) {
  const location = useLocation()

  return (
    <div className="min-h-screen bg-background">
      <nav className="border-b border-border bg-card">
        <div className="container mx-auto px-4 py-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-6">
              <Link to="/" className="text-xl font-bold text-foreground">
                DAGR Packs
              </Link>
              <div className="flex gap-2">
                <Link to="/dags">
                  <Button
                    variant={location.pathname.startsWith('/dags') ? 'default' : 'ghost'}
                    size="sm"
                    className="gap-2"
                  >
                    <Workflow className="size-4" />
                    DAGs
                  </Button>
                </Link>
                <Link to="/blocks">
                  <Button
                    variant={location.pathname.startsWith('/blocks') ? 'default' : 'ghost'}
                    size="sm"
                    className="gap-2"
                  >
                    <Package className="size-4" />
                    Blocks
                  </Button>
                </Link>
                <Link to="/chat">
                  <Button
                    variant={location.pathname === '/chat' ? 'default' : 'ghost'}
                    size="sm"
                    className="gap-2"
                  >
                    <MessageSquare className="size-4" />
                    Chat
                  </Button>
                </Link>
              </div>
            </div>
          </div>
        </div>
      </nav>
      <main className="container mx-auto px-4 py-8">
        {children}
      </main>
    </div>
  )
}

