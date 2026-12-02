import { Link, useLocation } from 'react-router-dom'
import { Button } from './ui/button'
import { Workflow, MessageSquare, Package } from 'lucide-react'

interface LayoutProps {
  children: React.ReactNode
}

export default function Layout({ children }: LayoutProps) {
  const location = useLocation()

  return (
    <div className="min-h-screen bg-background text-foreground selection:bg-primary/10">
      <header className="sticky top-0 z-50 w-full border-b border-border/40 bg-background/95 backdrop-blur supports-backdrop-filter:bg-background/60">
        <div className="container mx-auto px-4 h-14 flex items-center justify-between">
          <div className="flex items-center gap-8">
            <Link to="/" className="flex items-center gap-2 transition-opacity hover:opacity-80">
              <div className="size-8 rounded-lg bg-primary flex items-center justify-center text-primary-foreground">
                <Workflow className="size-5" />
              </div>
              <span className="font-bold tracking-tight text-lg">DAGR Packs</span>
            </Link>
            <nav className="hidden md:flex items-center gap-1">
              <Link to="/dags">
                <Button
                  variant={location.pathname.startsWith('/dags') || location.pathname === '/' ? 'secondary' : 'ghost'}
                  size="sm"
                  className="gap-2 px-4 h-9"
                >
                  <Workflow className="size-4 opacity-70" />
                  DAGs
                </Button>
              </Link>
              <Link to="/blocks">
                <Button
                  variant={location.pathname.startsWith('/blocks') ? 'secondary' : 'ghost'}
                  size="sm"
                  className="gap-2 px-4 h-9"
                >
                  <Package className="size-4 opacity-70" />
                  Blocks
                </Button>
              </Link>
              <Link to="/chat">
                <Button
                  variant={location.pathname === '/chat' ? 'secondary' : 'ghost'}
                  size="sm"
                  className="gap-2 px-4 h-9"
                >
                  <MessageSquare className="size-4 opacity-70" />
                  Chat
                </Button>
              </Link>
            </nav>
          </div>
          <div className="flex items-center gap-2">
             <Button variant="outline" size="sm" className="hidden sm:flex h-8 text-xs font-semibold">
                v0.1.0-alpha
             </Button>
          </div>
        </div>
      </header>
      <main className="container mx-auto px-4 py-10 md:py-16">
        <div className="animate-in fade-in duration-700">
           {children}
        </div>
      </main>
      <footer className="border-t py-12 bg-muted/20">
         <div className="container mx-auto px-4">
            <div className="flex flex-col md:flex-row justify-between items-center gap-8">
               <div className="flex flex-col gap-2">
                  <div className="flex items-center gap-2">
                     <Workflow className="size-5 text-primary" />
                     <span className="font-bold">DAGR Packs</span>
                  </div>
                  <p className="text-sm text-muted-foreground max-w-[300px]">
                     A sample website showcasing the power of Shadcn UI and streaming WebSocket pipelines.
                  </p>
               </div>
               <div className="flex gap-12 text-sm">
                  <div className="flex flex-col gap-3">
                     <span className="font-semibold">Library</span>
                     <Link to="/dags" className="text-muted-foreground hover:text-foreground transition-colors">DAGs</Link>
                     <Link to="/blocks" className="text-muted-foreground hover:text-foreground transition-colors">Blocks</Link>
                  </div>
                  <div className="flex flex-col gap-3">
                     <span className="font-semibold">Community</span>
                     <Link to="/chat" className="text-muted-foreground hover:text-foreground transition-colors">Chat</Link>
                     <a href="#" className="text-muted-foreground hover:text-foreground transition-colors">GitHub</a>
                  </div>
               </div>
            </div>
            <div className="mt-12 pt-8 border-t flex justify-between items-center text-xs text-muted-foreground">
               <p>© 2026 DAGR Packs. Built with Shadcn.</p>
               <div className="flex gap-4">
                  <a href="#" className="hover:underline">Privacy</a>
                  <a href="#" className="hover:underline">Terms</a>
               </div>
            </div>
         </div>
      </footer>
    </div>
  )
}

