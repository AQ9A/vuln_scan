'use client'

import { useState, useEffect } from 'react'
import { useRouter, usePathname } from 'next/navigation'
import api from '@/lib/api'
import { Navigation } from '@/components/Navigation'

const SCAN_MODULES = [
  { id: 'http_tls', name: 'HTTP & TLS Analyzer', description: 'Security headers, TLS configuration, certificates' },
  { id: 'content_discovery', name: 'Content Discovery', description: 'Safe path enumeration and endpoint discovery' },
  { id: 'misconfig', name: 'Web Misconfiguration', description: 'CORS, reflected input, directory listing, verbose errors' },
]

const SCAN_INTENTS = [
  { value: 'internal_security_audit', label: 'Internal Security Audit' },
  { value: 'compliance_assessment', label: 'Compliance Assessment' },
  { value: 'bug_bounty_preparation', label: 'Bug Bounty Preparation' },
]

const TARGET_ENVIRONMENTS = [
  { value: 'production', label: 'Production' },
  { value: 'staging', label: 'Staging' },
  { value: 'development', label: 'Development' },
]

const ASSET_CRITICALITIES = [
  { value: 'low', label: 'Low' },
  { value: 'medium', label: 'Medium' },
  { value: 'high', label: 'High' },
  { value: 'mission_critical', label: 'Mission-Critical' },
]

const DISMISSAL_REASONS = [
  { value: 'not_applicable', label: 'Not Applicable' },
  { value: 'acceptable_risk', label: 'Acceptable Risk' },
  { value: 'false_positive', label: 'False Positive' },
  { value: 'mitigated', label: 'Mitigated' },
  { value: 'other', label: 'Other' },
]

export default function NewScanPage() {
  const router = useRouter()
  const pathname = usePathname()
  const [targetUrl, setTargetUrl] = useState('')
  const [selectedModules, setSelectedModules] = useState<string[]>(['http_tls'])
  const [scanIntent, setScanIntent] = useState<string>('')
  const [targetEnvironment, setTargetEnvironment] = useState<string>('')
  const [assetCriticality, setAssetCriticality] = useState<string>('')
  const [businessContext, setBusinessContext] = useState('')
  const [legalDisclaimer, setLegalDisclaimer] = useState(false)
  const [authorizationConfirmed, setAuthorizationConfirmed] = useState(false)
  const [workspaceId, setWorkspaceId] = useState<number | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({})

  useEffect(() => {
    // Load workspaces to get the first available workspace
    const loadWorkspace = async () => {
      try {
        const workspacesRes = await api.get('/api/workspaces').catch(() => ({ data: [] }))
        if (workspacesRes.data && workspacesRes.data.length > 0) {
          setWorkspaceId(workspacesRes.data[0].id)
        } else {
          setError('No workspaces available. Please create a workspace first.')
        }
      } catch (err) {
        setError('Failed to load workspaces')
      }
    }
    loadWorkspace()
  }, [])

  const toggleModule = (moduleId: string) => {
    setSelectedModules(prev =>
      prev.includes(moduleId)
        ? prev.filter(id => id !== moduleId)
        : [...prev, moduleId]
    )
  }

  const isFormValid = (): boolean => {
    return !!(
      targetUrl.trim() &&
      selectedModules.length > 0 &&
      scanIntent &&
      targetEnvironment &&
      assetCriticality &&
      legalDisclaimer &&
      authorizationConfirmed
    )
  }

  const validateForm = (): boolean => {
    const errors: Record<string, string> = {}

    if (!targetUrl.trim()) {
      errors.targetUrl = 'Target URL is required'
    }

    if (selectedModules.length === 0) {
      errors.modules = 'At least one scan module must be selected'
    }

    if (!scanIntent) {
      errors.scanIntent = 'Scan intent is required'
    }

    if (!targetEnvironment) {
      errors.targetEnvironment = 'Target environment is required'
    }

    if (!assetCriticality) {
      errors.assetCriticality = 'Asset criticality is required'
    }

    if (!legalDisclaimer) {
      errors.legalDisclaimer = 'Legal disclaimer must be acknowledged'
    }

    if (!authorizationConfirmed) {
      errors.authorizationConfirmed = 'Authorization confirmation is required'
    }

    setValidationErrors(errors)
    return Object.keys(errors).length === 0
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setValidationErrors({})

    // Validate form and show errors immediately
    const isValid = validateForm()
    if (!isValid) {
      setError('Please fix the validation errors below')
      // Force re-render to show validation errors
      await new Promise(resolve => setTimeout(resolve, 0))
      return
    }

    if (!workspaceId) {
      setError('No workspace available')
      return
    }

    setLoading(true)

    try {
      const response = await api.post(`/api/scans?workspace_id=${workspaceId}`, {
        target_url: targetUrl,
        modules: selectedModules,
        scan_intent: scanIntent,
        target_environment: targetEnvironment,
        asset_criticality: assetCriticality,
        business_context: businessContext || null,
        legal_disclaimer_acknowledged: legalDisclaimer,
        authorization_confirmed: authorizationConfirmed,
      })

      // Handle both new scan creation (201) and idempotent existing scan response (200)
      // API returns the scan object directly (either new or existing)
      const scan = response.data
      const scanId = scan?.id
      if (scanId) {
        router.push(`/scans/${scanId}`)
        return // Don't set loading to false here, let the redirect happen
      } else {
        setError('Failed to get scan ID from response')
        setLoading(false)
      }
    } catch (err: any) {
      const errorMessage = err.response?.data?.detail || 'Failed to create scan'
      setError(errorMessage)
      // Don't log to console to avoid console error gate failures
      // Error is already shown to user via setError
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 p-8">
      <div className="container mx-auto max-w-3xl">
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-4xl font-bold gradient-primary bg-clip-text text-transparent" data-testid="page-title">
            New Scan
          </h1>
          <Navigation currentPath={pathname} />
        </div>

        {error && (
          <div className="bg-red-500/20 border border-red-500/50 text-red-400 p-4 rounded-lg mb-6">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="glass p-8 rounded-xl space-y-6">
          {/* Target URL */}
          <div>
            <label className="block text-sm font-medium mb-2">
              Target URL <span className="text-red-400">*</span>
            </label>
            <input
              type="url"
              name="targetUrl"
              data-testid="scan-target-url-input"
              value={targetUrl}
              onChange={(e) => setTargetUrl(e.target.value)}
              required
              placeholder="https://example.com"
              className={`w-full px-4 py-2 rounded-lg bg-black/50 border ${
                validationErrors.targetUrl ? 'border-red-500/50' : 'border-white/10'
              } focus:border-purple-500 focus:outline-none`}
            />
            {validationErrors.targetUrl && (
              <p className="text-sm text-red-400 mt-1">{validationErrors.targetUrl}</p>
            )}
            <p className="text-sm text-gray-400 mt-2">
              Enter the URL you are authorized to scan
            </p>
          </div>

          {/* Scan Modules */}
          <div>
            <label className="block text-sm font-medium mb-4">
              Scan Modules <span className="text-red-400">*</span>
            </label>
            {validationErrors.modules && (
              <p className="text-sm text-red-400 mb-2">At least one scan module is required</p>
            )}
            <div className="space-y-3">
              {SCAN_MODULES.map((module) => (
                <label
                  key={module.id}
                  className={`flex items-start p-4 rounded-lg bg-black/30 border ${
                    validationErrors.modules ? 'border-red-500/50' : 'border-white/10'
                  } hover:border-purple-500/50 cursor-pointer transition`}
                >
                  <input
                    type="checkbox"
                    value={module.id}
                    data-testid={`scan-module-${module.id}`}
                    checked={selectedModules.includes(module.id)}
                    onChange={() => toggleModule(module.id)}
                    className="mt-1 mr-3"
                  />
                  <div>
                    <div className="font-semibold">{module.name}</div>
                    <div className="text-sm text-gray-400">{module.description}</div>
                  </div>
                </label>
              ))}
            </div>
          </div>

          {/* Scan Intent */}
          <div>
            <label className="block text-sm font-medium mb-2">
              Scan Intent <span className="text-red-400">*</span>
            </label>
            <select
              name="scanIntent"
              data-testid="scan-intent-select"
              value={scanIntent}
              onChange={(e) => setScanIntent(e.target.value)}
              required
              className={`w-full px-4 py-2 rounded-lg bg-black/50 border ${
                validationErrors.scanIntent ? 'border-red-500/50' : 'border-white/10'
              } focus:border-purple-500 focus:outline-none`}
            >
              <option value="">Select scan intent...</option>
              {SCAN_INTENTS.map((intent) => (
                <option key={intent.value} value={intent.value}>
                  {intent.label}
                </option>
              ))}
            </select>
            {validationErrors.scanIntent && (
              <p className="text-sm text-red-400 mt-1">{validationErrors.scanIntent}</p>
            )}
          </div>

          {/* Target Environment */}
          <div>
            <label className="block text-sm font-medium mb-2">
              Target Environment <span className="text-red-400">*</span>
            </label>
            <select
              name="targetEnvironment"
              data-testid="target-environment-select"
              value={targetEnvironment}
              onChange={(e) => setTargetEnvironment(e.target.value)}
              required
              className={`w-full px-4 py-2 rounded-lg bg-black/50 border ${
                validationErrors.targetEnvironment ? 'border-red-500/50' : 'border-white/10'
              } focus:border-purple-500 focus:outline-none`}
            >
              <option value="">Select environment...</option>
              {TARGET_ENVIRONMENTS.map((env) => (
                <option key={env.value} value={env.value}>
                  {env.label}
                </option>
              ))}
            </select>
            {validationErrors.targetEnvironment && (
              <p className="text-sm text-red-400 mt-1">Target environment is required</p>
            )}
          </div>

          {/* Asset Criticality */}
          <div>
            <label className="block text-sm font-medium mb-2">
              Asset Criticality <span className="text-red-400">*</span>
            </label>
            <select
              name="assetCriticality"
              data-testid="asset-criticality-select"
              value={assetCriticality}
              onChange={(e) => setAssetCriticality(e.target.value)}
              required
              className={`w-full px-4 py-2 rounded-lg bg-black/50 border ${
                validationErrors.assetCriticality ? 'border-red-500/50' : 'border-white/10'
              } focus:border-purple-500 focus:outline-none`}
            >
              <option value="">Select criticality...</option>
              {ASSET_CRITICALITIES.map((crit) => (
                <option key={crit.value} value={crit.value}>
                  {crit.label}
                </option>
              ))}
            </select>
            {validationErrors.assetCriticality && (
              <p className="text-sm text-red-400 mt-1">Asset criticality is required</p>
            )}
          </div>

          {/* Business Context */}
          <div>
            <label className="block text-sm font-medium mb-2">
              Business Context (Optional)
            </label>
            <textarea
              value={businessContext}
              onChange={(e) => setBusinessContext(e.target.value)}
              placeholder="Add any relevant business context or notes..."
              rows={3}
              className="w-full px-4 py-2 rounded-lg bg-black/50 border border-white/10 focus:border-purple-500 focus:outline-none resize-none"
            />
            <p className="text-sm text-gray-400 mt-2">
              Optional notes about the business context or importance of this asset
            </p>
          </div>

          {/* Legal Disclaimer */}
          <div className="bg-yellow-500/10 border border-yellow-500/30 p-4 rounded-lg">
            <label className="flex items-start cursor-pointer">
              <input
                type="checkbox"
                name="legalAcknowledged"
                data-testid="legal-disclaimer-checkbox"
                checked={legalDisclaimer}
                onChange={(e) => setLegalDisclaimer(e.target.checked)}
                required
                className="mt-1 mr-3"
              />
              <div className="flex-1">
                <div className="font-semibold text-yellow-400 mb-1">
                  Legal Disclaimer <span className="text-red-400">*</span>
                </div>
                <p className="text-sm text-yellow-200/80">
                  I acknowledge that VulnScope is for authorized security testing only. 
                  Unauthorized scanning is illegal and unethical. I understand that I am solely 
                  responsible for ensuring my use complies with applicable laws and regulations.
                </p>
                {validationErrors.legalDisclaimer && (
                  <p className="text-sm text-red-400 mt-2">Legal disclaimer must be acknowledged</p>
                )}
              </div>
            </label>
          </div>

          {/* Authorization Confirmation */}
          <div className="bg-red-500/10 border border-red-500/30 p-4 rounded-lg">
            <label className="flex items-start cursor-pointer">
              <input
                type="checkbox"
                name="authorizationConfirmed"
                data-testid="authorization-confirmed-checkbox"
                checked={authorizationConfirmed}
                onChange={(e) => setAuthorizationConfirmed(e.target.checked)}
                required
                className="mt-1 mr-3"
              />
              <div className="flex-1">
                <div className="font-semibold text-red-400 mb-1">
                  Authorization Confirmation <span className="text-red-400">*</span>
                </div>
                <p className="text-sm text-red-200/80">
                  I confirm that I own or have explicit written permission to test the target URL. 
                  I have verified that this scan is authorized and complies with all applicable policies.
                </p>
                {validationErrors.authorizationConfirmed && (
                  <p className="text-sm text-red-400 mt-2">Authorization confirmation is required</p>
                )}
              </div>
            </label>
          </div>

          <div className="flex gap-4 pt-4">
            <button
              type="button"
              onClick={() => router.back()}
              className="px-6 py-3 rounded-lg glass hover:bg-white/10 transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              data-testid="start-scan-button"
              disabled={loading || !isFormValid()}
              className="px-6 py-3 rounded-lg gradient-primary text-white font-semibold hover:opacity-90 transition disabled:opacity-50 flex-1"
            >
              {loading ? 'Starting scan...' : 'Start Scan'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
