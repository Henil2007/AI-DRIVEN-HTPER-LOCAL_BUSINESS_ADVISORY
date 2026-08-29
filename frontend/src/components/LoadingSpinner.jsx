export default function LoadingSpinner({ message = 'Analyzing your business...' }) {
  return (
    <div className="flex flex-col items-center justify-center py-24 gap-5">
      <div className="spinner" />
      <p className="text-sm text-gray-500 font-medium">{message}</p>
    </div>
  )
}
