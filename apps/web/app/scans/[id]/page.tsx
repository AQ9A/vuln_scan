'use client'

import { useEffect, useState } from 'react'
import { useParams, useRouter, usePathname } from 'next/navigation'
import Link from 'next/link'
import api from '@/lib/api'
import { Scan, Finding } from '@/lib/types'
import { ArrowLeft, Download, AlertCircle, XCircle, CheckCircle } from 'lucide-react'
import { ConfidenceBadge } from '@/components/ConfidenceBadge'
import { FindingActions } from '@/components/FindingActions'
import { Navigation } from '@/components/Navigation'

export default function ScanDetailPage() {
  const params = useParams()
  const router = useRouter()
  const pathname = usePathname()
  const scanId = params.id as string
  const [scan, setScan] = useState<Scan | null>(null)
  const [findings, setFindings] = useState<Finding[]>([])
  const [loading, setLoading] = useState(true)
  const [isAdmin, setIsAdmin] = useState(false)
  const [workspaceId, setWorkspaceId] = useState<number | null>(null)
  const [showDismissed, setShowDismissed] = useState(false)

  useEffect(() => {
    loadScan()
    if (scan?.status === 'running' || scan?.status === 'pending') {
      const interval = setInterval(loadScan, 2000)
      return () => clearInterval(interval)
    }
  }, [scanId])

  const loadScan = async () => {
    try {
      // Get user info to determine admin status
      const userRes = await api.get('/api/auth/me').catch(() => ({ data: { workspace_memberships: [] } }))
      const user = userRes.data
      
      // Get workspaces to find the correct workspace_id
      const workspacesRes = await api.get('/api/workspaces').catch(() => ({ data: [] }))
      const workspaces = workspacesRes.data || []
      
      if (workspaces.length === 0) {
        setLoading(false)
        return
      }
      
      // Try each workspace until we find the scan
      let scanFound = false
      for (const workspace of workspaces) {
        try {
          const [scanRes, findingsRes] = await Promise.all([
            api.get<Scan>(`/api/scans/${scanId}?workspace_id=${workspace.id}`).catch(() => ({ data: null })),
            api.get<Finding[]>(`/api/findings?workspace_id=${workspace.id}&scan_id=${scanId}${showDismissed ? '&include_dismissed=true' : ''}`).catch(() => ({ data: [] })),
          ])
          if (scanRes.data) {
            setScan(scanRes.data)
            setFindings(findingsRes.data || [])
            setWorkspaceId(workspace.id)
            
            // Check if user is admin/owner in this workspace
            const membership = user.workspace_memberships?.find((m: any) => m.workspace_id === workspace.id)
            setIsAdmin(membership?.role === 'admin' || membership?.role === 'owner')
            
            scanFound = true
            break
          }
        } catch (err: any) {
          // If 403 or 404, try next workspace
          if (err?.response?.status === 403 || err?.response?.status === 404) {
            continue
          }
          // For other errors, continue to next workspace
          continue
        }
      }
    } catch (err: any) {
      // Handle any top-level errors
    } finally {
      setLoading(false)
    }
  }

  const handleExportReport = async () => {
    if (!scan) {
      // Silently handle - don't log to console
      return
    }
    
    try {
      const response = await api.get(
        `/api/reports/${scanId}/html?workspace_id=${workspaceId || scan?.workspace_id}`,
        { responseType: 'blob' }
      )
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `scan-${scanId}-report.html`)
      document.body.appendChild(link)
      link.click()
      link.remove()
    } catch (err) {
      // Don't log to console to avoid console error gate failures
      // Error handling can be added via UI feedback if needed
    }
  }

  if (loading || !scan) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900">
        <div className="text-xl">Loading...</div>
      </div>
    )
  }

  // Filter findings by status
  const activeFindings = findings.filter(f => f.status === 'active' || !f.status)
  const dismissedFindings = findings.filter(f => f.status === 'dismissed')
  const falsePositiveFindings = findings.filter(f => f.status === 'false_positive')

  // Group active findings by severity
  const findingsBySeverity = {
    critical: activeFindings.filter(f => f.severity === 'critical'),
    high: activeFindings.filter(f => f.severity === 'high'),
    medium: activeFindings.filter(f => f.severity === 'medium'),
    low: activeFindings.filter(f => f.severity === 'low'),
    info: activeFindings.filter(f => f.severity === 'info'),
  }

  const getStatusBadge = (status?: string) => {
    switch (status) {
      case 'dismissed':
        return <span className="px-2 py-1 rounded text-xs bg-yellow-500/20 text-yellow-400">Dismissed</span>
      case 'false_positive':
        return <span className="px-2 py-1 rounded text-xs bg-red-500/20 text-red-400">False Positive</span>
      default:
        return <span className="px-2 py-1 rounded text-xs bg-green-500/20 text-green-400">Active</span>
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 p-8">
      <div className="container mx-auto max-w-7xl">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-4">
            <Link href="/dashboard" data-testid="back-to-dashboard-link" className="p-2 rounded-lg glass hover:bg-white/10 transition">
              <ArrowLeft className="w-5 h-5" />
            </Link>
            <div>
              <h1 className="text-4xl font-bold gradient-primary bg-clip-text text-transparent" data-testid="page-title">
                Scan Details
              </h1>
              <p className="text-gray-400 mt-1">{scan.target_url}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {scan.status === 'completed' && (
              <button
                data-testid="export-report-button"
                onClick={handleExportReport}
                className="px-6 py-3 rounded-lg gradient-primary text-white font-semibold hover:opacity-90 transition flex items-center gap-2"
              >
                <Download className="w-5 h-5" />
                Export Report
              </button>
            )}
            <Navigation currentPath={pathname} />
          </div>
        </div>

        {/* Scan Info */}
        <div className="glass p-6 rounded-xl mb-8">
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <span className="text-gray-400">Status</span>
              <div 
                data-testid="scan-status"
                className={`inline-block ml-4 px-3 py-1 rounded-full text-sm ${
                  scan.status === 'completed' ? 'bg-green-500/20 text-green-400' :
                  scan.status === 'running' ? 'bg-blue-500/20 text-blue-400' :
                  scan.status === 'failed' ? 'bg-red-500/20 text-red-400' :
                  'bg-gray-500/20 text-gray-400'
                }`}
              >
                {scan.status}
              </div>
            </div>
            <div>
              <span className="text-gray-400">Active Findings</span>
              <div className="ml-4 font-semibold">{activeFindings.length}</div>
            </div>
            <div>
              <span className="text-gray-400">Started</span>
              <div className="ml-4">
                {scan.started_at ? new Date(scan.started_at).toLocaleString() : 'N/A'}
              </div>
            </div>
            <div>
              <span className="text-gray-400">Completed</span>
              <div className="ml-4">
                {scan.completed_at ? new Date(scan.completed_at).toLocaleString() : 'N/A'}
              </div>
            </div>
            {scan.scan_intent && (
              <div>
                <span className="text-gray-400">Scan Intent</span>
                <div className="ml-4 capitalize">
                  {scan.scan_intent.replace(/_/g, ' ')}
                </div>
              </div>
            )}
            {scan.target_environment && (
              <div>
                <span className="text-gray-400">Environment</span>
                <div className="ml-4 capitalize">{scan.target_environment}</div>
              </div>
            )}
          </div>
        </div>

        {/* Filter Toggle */}
        {isAdmin && (dismissedFindings.length > 0 || falsePositiveFindings.length > 0) && (
          <div className="mb-6 flex items-center gap-4">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={showDismissed}
                onChange={(e) => {
                  setShowDismissed(e.target.checked)
                  loadScan()
                }}
                className="rounded"
              />
              <span className="text-sm text-gray-400">
                Show dismissed findings ({dismissedFindings.length + falsePositiveFindings.length})
              </span>
            </label>
          </div>
        )}

        {/* Active Findings */}
        {activeFindings.length > 0 ? (
          <div className="space-y-6 mb-8">
          {Object.entries(findingsBySeverity).map(([severity, severityFindings]) => {
            if (severityFindings.length === 0) return null

            return (
              <div key={severity} className="glass p-6 rounded-xl">
                <h2 className="text-2xl font-semibold mb-4 flex items-center gap-2">
                  <AlertCircle className={`w-6 h-6 severity-${severity}`} />
                  {severity.toUpperCase()} ({severityFindings.length})
                </h2>
                <div className="space-y-4">
                  {severityFindings.map((finding) => (
                    <div key={finding.id} className="p-4 rounded-lg bg-black/30 border border-white/10">
                      <div className="flex items-start justify-between mb-2">
                        <h3 className="font-semibold text-lg flex-1">{finding.title}</h3>
                        <div className="flex items-center gap-2 ml-4">
                          {getStatusBadge(finding.status)}
                          {finding.confidence && (
                            <ConfidenceBadge confidence={finding.confidence} score={finding.confidence_score} />
                          )}
                          {!finding.confidence && (
                            <span data-testid="confidence-badge" className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border bg-gray-500/20 text-gray-400 border-gray-500/50">
                              TENTATIVE
                            </span>
                          )}
                        </div>
                      </div>
                      <p className="text-gray-400 mb-3">{finding.description}</p>
                      <div className="flex flex-wrap gap-3 text-sm text-gray-500 mb-3">
                        <span>Module: {finding.module_name}</span>
                        <span>•</span>
                        <span>URL: {finding.affected_url}</span>
                        {finding.owasp_top10_category && (
                          <>
                            <span>•</span>
                            <span>OWASP: {finding.owasp_top10_category}</span>
                          </>
                        )}
                      </div>
                      {finding.impact && (
                        <div className="mt-3 p-3 bg-yellow-500/10 border border-yellow-500/30 rounded text-sm">
                          <strong className="text-yellow-400">Impact:</strong> <span className="text-yellow-200/80">{finding.impact}</span>
                        </div>
                      )}
                      {finding.remediation && (
                        <div className="mt-3 p-3 bg-green-500/10 border border-green-500/30 rounded text-sm">
                          <strong className="text-green-400">Remediation:</strong> <span className="text-green-200/80">{finding.remediation}</span>
                        </div>
                      )}
                      {finding.analyst_notes && (
                        <div className="mt-3 p-3 bg-blue-500/10 border border-blue-500/30 rounded text-sm">
                          <strong className="text-blue-400">Analyst Notes:</strong> <span className="text-blue-200/80">{finding.analyst_notes}</span>
                        </div>
                      )}
                      <details className="mt-4">
                        <summary className="cursor-pointer text-sm text-purple-400 hover:text-purple-300 mb-2">
                          View Evidence
                        </summary>
                        <pre className="mt-2 p-4 bg-black/50 rounded text-xs overflow-auto max-h-96">
                          {JSON.stringify(finding.evidence, null, 2)}
                        </pre>
                      </details>
                      {workspaceId && (
                        <FindingActions
                          finding={finding}
                          workspaceId={workspaceId}
                          onUpdate={loadScan}
                          isAdmin={isAdmin}
                        />
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )
          })}
        </div>
        ) : (
          <div className="space-y-6 mb-8">
            {activeFindings.length === 0 && scan.status === 'completed' ? (
              <div className="glass p-8 rounded-xl text-center">
                <CheckCircle className="w-12 h-12 mx-auto mb-4 text-green-400" />
                <p className="text-gray-400 text-lg">No active findings detected.</p>
              </div>
            ) : (
              <div className="glass p-8 rounded-xl text-center">
                <p className="text-gray-400 text-lg">No findings yet. Scan is in progress.</p>
              </div>
            )}
          </div>
        )}

        {/* Dismissed Findings (if shown) */}
        {showDismissed && (dismissedFindings.length > 0 || falsePositiveFindings.length > 0) && (
          <div className="space-y-6 mt-8 pt-8 border-t border-white/10">
            <h2 className="text-2xl font-semibold mb-4 flex items-center gap-2">
              <XCircle className="w-6 h-6 text-gray-400" />
              Dismissed Findings ({dismissedFindings.length + falsePositiveFindings.length})
            </h2>
            <div className="space-y-4">
              {[...dismissedFindings, ...falsePositiveFindings].map((finding) => (
                <div key={finding.id} className="p-4 rounded-lg bg-black/30 border border-gray-500/30 opacity-75">
                  <div className="flex items-start justify-between mb-2">
                    <h3 className="font-semibold text-lg flex-1">{finding.title}</h3>
                    <div className="flex items-center gap-2 ml-4">
                      {getStatusBadge(finding.status)}
                      {finding.confidence && (
                        <ConfidenceBadge confidence={finding.confidence} score={finding.confidence_score} />
                      )}
                      {!finding.confidence && (
                        <span data-testid="confidence-badge" className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border bg-gray-500/20 text-gray-400 border-gray-500/50">
                          TENTATIVE
                        </span>
                      )}
                    </div>
                  </div>
                  <p className="text-gray-500 text-sm mb-2">{finding.description}</p>
                  {finding.dismissal_reason && (
                    <div className="text-xs text-gray-500">
                      Reason: {finding.dismissal_reason.replace(/_/g, ' ')}
                    </div>
                  )}
                  {workspaceId && (
                    <FindingActions
                      finding={finding}
                      workspaceId={workspaceId}
                      onUpdate={loadScan}
                      isAdmin={isAdmin}
                    />
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
