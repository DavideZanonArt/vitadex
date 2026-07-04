type MetricCardProps = {
  label: string
  value: number
  note: string
  onClick?: () => void
}

export function MetricCard({ label, value, note, onClick }: MetricCardProps) {
  const Component = onClick ? 'button' : 'article'

  return (
    <Component
      type={onClick ? 'button' : undefined}
      aria-label={onClick ? `Filter library: ${label}` : undefined}
      onClick={onClick}
      className="w-full rounded-[28px] border border-black/8 bg-white/90 p-5 text-left shadow-[0_20px_60px_rgba(29,29,28,0.06)] transition hover:border-black/14 hover:bg-white"
    >
      <p className="text-[11px] uppercase tracking-[0.24em] text-black/40">{label}</p>
      <div className="mt-4 flex items-end justify-between gap-4">
        <strong className="font-serif text-4xl font-semibold text-black/85">{value}</strong>
        <span className="max-w-[9rem] text-right text-xs leading-5 text-black/45">{note}</span>
      </div>
    </Component>
  )
}
