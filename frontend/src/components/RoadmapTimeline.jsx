export default function RoadmapTimeline({ weeks = [] }) {
  const colors = [
    { bg: '#e8f4ee', border: '#1a3d2b', dot: '#1a3d2b' },
    { bg: '#fef3ee', border: '#c4613a', dot: '#c4613a' },
    { bg: '#f0f4ff', border: '#4f6ef7', dot: '#4f6ef7' },
    { bg: '#fdf8e8', border: '#d4a017', dot: '#d4a017' },
  ]

  return (
    <div className="space-y-4">
      {weeks.map((week, idx) => {
        const c = colors[idx % colors.length]
        return (
          <div key={idx}
               className="rounded-xl p-4 border-l-4"
               style={{ background: c.bg, borderColor: c.border }}>
            <div className="flex items-center gap-2 mb-2">
              <div className="w-2 h-2 rounded-full animate-pulse-dot" style={{ background: c.dot }} />
              <span className="text-xs font-semibold uppercase tracking-widest"
                    style={{ color: c.dot }}>
                {week.label}
              </span>
            </div>
            <ul className="space-y-1">
              {week.tasks.map((task, ti) => (
                <li key={ti} className="text-sm text-gray-700 flex gap-2">
                  <span className="text-gray-400 shrink-0">→</span>
                  <span>{task}</span>
                </li>
              ))}
            </ul>
          </div>
        )
      })}
    </div>
  )
}
