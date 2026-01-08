'use client'

import { useEffect, useState } from 'react'
import { useRouter, usePathname } from 'next/navigation'
import Link from 'next/link'
import api from '@/lib/api'
import { Workspace, Scan } from '@/lib/types'
import { Plus, Activity, Shield, AlertTriangle } from 'lucide-react'
import { Navigation } from '@/components/Navigation'

export default function DashboardPage() {
  const router = useRouter()
  const pathname = usePathname()
  const [workspaces, setWorkspaces] = useState<Workspace[]>([])
  const [scans, setScans] = useState<Scan[]>([])
  const [loading, setLoading] = useState(true)
  const [isAuthenticated, setIsAuthenticated] = useState<boolean | null>(null)

  const loadData = async () => {
    try {
      const workspacesRes = await api.get<Workspace[]>('/api/workspaces').catch((err: any) => {
        if (err?.response?.status === 401) {
          router.push('/login')
          throw err
        }
        return { data: [] }
      })
      setWorkspaces(workspacesRes.data || [])
      
      // Use first workspace if available
      if (workspacesRes.data && workspacesRes.data.length > 0) {
        const firstWorkspaceId = workspacesRes.data[0].id
        try {
          const scansRes = await api.get<Scan[]>(`/api/scans?workspace_id=${firstWorkspaceId}&limit=10`).catch(() => ({ data: [] }))
          setScans(scansRes.data || [])
        } catch (scanErr: any) {
          // If scans fail (403 or 404), just show empty list - don't redirect
          if (scanErr?.response?.status === 401) {
            router.push('/login')
            return
          }
          setScans([])
        }
      } else {
        setScans([])
      }
    } catch (err: any) {
      // Only redirect to login if it's an auth error (401)
      if (err?.response?.status === 401) {
        router.push('/login')
      }
      // For other errors (like 403), just show empty state
      setWorkspaces([])
      setScans([])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    // Auth guard: check for token immediately on mount
    const accessToken = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null
    if (!accessToken) {
      setIsAuthenticated(false)
      router.replace('/login')
      return
    }
    setIsAuthenticated(true)
    loadData()
  }, [router])

  // Don't render anything if not authenticated
  if (isAuthenticated === false) {
    return null
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-xl">Loading...</div>
      </div>
    )
  }

  const activeScans = scans.filter(s => s.status === 'running' || s.status === 'pending').length
  const completedScans = scans.filter(s => s.status === 'completed').length
  const totalFindings = scans.reduce((sum, s) => sum + (s.findings_count || 0), 0)

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 p-8">
      <div className="container mx-auto max-w-7xl">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-4xl font-bold gradient-primary bg-clip-text text-transparent" data-testid="page-title">
            Dashboard
          </h1>
          <Navigation currentPath={pathname} />
        </div>

        {/* Stats */}
        <div className="grid md:grid-cols-3 gap-6 mb-8">
          <div className="glass p-6 rounded-xl" data-testid="active-scans-card">
            <div className="flex items-center justify-between mb-2">
              <span className="text-gray-400">Active Scans</span>
              <Activity className="w-5 h-5 text-purple-400" />
            </div>
            <div className="text-3xl font-bold" data-testid="active-scans-count">{activeScans}</div>
          </div>
          <div className="glass p-6 rounded-xl" data-testid="completed-scans-card">
            <div className="flex items-center justify-between mb-2">
              <span className="text-gray-400">Completed Scans</span>
              <Shield className="w-5 h-5 text-green-400" />
            </div>
            <div className="text-3xl font-bold" data-testid="completed-scans-count">{completedScans}</div>
          </div>
          <div className="glass p-6 rounded-xl" data-testid="total-findings-card">
            <div className="flex items-center justify-between mb-2">
              <span className="text-gray-400">Total Findings</span>
              <AlertTriangle className="w-5 h-5 text-yellow-400" />
            </div>
            <div className="text-3xl font-bold" data-testid="total-findings-count">{totalFindings}</div>
          </div>
        </div>

        {/* Recent Scans */}
        <div className="glass p-6 rounded-xl" data-testid="recent-scans-section">
          <h2 className="text-2xl font-semibold mb-4">Recent Scans</h2>
          {scans.length === 0 ? (
            <p className="text-gray-400" data-testid="no-scans-message">No scans yet. Create your first scan to get started.</p>
          ) : (
            <div className="space-y-4" data-testid="scans-list">
              {scans.map((scan) => (
                <Link
                  key={scan.id}
                  href={`/scans/${scan.id}`}
                  data-testid={`scan-link-${scan.id}`}
                  className="block p-4 rounded-lg bg-black/30 hover:bg-black/50 transition"
                >
                  <div className="flex justify-between items-center">
                    <div>
                      <div className="font-semibold">{scan.target_url}</div>
                      <div className="text-sm text-gray-400">
                        {new Date(scan.created_at).toLocaleString()}
                      </div>
                    </div>
                    <div className="flex items-center gap-4">
                      <span className={`px-3 py-1 rounded-full text-sm ${
                        scan.status === 'completed' ? 'bg-green-500/20 text-green-400' :
                        scan.status === 'running' ? 'bg-blue-500/20 text-blue-400' :
                        scan.status === 'failed' ? 'bg-red-500/20 text-red-400' :
                        'bg-gray-500/20 text-gray-400'
                      }`}>
                        {scan.status}
                      </span>
                      {scan.findings_count !== undefined && (
                        <span className="text-sm text-gray-400">
                          {scan.findings_count} findings
                        </span>
                      )}
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

