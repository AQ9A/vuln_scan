import Link from 'next/link'
import { ArrowRight, Shield, Zap, FileText, Lock } from 'lucide-react'

export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900">
      <div className="container mx-auto px-4 py-16">
        {/* Header */}
        <header className="flex justify-between items-center mb-16">
          <div className="text-2xl font-bold gradient-primary bg-clip-text text-transparent">
            VulnScope
          </div>
          <div className="flex gap-4">
            <Link href="/login" data-testid="login-link" className="px-4 py-2 rounded-lg hover:bg-white/10 transition">
              Login
            </Link>
            <Link href="/register" data-testid="register-link" className="px-4 py-2 rounded-lg gradient-primary text-white hover:opacity-90 transition">
              Get Started
            </Link>
          </div>
        </header>

        {/* Hero */}
        <div className="text-center mb-24">
          <h1 className="text-6xl font-bold mb-6 bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
            Vulnerability Scanning
            <br />
            Made Simple
          </h1>
          <p className="text-xl text-gray-300 mb-8 max-w-2xl mx-auto">
            Production-grade security scanning with real, evidence-based findings.
            Built for authorized security testing only.
          </p>
          <div className="flex gap-4 justify-center">
            <Link href="/register" className="px-8 py-4 rounded-lg gradient-primary text-white font-semibold hover:opacity-90 transition flex items-center gap-2">
              Start Scanning
              <ArrowRight className="w-5 h-5" />
            </Link>
            <Link href="/docs" className="px-8 py-4 rounded-lg glass text-white font-semibold hover:bg-white/10 transition">
              Documentation
            </Link>
          </div>
        </div>

        {/* Features */}
        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6 mb-24">
          <div className="glass p-6 rounded-xl">
            <Shield className="w-8 h-8 mb-4 text-purple-400" />
            <h3 className="text-xl font-semibold mb-2">Real Findings</h3>
            <p className="text-gray-400">No mock data. Every finding includes verifiable evidence.</p>
          </div>
          <div className="glass p-6 rounded-xl">
            <Zap className="w-8 h-8 mb-4 text-purple-400" />
            <h3 className="text-xl font-semibold mb-2">Fast & Safe</h3>
            <p className="text-gray-400">SSRF protection, rate limiting, and safe scanning practices.</p>
          </div>
          <div className="glass p-6 rounded-xl">
            <FileText className="w-8 h-8 mb-4 text-purple-400" />
            <h3 className="text-xl font-semibold mb-2">Professional Reports</h3>
            <p className="text-gray-400">Export detailed HTML/PDF reports with executive summaries.</p>
          </div>
          <div className="glass p-6 rounded-xl">
            <Lock className="w-8 h-8 mb-4 text-purple-400" />
            <h3 className="text-xl font-semibold mb-2">Authorized Only</h3>
            <p className="text-gray-400">Workspace-based scoping ensures authorized testing only.</p>
          </div>
        </div>

        {/* Security Notice */}
        <div className="glass p-8 rounded-xl max-w-3xl mx-auto text-center">
          <Lock className="w-12 h-12 mx-auto mb-4 text-yellow-400" />
          <h2 className="text-2xl font-semibold mb-4">Authorized Use Only</h2>
          <p className="text-gray-300 mb-4">
            VulnScope is designed exclusively for authorized security testing.
            Users must confirm they own or have explicit permission to test each target.
            Unauthorized scanning is illegal and unethical.
          </p>
          <Link href="/security" className="text-purple-400 hover:text-purple-300 underline">
            Read Security Policy
          </Link>
        </div>
      </div>
    </div>
  )
}

