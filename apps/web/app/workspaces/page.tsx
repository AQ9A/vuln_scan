'use client'

import { useEffect, useState } from 'react'
import { useRouter, usePathname } from 'next/navigation'
import Link from 'next/link'
import api from '@/lib/api'
import { Workspace, Scope } from '@/lib/types'
import { Plus, Settings, Shield } from 'lucide-react'
import { Navigation } from '@/components/Navigation'

export default function WorkspacesPage() {
  const router = useRouter()
  const pathname = usePathname()
  const [workspaces, setWorkspaces] = useState<Workspace[]>([])
  const [loading, setLoading] = useState(true)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [newWorkspaceName, setNewWorkspaceName] = useState('')
  const [newWorkspaceDescription, setNewWorkspaceDescription] = useState('')
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    loadWorkspaces()
  }, [])

  const loadWorkspaces = async () => {
    try {
      const res = await api.get<Workspace[]>('/api/workspaces').catch(() => ({ data: [] }))
      setWorkspaces(res.data || [])
    } catch (err: any) {
      if (err?.response?.status === 401) {
        router.push('/login')
      } else {
        setError('Failed to load workspaces')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleCreateWorkspace = async () => {
    if (!newWorkspaceName.trim()) {
      setError('Workspace name is required')
      return
    }

    setCreating(true)
    setError('')

    try {
      const res = await api.post<Workspace>('/api/workspaces', {
        name: newWorkspaceName,
        description: newWorkspaceDescription || null
      })
      setWorkspaces([...workspaces, res.data])
      setShowCreateModal(false)
      setNewWorkspaceName('')
      setNewWorkspaceDescription('')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create workspace')
    } finally {
      setCreating(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
        <div className="text-white">Loading workspaces...</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 p-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-4xl font-bold text-white" data-testid="page-title">Workspaces</h1>
          <div className="flex items-center gap-4">
            <Navigation currentPath={pathname} />
            <button
              onClick={() => setShowCreateModal(true)}
              data-testid="create-workspace-button"
              className="px-4 py-2 rounded-lg gradient-primary text-white hover:opacity-90 transition flex items-center gap-2"
            >
              <Plus className="w-5 h-5" />
              Create Workspace
            </button>
          </div>
        </div>

        {/* Always show Create Workspace button even when workspaces exist */}
        {workspaces.length > 0 && (
          <div className="mb-6">
            <button
              onClick={() => setShowCreateModal(true)}
              data-testid="create-workspace-button"
              className="px-4 py-2 rounded-lg gradient-primary text-white hover:opacity-90 transition flex items-center gap-2"
            >
              <Plus className="w-5 h-5" />
              Create Workspace
            </button>
          </div>
        )}

        {error && (
          <div className="bg-red-500/20 border border-red-500/50 text-red-400 p-4 rounded-lg mb-6">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6" data-testid="workspaces-grid">
          {workspaces.map((workspace) => (
            <Link
              key={workspace.id}
              href={`/workspaces/${workspace.id}`}
              data-testid={`workspace-card-${workspace.id}`}
              className="glass p-6 rounded-xl hover:bg-white/10 transition"
            >
              <div className="flex items-center gap-3 mb-3">
                <Shield className="w-6 h-6 text-purple-400" />
                <h3 className="text-xl font-semibold text-white">{workspace.name}</h3>
              </div>
              {workspace.description && (
                <p className="text-gray-400 text-sm mb-4">{workspace.description}</p>
              )}
              <div className="flex items-center gap-4 text-sm text-gray-400">
                <span>{workspace.scopes?.length || 0} scope rules</span>
              </div>
            </Link>
          ))}
        </div>

        {workspaces.length === 0 && (
          <div className="text-center py-16">
            <p className="text-gray-400 mb-4">No workspaces yet. Create your first workspace to get started.</p>
            <button
              onClick={() => setShowCreateModal(true)}
              data-testid="create-workspace-button"
              className="px-6 py-3 rounded-lg gradient-primary text-white hover:opacity-90 transition"
            >
              Create Workspace
            </button>
          </div>
        )}

        {/* Create Workspace Modal */}
        {showCreateModal && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="glass p-6 rounded-xl max-w-md w-full">
              <h2 className="text-2xl font-semibold mb-4">Create Workspace</h2>
              {error && (
                <div className="bg-red-500/20 border border-red-500/50 text-red-400 p-3 rounded-lg mb-4 text-sm">
                  {error}
                </div>
              )}
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Name *</label>
                  <input
                    type="text"
                    name="name"
                    value={newWorkspaceName}
                    onChange={(e) => setNewWorkspaceName(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-black/50 border border-white/10 focus:border-purple-500 focus:outline-none"
                    placeholder="My Workspace"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">Description</label>
                  <textarea
                    name="description"
                    value={newWorkspaceDescription}
                    onChange={(e) => setNewWorkspaceDescription(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-black/50 border border-white/10 focus:border-purple-500 focus:outline-none resize-none"
                    rows={3}
                    placeholder="Optional description"
                  />
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => {
                      setShowCreateModal(false)
                      setNewWorkspaceName('')
                      setNewWorkspaceDescription('')
                      setError('')
                    }}
                    className="px-4 py-2 rounded-lg glass hover:bg-white/10 transition flex-1"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleCreateWorkspace}
                    disabled={creating}
                    type="submit"
                    className="px-4 py-2 rounded-lg gradient-primary text-white hover:opacity-90 transition disabled:opacity-50 flex-1"
                  >
                    {creating ? 'Creating...' : 'Create'}
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

