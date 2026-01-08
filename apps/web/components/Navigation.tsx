'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { LayoutDashboard, FolderKanban, BarChart3, Scan, FileText, LogOut } from 'lucide-react'

interface NavigationProps {
  currentPath?: string
}

export function Navigation({ currentPath }: NavigationProps) {
  const router = useRouter()

  const handleLogout = () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    router.replace('/login')
  }

  return (
    <nav className="flex items-center gap-4" data-testid="global-navigation">
      <Link
        href="/dashboard"
        data-testid="nav-dashboard-link"
        className={`px-4 py-2 rounded-lg glass hover:bg-white/10 transition flex items-center gap-2 ${
          currentPath === '/dashboard' ? 'bg-white/10' : ''
        }`}
      >
        <LayoutDashboard className="w-4 h-4" />
        <span>Dashboard</span>
      </Link>
      <Link
        href="/workspaces"
        data-testid="nav-workspaces-link"
        className={`px-4 py-2 rounded-lg glass hover:bg-white/10 transition flex items-center gap-2 ${
          currentPath === '/workspaces' ? 'bg-white/10' : ''
        }`}
      >
        <FolderKanban className="w-4 h-4" />
        <span>Workspaces</span>
      </Link>
      <Link
        href="/metrics"
        data-testid="nav-metrics-link"
        className={`px-4 py-2 rounded-lg glass hover:bg-white/10 transition flex items-center gap-2 ${
          currentPath === '/metrics' ? 'bg-white/10' : ''
        }`}
      >
        <BarChart3 className="w-4 h-4" />
        <span>Metrics</span>
      </Link>
      <Link
        href="/scans/new"
        data-testid="nav-new-scan-link"
        className="px-4 py-2 rounded-lg gradient-primary text-white hover:opacity-90 transition flex items-center gap-2"
      >
        <Scan className="w-4 h-4" />
        <span>New Scan</span>
      </Link>
      <button
        onClick={handleLogout}
        data-testid="nav-logout-button"
        className="px-4 py-2 rounded-lg bg-gray-700/50 hover:bg-gray-700 text-white transition flex items-center gap-2"
      >
        <LogOut className="w-4 h-4" />
        <span>Logout</span>
      </button>
    </nav>
  )
}
