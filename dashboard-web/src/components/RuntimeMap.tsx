import { CheckCircle2, CircleAlert, FileJson2, FileText, ListTree, LockKeyhole, ShieldCheck } from 'lucide-react'

import { StatusBadge } from '@/components/StatusBadge'
import type { RuntimeArchitecture, RuntimeContract, RuntimeEntry } from '@/types'

type RuntimeMapProps = {
  runtime?: RuntimeArchitecture
}

function statusTone(status: string) {
  if (status.includes('valid') || status.includes('available') || status.includes('generated') || status.includes('ready')) {
    return 'success' as const
  }
  if (status.includes('regenerate') || status.includes('attention')) {
    return 'warning' as const
  }
  return 'neutral' as const
}

function RuntimeRow({ entry }: { entry: RuntimeEntry }) {
  const Icon = entry.format.includes('Markdown') ? FileText : entry.format.includes('JSON') ? FileJson2 : ListTree

  return (
    <article className="rounded-[22px] border border-black/8 bg-[var(--paper-strong)] p-4">
      <div className="flex items-start justify-between gap-4">
        <div className="flex min-w-0 gap-3">
          <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-2xl bg-black/[0.04] text-black/55">
            <Icon className="h-4 w-4" />
          </span>
          <div className="min-w-0">
            <p className="text-sm font-medium text-black/78">{entry.label}</p>
            <p className="mt-1 text-xs leading-5 text-black/45">{entry.role}</p>
          </div>
        </div>
        <StatusBadge label={entry.status} tone={statusTone(entry.status)} />
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-2 text-[11px] uppercase tracking-[0.18em] text-black/40">
        <span>{entry.format}</span>
        <span className="h-1 w-1 rounded-full bg-black/20" />
        <span>{entry.location}</span>
        <span className="h-1 w-1 rounded-full bg-black/20" />
        <span>{entry.count} files</span>
      </div>
    </article>
  )
}

function ContractRow({ item }: { item: RuntimeContract }) {
  const tone = item.status === 'enforced' || item.status === 'active' || item.status === 'redacted' ? 'success' : 'neutral'

  return (
    <article className="rounded-[22px] border border-black/8 bg-white/66 p-4">
      <div className="flex items-start justify-between gap-4">
        <div className="flex min-w-0 gap-3">
          <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-2xl bg-black/[0.04] text-black/55">
            <LockKeyhole className="h-4 w-4" />
          </span>
          <div className="min-w-0">
            <p className="text-sm font-medium text-black/78">{item.label}</p>
            <p className="mt-1 text-xs leading-5 text-black/45">{item.description}</p>
          </div>
        </div>
        <StatusBadge label={item.status} tone={tone} />
      </div>
    </article>
  )
}

export function RuntimeMap({ runtime }: RuntimeMapProps) {
  if (!runtime) {
    return <div className="rounded-[24px] border border-dashed border-black/10 bg-black/[0.02] p-6 text-sm text-black/45">Runtime map unavailable.</div>
  }

  const DoctorIcon = runtime.doctor.ok ? CheckCircle2 : CircleAlert

  return (
    <div className="space-y-5">
      <div className="rounded-[24px] border border-black/8 bg-black/[0.025] p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <DoctorIcon className={runtime.doctor.ok ? 'h-5 w-5 text-emerald-700' : 'h-5 w-5 text-amber-700'} />
            <div>
              <p className="text-sm font-medium text-black/75">{runtime.doctor.ok ? 'Doctor clean' : 'Doctor needs review'}</p>
              <p className="text-xs text-black/42">
                {runtime.doctor.records} records, {runtime.doctor.issues} issues, {runtime.doctor.legacyDbFiles} legacy DB files
              </p>
            </div>
          </div>
          <StatusBadge label={runtime.doctor.ok ? 'local only' : 'check'} tone={runtime.doctor.ok ? 'success' : 'warning'} />
        </div>
      </div>

      <div className="rounded-[24px] border border-black/8 bg-[var(--paper-strong)] p-4">
        <div className="mb-4 flex items-center gap-3">
          <ShieldCheck className="h-5 w-5 text-emerald-700" />
          <div>
            <p className="text-sm font-medium text-black/75">Local browser contract</p>
            <p className="text-xs leading-5 text-black/42">
              The browser is a read-only read model over local files, not a hosted sync surface or database admin panel.
            </p>
          </div>
        </div>
        <div className="grid gap-3 lg:grid-cols-2">
          {runtime.browserContract.map((item) => (
            <ContractRow key={item.id} item={item} />
          ))}
        </div>
      </div>

      <div className="grid gap-3 lg:grid-cols-2">
        {runtime.sourceOfTruth.map((entry) => (
          <RuntimeRow key={entry.id} entry={entry} />
        ))}
      </div>

      <div className="grid gap-3 lg:grid-cols-2">
        {runtime.serviceFiles.map((entry) => (
          <RuntimeRow key={entry.id} entry={entry} />
        ))}
      </div>
    </div>
  )
}
