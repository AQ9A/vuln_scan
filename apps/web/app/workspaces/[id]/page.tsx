'use client'

import { useEffect, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import Link from 'next/link'
import api from '@/lib/api'
import { Workspace, Scope } from '@/lib/types'
import { ArrowLeft, Plus, Shield, X } from 'lucide-react'

export default function WorkspaceDetailPage() {
  const params = useParams()
  const router = useRouter()
  const workspaceId = params.id as string
  const [workspace, setWorkspace] = useState<Workspace | null>(null)
  const [scopes, setScopes] = useState<Scope[]>([])
  const [loading, setLoading] = useState(true)
  const [showAddScopeModal, setShowAddScopeModal] = useState(false)
  const [newScopeDomain, setNewScopeDomain] = useState('')
  const [newScopeCidr, setNewScopeCidr] = useState('')
  const [adding, setAdding] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    loadWorkspace()
  }, [workspaceId])

  const loadWorkspace = async () => {
    try {
      const workspacesRes = await api.get<Workspace[]>('/api/workspaces').catch(() => ({ data: [] }))
      const ws = workspacesRes.data?.find(w => w.id === parseInt(workspaceId))
      if (ws) {
        setWorkspace(ws)
        // Load scopes
        try {
          const scopesRes = await api.get<Scope[]>(`/api/workspaces/${workspaceId}/scopes`).catch(() => ({ data: [] }))
          setScopes(scopesRes.data || [])
        } catch (err) {
          // Scopes might not be available
          setScopes([])
        }
      }
    } catch (err: any) {
      if (err?.response?.status === 401) {
        router.push('/login')
      } else {
        setError('Failed to load workspace')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleAddScope = async () => {
    if (!newScopeDomain.trim()) {
      setError('Domain pattern is required')
      return
    }

    setAdding(true)
    setError('')

    try {
      const res = await api.post<Scope>(`/api/workspaces/${workspaceId}/scopes`, {
        domain_pattern: newScopeDomain,
        cidr: newScopeCidr || null
      })
      setScopes([...scopes, res.data])
      setShowAddScopeModal(false)
      setNewScopeDomain('')
      setNewScopeCidr('')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to add scope rule')
    } finally {
      setAdding(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
        <div className="text-white">Loading workspace...</div>
      </div>
    )
  }

  if (!workspace) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
        <div className="text-white">Workspace not found</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 p-8">
      <div className="max-w-4xl mx-auto">
        <Link
          href="/workspaces"
          className="inline-flex items-center gap-2 text-gray-400 hover:text-white mb-6"
        >
          <ArrowLeft className="w-5 h-5" />
          Back to Workspaces
        </Link>

        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-4xl font-bold text-white mb-2">{workspace.name}</h1>
            {workspace.description && (
              <p className="text-gray-400">{workspace.description}</p>
            )}
          </div>
          <button
            onClick={() => setShowAddScopeModal(true)}
            className="px-4 py-2 rounded-lg gradient-primary text-white hover:opacity-90 transition flex items-center gap-2"
          >
            <Plus className="w-5 h-5" />
            Add Scope Rule
          </button>
        </div>

        {error && (
          <div className="bg-red-500/20 border border-red-500/50 text-red-400 p-4 rounded-lg mb-6">
            {error}
          </div>
        )}

        <div className="glass p-6 rounded-xl">
          <h2 className="text-2xl font-semibold mb-4 flex items-center gap-2">
            <Shield className="w-6 h-6 text-purple-400" />
            Scope Rules
          </h2>

          {scopes.length === 0 ? (
            <p className="text-gray-400">No scope rules defined. Add one to get started.</p>
          ) : (
            <div className="space-y-3">
              {scopes.map((scope) => (
                <div
                  key={scope.id}
                  className="p-4 rounded-lg bg-black/30 border border-white/10 flex justify-between items-center"
                >
                  <div>
                    <div className="font-semibold text-white">{scope.domain_pattern}</div>
                    {scope.cidr && (
                      <div className="text-sm text-gray-400">CIDR: {scope.cidr}</div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Add Scope Modal */}
        {showAddScopeModal && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="glass p-6 rounded-xl max-w-md w-full">
              <h2 className="text-2xl font-semibold mb-4">Add Scope Rule</h2>
              {error && (
                <div className="bg-red-500/20 border border-red-500/50 text-red-400 p-3 rounded-lg mb-4 text-sm">
                  {error}
                </div>
              )}
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Domain Pattern *</label>
                  <input
                    type="text"
                    name="domain"
                    value={newScopeDomain}
                    onChange={(e) => setNewScopeDomain(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-black/50 border border-white/10 focus:border-purple-500 focus:outline-none"
                    placeholder="*.localtest.me"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">CIDR (Optional)</label>
                  <input
                    type="text"
                    name="cidr"
                    value={newScopeCidr}
                    onChange={(e) => setNewScopeCidr(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-black/50 border border-white/10 focus:border-purple-500 focus:outline-none"
                    placeholder="192.168.1.0/24"
                  />
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => {
                      setShowAddScopeModal(false)
                      setNewScopeDomain('')
                      setNewScopeCidr('')
                      setError('')
                    }}
                    className="px-4 py-2 rounded-lg glass hover:bg-white/10 transition flex-1"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleAddScope}
                    disabled={adding}
                    type="submit"
                    className="px-4 py-2 rounded-lg gradient-primary text-white hover:opacity-90 transition disabled:opacity-50 flex-1"
                  >
                    {adding ? 'Adding...' : 'Add'}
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

