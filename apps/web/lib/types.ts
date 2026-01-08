export interface User {
  id: number
  email: string
  full_name: string | null
  is_active: boolean
  created_at: string
}

export interface Workspace {
  id: number
  name: string
  description: string | null
  created_by: number
  created_at: string
  scopes: Scope[]
}

export interface Scope {
  id: number
  workspace_id: number
  domain_pattern: string
  cidr_block: string | null
  allow_private_ips: boolean
  created_at: string
}

export interface Scan {
  id: number
  workspace_id: number
  target_url: string
  canonical_target: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  modules: string[]
  config: Record<string, any> | null
  started_at: string | null
  completed_at: string | null
  error_message: string | null
  created_by: number
  created_at: string
  findings_count?: number
  scan_intent?: 'internal_security_audit' | 'compliance_assessment' | 'bug_bounty_preparation'
  target_environment?: 'production' | 'staging' | 'development'
  asset_criticality?: 'low' | 'medium' | 'high' | 'mission_critical'
  business_context?: string | null
  legal_disclaimer_acknowledged?: boolean
  authorization_confirmed?: boolean
}

export interface Finding {
  id: number
  scan_id: number
  title: string
  severity: 'info' | 'low' | 'medium' | 'high' | 'critical'
  confidence: 'tentative' | 'firm' | 'confirmed'
  confidence_score: number | null
  description: string
  impact: string | null
  remediation: string | null
  references: string[] | null
  affected_url: string
  module_name: string
  evidence: Record<string, any>
  artifact_path: string | null
  created_at: string
  status?: 'active' | 'dismissed' | 'false_positive'
  analyst_notes?: string | null
  dismissed_at?: string | null
  dismissed_by?: number | null
  dismissal_reason?: 'not_applicable' | 'acceptable_risk' | 'false_positive' | 'mitigated' | 'other' | null
  dismissal_notes?: string | null
  owasp_top10_category?: string | null
  owasp_asvs_category?: string | null
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
}

