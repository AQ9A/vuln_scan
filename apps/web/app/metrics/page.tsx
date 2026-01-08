'use client'

import { useEffect, useState } from 'react'
import { useRouter, usePathname } from 'next/navigation'
import api from '@/lib/api'
import { Workspace } from '@/lib/types'
import { Activity, Shield, AlertTriangle, CheckCircle, XCircle, TrendingUp } from 'lucide-react'
import { Navigation } from '@/components/Navigation'

interface MetricsData {
  scan_metrics: {
    total_scans: number
    completed_scans: number
    failed_scans: number
    reliability_score: number
    average_duration_minutes: number
  }
  finding_metrics: {
    total_findings: number
    active_findings: number
    dismissed_findings: number
    false_positive_findings: number
    false_positive_rate: number
    evidence_completeness_ratio: number
  }
  confidence_distribution: {
    confirmed: number
    firm: number
    tentative: number
  }
  enterprise_readiness: {
    scan_reliability: string
    false_positive_rate: string
    evidence_completeness: string
  }
}

export default function MetricsPage() {
  const router = useRouter()
  const pathname = usePathname()
  const [workspaces, setWorkspaces] = useState<Workspace[]>([])
  const [metrics, setMetrics] = useState<MetricsData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      const workspacesRes = await api.get<Workspace[]>('/api/workspaces').catch(() => ({ data: [] }))
      setWorkspaces(workspacesRes.data || [])
      
      // Use first workspace if available
      if (workspacesRes.data && workspacesRes.data.length > 0) {
        const firstWorkspaceId = workspacesRes.data[0].id
        try {
          const metricsRes = await api.get<MetricsData>(`/api/v1/metrics/workspace/${firstWorkspaceId}/metrics`).catch(() => ({ data: null }))
          if (metricsRes.data) {
            setMetrics(metricsRes.data)
          } else {
            setError('Failed to load metrics')
          }
        } catch (metricsErr: any) {
          if (metricsErr?.response?.status === 401) {
            router.push('/login')
            return
          }
          setError('Failed to load metrics')
        }
      }
    } catch (err: any) {
      if (err?.response?.status === 401) {
        router.push('/login')
      } else {
        setError('Failed to load data')
      }
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex items-center justify-center">
        <div className="text-white">Loading metrics...</div>
      </div>
    )
  }

  if (error || !metrics) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 p-8">
        <div className="max-w-7xl mx-auto">
          <h1 className="text-4xl font-bold text-white mb-8">Metrics Dashboard</h1>
          <div className="glass p-6 rounded-xl text-center">
            <p className="text-gray-400">{error || 'No metrics available. Create a workspace and run scans to see metrics.'}</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 p-8">
      <div className="max-w-7xl mx-auto" data-testid="metrics-dashboard">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-4xl font-bold text-white mb-2" data-testid="page-title">Metrics Dashboard</h1>
            <p className="text-gray-400">Statistics and metrics for your security scans</p>
          </div>
          <Navigation currentPath={pathname} />
        </div>

        {/* Scan Metrics */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
          <div className="glass p-6 rounded-xl" data-testid="metric-card">
            <div className="flex items-center gap-3 mb-2">
              <Activity className="w-6 h-6 text-blue-400" />
              <h3 className="text-lg font-semibold text-white">Total Scans</h3>
            </div>
            <p className="text-3xl font-bold text-white">{metrics.scan_metrics.total_scans}</p>
          </div>

          <div className="glass p-6 rounded-xl" data-testid="metric-card">
            <div className="flex items-center gap-3 mb-2">
              <CheckCircle className="w-6 h-6 text-green-400" />
              <h3 className="text-lg font-semibold text-white">Completed Scans</h3>
            </div>
            <p className="text-3xl font-bold text-white">{metrics.scan_metrics.completed_scans}</p>
          </div>

          <div className="glass p-6 rounded-xl" data-testid="metric-card">
            <div className="flex items-center gap-3 mb-2">
              <XCircle className="w-6 h-6 text-red-400" />
              <h3 className="text-lg font-semibold text-white">Failed Scans</h3>
            </div>
            <p className="text-3xl font-bold text-white">{metrics.scan_metrics.failed_scans}</p>
          </div>

          <div className="glass p-6 rounded-xl" data-testid="metric-card">
            <div className="flex items-center gap-3 mb-2">
              <TrendingUp className="w-6 h-6 text-purple-400" />
              <h3 className="text-lg font-semibold text-white">Reliability Score</h3>
            </div>
            <p className="text-3xl font-bold text-white">{metrics.scan_metrics.reliability_score.toFixed(1)}%</p>
          </div>

          <div className="glass p-6 rounded-xl" data-testid="metric-card">
            <div className="flex items-center gap-3 mb-2">
              <Shield className="w-6 h-6 text-yellow-400" />
              <h3 className="text-lg font-semibold text-white">Total Findings</h3>
            </div>
            <p className="text-3xl font-bold text-white">{metrics.finding_metrics.total_findings}</p>
          </div>

          <div className="glass p-6 rounded-xl" data-testid="metric-card">
            <div className="flex items-center gap-3 mb-2">
              <AlertTriangle className="w-6 h-6 text-orange-400" />
              <h3 className="text-lg font-semibold text-white">Active Findings</h3>
            </div>
            <p className="text-3xl font-bold text-white">{metrics.finding_metrics.active_findings}</p>
          </div>

          <div className="glass p-6 rounded-xl" data-testid="metric-card">
            <div className="flex items-center gap-3 mb-2">
              <h3 className="text-lg font-semibold text-white">Dismissed Findings</h3>
            </div>
            <p className="text-3xl font-bold text-white">{metrics.finding_metrics.dismissed_findings}</p>
          </div>

          <div className="glass p-6 rounded-xl" data-testid="metric-card">
            <div className="flex items-center gap-3 mb-2">
              <h3 className="text-lg font-semibold text-white">False Positive Rate</h3>
            </div>
            <p className="text-3xl font-bold text-white">{metrics.finding_metrics.false_positive_rate.toFixed(1)}%</p>
          </div>
        </div>

        {/* Enterprise Readiness */}
        <div className="glass p-6 rounded-xl mb-8">
          <h2 className="text-2xl font-semibold text-white mb-4">Enterprise Readiness</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <span className="text-gray-400">Scan Reliability</span>
              <div className="text-xl font-semibold text-white capitalize">{metrics.enterprise_readiness.scan_reliability}</div>
            </div>
            <div>
              <span className="text-gray-400">False Positive Rate</span>
              <div className="text-xl font-semibold text-white capitalize">{metrics.enterprise_readiness.false_positive_rate}</div>
            </div>
            <div>
              <span className="text-gray-400">Evidence Completeness</span>
              <div className="text-xl font-semibold text-white capitalize">{metrics.enterprise_readiness.evidence_completeness}</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

