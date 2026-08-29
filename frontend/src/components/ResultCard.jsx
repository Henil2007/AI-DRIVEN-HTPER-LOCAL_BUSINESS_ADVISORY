export default function ResultCard({ title, badge, children, className = '' }) {
  return (
    <div className={`bg-white rounded-2xl border border-gray-100 shadow-sm p-6 ${className}`}>
      {badge && (
        <span className="inline-block text-xs font-semibold tracking-widest uppercase mb-2"
              style={{ color: '#c4613a' }}>
          {badge}
        </span>
      )}
      <h2 className="text-lg font-semibold text-gray-900 mb-4 font-serif">{title}</h2>
      {children}
    </div>
  )
}
