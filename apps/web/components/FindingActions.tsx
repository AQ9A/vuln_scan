'use client'

import { useState } from 'react'
import api from '@/lib/api'
import { Finding } from '@/lib/types'

interface FindingActionsProps {
  finding: Finding
  workspaceId: number
  onUpdate: () => void
  isAdmin: boolean
}

const DISMISSAL_REASONS = [
  { value: 'not_applicable', label: 'Not Applicable' },
  { value: 'acceptable_risk', label: 'Acceptable Risk' },
  { value: 'false_positive', label: 'False Positive' },
  { value: 'mitigated', label: 'Mitigated' },
  { value: 'other', label: 'Other' },
]

export function FindingActions({ finding, workspaceId, onUpdate, isAdmin }: FindingActionsProps) {
  const [showDismissModal, setShowDismissModal] = useState(false)
  const [showRestoreModal, setShowRestoreModal] = useState(false)
  const [dismissalReason, setDismissalReason] = useState<string>('')
  const [dismissalNotes, setDismissalNotes] = useState('')
  const [analystNotes, setAnalystNotes] = useState(finding.analyst_notes || '')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  if (!isAdmin) {
    return null
  }

  const handleDismiss = async (status: 'dismissed' | 'false_positive') => {
    if (status === 'dismissed' && !dismissalReason) {
      setError('Dismissal reason is required')
      return
    }

    setLoading(true)
    setError('')

    try {
      await api.post(`/api/findings/${finding.id}/dismiss?workspace_id=${workspaceId}`, {
        status,
        dismissal_reason: dismissalReason || 'false_positive',
        dismissal_notes: dismissalNotes || null,
        analyst_notes: analystNotes || null,
      })
      setShowDismissModal(false)
      setDismissalReason('')
      setDismissalNotes('')
      onUpdate()
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to dismiss finding')
      // Don't log to console to avoid console error gate failures
    } finally {
      setLoading(false)
    }
  }

  const handleRestore = async () => {
    setLoading(true)
    setError('')

    try {
      await api.post(`/api/findings/${finding.id}/restore?workspace_id=${workspaceId}`, {
        analyst_notes: analystNotes || null,
      })
      setShowRestoreModal(false)
      onUpdate()
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to restore finding')
      // Don't log to console to avoid console error gate failures
    } finally {
      setLoading(false)
    }
  }

  const handleUpdateNotes = async () => {
    setLoading(true)
    setError('')

    try {
      await api.patch(`/api/findings/${finding.id}/notes?workspace_id=${workspaceId}&notes=${encodeURIComponent(analystNotes || '')}`)
      onUpdate()
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to update notes')
      // Don't log to console to avoid console error gate failures
    } finally {
      setLoading(false)
    }
  }

  if (finding.status === 'active' || !finding.status) {
    return (
      <>
        <div className="mt-4 pt-4 border-t border-white/10">
          <div className="mb-3">
            <label className="block text-sm font-medium mb-2">Analyst Notes</label>
            <textarea
              value={analystNotes}
              onChange={(e) => setAnalystNotes(e.target.value)}
              placeholder="Add notes about this finding..."
              rows={2}
              className="w-full px-3 py-2 rounded-lg bg-black/50 border border-white/10 focus:border-purple-500 focus:outline-none resize-none text-sm"
            />
            <button
              onClick={handleUpdateNotes}
              disabled={loading}
              className="mt-2 px-3 py-1.5 text-sm rounded-lg bg-blue-500/20 text-blue-400 hover:bg-blue-500/30 transition disabled:opacity-50"
            >
              {loading ? 'Saving...' : 'Save Notes'}
            </button>
          </div>
          <div className="flex gap-2 flex-wrap">
            <button
              data-testid="dismiss-finding-button"
              onClick={() => {
                setDismissalReason('')
                setDismissalNotes('')
                setShowDismissModal(true)
              }}
              className="px-3 py-1.5 text-sm rounded-lg bg-yellow-500/20 text-yellow-400 hover:bg-yellow-500/30 transition"
            >
              Dismiss
            </button>
            <button
              data-testid="mark-false-positive-button"
              onClick={() => {
                setDismissalReason('false_positive')
                setDismissalNotes('')
                setShowDismissModal(true)
              }}
              className="px-3 py-1.5 text-sm rounded-lg bg-red-500/20 text-red-400 hover:bg-red-500/30 transition"
            >
              Mark False Positive
            </button>
          </div>
        </div>

        {/* Dismiss Modal */}
        {showDismissModal && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="glass p-6 rounded-xl max-w-md w-full">
              <h3 className="text-xl font-semibold mb-4">
                {dismissalReason === 'false_positive' ? 'Mark as False Positive' : 'Dismiss Finding'}
              </h3>
              {error && (
                <div className="bg-red-500/20 border border-red-500/50 text-red-400 p-3 rounded-lg mb-4 text-sm">
                  {error}
                </div>
              )}
              <div className="space-y-4">
                {dismissalReason !== 'false_positive' && (
                  <div>
                    <label className="block text-sm font-medium mb-2">
                      Reason <span className="text-red-400">*</span>
                    </label>
                    <select
                      value={dismissalReason}
                      onChange={(e) => setDismissalReason(e.target.value)}
                      className="w-full px-3 py-2 rounded-lg bg-black/50 border border-white/10 focus:border-purple-500 focus:outline-none"
                    >
                      <option value="">Select reason...</option>
                      {DISMISSAL_REASONS.map((reason) => (
                        <option key={reason.value} value={reason.value}>
                          {reason.label}
                        </option>
                      ))}
                    </select>
                  </div>
                )}
                <div>
                  <label className="block text-sm font-medium mb-2">Notes</label>
                  <textarea
                    value={dismissalNotes}
                    onChange={(e) => setDismissalNotes(e.target.value)}
                    placeholder="Optional notes about dismissal..."
                    rows={3}
                    className="w-full px-3 py-2 rounded-lg bg-black/50 border border-white/10 focus:border-purple-500 focus:outline-none resize-none"
                  />
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => {
                      setShowDismissModal(false)
                      setDismissalReason('')
                      setDismissalNotes('')
                    }}
                    className="px-4 py-2 rounded-lg glass hover:bg-white/10 transition flex-1"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={() => {
                      const status = dismissalReason === 'false_positive' ? 'false_positive' : 'dismissed'
                      handleDismiss(status)
                    }}
                    disabled={loading || (dismissalReason !== 'false_positive' && !dismissalReason)}
                    className="px-4 py-2 rounded-lg bg-yellow-500/20 text-yellow-400 hover:bg-yellow-500/30 transition disabled:opacity-50 flex-1"
                  >
                    {loading ? 'Processing...' : dismissalReason === 'false_positive' ? 'Mark False Positive' : 'Dismiss'}
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </>
    )
  }

  return (
    <>
      <div className="mt-4 pt-4 border-t border-white/10">
        <div className="flex gap-2 flex-wrap mb-3">
          <button
            data-testid="restore-finding-button"
            onClick={() => setShowRestoreModal(true)}
            className="px-3 py-1.5 text-sm rounded-lg bg-green-500/20 text-green-400 hover:bg-green-500/30 transition"
          >
            Restore
          </button>
        </div>

        {finding.dismissal_reason && (
          <div className="text-sm text-gray-400 mb-2">
            <strong>Dismissed:</strong> {DISMISSAL_REASONS.find(r => r.value === finding.dismissal_reason)?.label || finding.dismissal_reason}
            {finding.dismissed_at && (
              <span className="ml-2">
                ({new Date(finding.dismissed_at).toLocaleDateString()})
              </span>
            )}
          </div>
        )}

        {finding.dismissal_notes && (
          <div className="text-sm text-gray-400 mb-2">
            <strong>Notes:</strong> {finding.dismissal_notes}
          </div>
        )}
      </div>

      {/* Restore Modal */}
      {showRestoreModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="glass p-6 rounded-xl max-w-md w-full">
            <h3 className="text-xl font-semibold mb-4">Restore Finding</h3>
            {error && (
              <div className="bg-red-500/20 border border-red-500/50 text-red-400 p-3 rounded-lg mb-4 text-sm">
                {error}
              </div>
            )}
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-2">Analyst Notes</label>
                <textarea
                  value={analystNotes}
                  onChange={(e) => setAnalystNotes(e.target.value)}
                  placeholder="Optional notes about restoration..."
                  rows={3}
                  className="w-full px-3 py-2 rounded-lg bg-black/50 border border-white/10 focus:border-purple-500 focus:outline-none resize-none"
                />
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => setShowRestoreModal(false)}
                  className="px-4 py-2 rounded-lg glass hover:bg-white/10 transition flex-1"
                >
                  Cancel
                </button>
                <button
                  onClick={handleRestore}
                  disabled={loading}
                  className="px-4 py-2 rounded-lg bg-green-500/20 text-green-400 hover:bg-green-500/30 transition disabled:opacity-50 flex-1"
                >
                  {loading ? 'Restoring...' : 'Restore'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
