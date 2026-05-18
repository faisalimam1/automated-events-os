export default function ScoreBar({ label, score, max = 10, overridden = false }) {
  const pct = Math.round((score / max) * 100)
  const color =
    pct >= 75 ? 'bg-green-500' :
    pct >= 50 ? 'bg-yellow-500' :
    'bg-red-500'

  return (
    <div className="space-y-1">
      <div className="flex justify-between text-sm">
        <span className="text-slate-300">
          {label}
          {overridden && (
            <span className="ml-2 text-xs text-brand-400 font-medium">overridden</span>
          )}
        </span>
        <span className="font-semibold text-white">{score}/{max}</span>
      </div>
      <div className="h-2 bg-slate-700 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  )
}
