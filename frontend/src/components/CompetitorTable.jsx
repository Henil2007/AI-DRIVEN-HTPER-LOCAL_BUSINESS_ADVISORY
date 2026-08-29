export default function CompetitorTable({ competitors = [] }) {
  if (!competitors.length) {
    return (
      <p className="text-sm text-gray-500 italic">
        No direct competitors found — high first-mover advantage!
      </p>
    )
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-gray-100">
            <th className="text-left py-2 pr-4 font-medium text-gray-500 w-8">#</th>
            <th className="text-left py-2 pr-4 font-medium text-gray-500">Competitor</th>
            <th className="text-left py-2 pr-4 font-medium text-gray-500">Activity</th>
            <th className="text-left py-2 pr-4 font-medium text-gray-500">Vulnerability</th>
            <th className="text-left py-2 font-medium text-gray-500">Your Edge</th>
          </tr>
        </thead>
        <tbody>
          {competitors.map((c) => (
            <tr key={c.rank} className="border-b border-gray-50 hover:bg-gray-50 transition-colors">
              <td className="py-3 pr-4 text-gray-400 font-mono text-xs">{c.rank}</td>
              <td className="py-3 pr-4 font-medium text-gray-800">{c.name}</td>
              <td className="py-3 pr-4 text-gray-600">{c.activity}</td>
              <td className="py-3 pr-4 text-gray-500 text-xs">{c.vulnerability}</td>
              <td className="py-3 text-xs" style={{ color: '#2d5c42' }}>{c.attack_vector}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
