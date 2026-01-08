'use client'

interface ConfidenceBadgeProps {
  confidence: 'tentative' | 'firm' | 'confirmed'
  score: number | null
}

export function ConfidenceBadge({ confidence, score }: ConfidenceBadgeProps) {
  const getColor = () => {
    switch (confidence) {
      case 'confirmed':
        return 'bg-green-500/20 text-green-400 border-green-500/50'
      case 'firm':
        return 'bg-yellow-500/20 text-yellow-400 border-yellow-500/50'
      case 'tentative':
        return 'bg-gray-500/20 text-gray-400 border-gray-500/50'
      default:
        return 'bg-gray-500/20 text-gray-400 border-gray-500/50'
    }
  }

  const getLabel = () => {
    switch (confidence) {
      case 'confirmed':
        return 'CONFIRMED'
      case 'firm':
        return 'FIRM'
      case 'tentative':
        return 'TENTATIVE'
      default:
        return 'UNKNOWN'
    }
  }

  return (
    <span 
      data-testid="confidence-badge"
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${getColor()}`}
    >
      <span>{getLabel()}</span>
      {score !== null && (
        <span className="opacity-75">({score}/100)</span>
      )}
    </span>
  )
}

