const styles = {
  received:           'bg-slate-700 text-slate-300',
  extracting:         'bg-blue-900 text-blue-300 animate-pulse',
  extracted:          'bg-cyan-900 text-cyan-300',
  evaluated:          'bg-green-900 text-green-300',
  extraction_failed:  'bg-red-900 text-red-300',
  evaluation_failed:  'bg-red-900 text-red-300',
  clean:              'bg-green-900 text-green-300',
  warning:            'bg-yellow-900 text-yellow-300',
  flagged:            'bg-red-900 text-red-300',
}

const labels = {
  received:           'Received',
  extracting:         'Extracting…',
  extracted:          'Extracted',
  evaluated:          'Evaluated',
  extraction_failed:  'Extraction Failed',
  evaluation_failed:  'Evaluation Failed',
  clean:              'Clean',
  warning:            'Warning',
  flagged:            'Flagged',
}

export default function StatusBadge({ status }) {
  const cls = styles[status] ?? 'bg-slate-700 text-slate-300'
  const label = labels[status] ?? status
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${cls}`}>
      {label}
    </span>
  )
}
