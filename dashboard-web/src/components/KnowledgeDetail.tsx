import { ArrowUpRight, BookOpenText, ScrollText } from 'lucide-react'

import { ReaderDocument } from '@/components/ReaderDocument'
import { ScopeBadge } from '@/components/ScopeBadge'
import { SectionFrame } from '@/components/SectionFrame'
import { compactPath } from '@/lib/utils'
import type { KnowledgeContent, KnowledgeItem } from '@/types'

type KnowledgeDetailProps = {
  item: KnowledgeContent | null
  relatedItems?: KnowledgeItem[]
  onSelectRelated?: (item: KnowledgeItem) => void
}

export function KnowledgeDetail({ item, relatedItems = [], onSelectRelated }: KnowledgeDetailProps) {
  if (!item) {
    return (
      <SectionFrame
        eyebrow="Reader"
        title="No document selected"
        subtitle="Pick a document to read the clean view, outline, and related context."
      >
        <div className="rounded-[24px] border border-dashed border-black/10 bg-black/[0.02] p-8 text-sm text-black/45">
          The knowledge hub stays read-only and only exposes approved local content.
        </div>
      </SectionFrame>
    )
  }

  return (
    <SectionFrame eyebrow="Reader" title={item.title} subtitle="Clean reading mode from the approved knowledge sources.">
      <div className="flex flex-wrap items-center gap-2">
        <ScopeBadge scope={item.scope} source={item.source} />
        <span className="rounded-full bg-black/[0.04] px-2.5 py-1 text-[11px] uppercase tracking-[0.18em] text-black/42">
          {item.kind}
        </span>
      </div>
      <div className="mt-5 grid gap-4 md:grid-cols-2">
        <div className="rounded-[24px] border border-black/8 bg-[var(--paper-strong)] p-5">
          <div className="flex items-center gap-2 text-[11px] uppercase tracking-[0.2em] text-black/35">
            <BookOpenText className="h-3.5 w-3.5" />
            <span>Metadata</span>
          </div>
          <dl className="mt-4 space-y-3 text-sm text-black/60">
            <div>
              <dt className="text-[11px] uppercase tracking-[0.2em] text-black/35">Path</dt>
              <dd className="mt-1 break-all">{item.path}</dd>
            </div>
            <div>
              <dt className="text-[11px] uppercase tracking-[0.2em] text-black/35">Updated</dt>
              <dd className="mt-1">{new Date(item.updatedAt).toLocaleString('en-US')}</dd>
            </div>
          </dl>
        </div>
        <div className="rounded-[24px] border border-black/8 bg-[var(--paper-strong)] p-5">
          <div className="flex items-center gap-2 text-[11px] uppercase tracking-[0.2em] text-black/35">
            <BookOpenText className="h-3.5 w-3.5" />
            <span>Tags</span>
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            {item.tags.map((tag) => (
              <span key={tag} className="rounded-full bg-black/[0.04] px-2.5 py-1 text-[11px] uppercase tracking-[0.18em] text-black/42">
                {tag}
              </span>
            ))}
          </div>
        </div>
      </div>

      {relatedItems.length ? (
        <div className="mt-5 rounded-[24px] border border-black/8 bg-[var(--paper-strong)] p-5">
          <div className="mb-4 flex items-center gap-2 text-[11px] uppercase tracking-[0.2em] text-black/35">
            <ArrowUpRight className="h-3.5 w-3.5" />
            <span>Related context</span>
          </div>
          <div className="grid gap-3 md:grid-cols-2">
            {relatedItems.slice(0, 4).map((related) => (
              <button
                key={related.id}
                type="button"
                onClick={() => onSelectRelated?.(related)}
                className="rounded-[18px] border border-black/8 bg-white/70 p-4 text-left transition hover:border-black/15 hover:bg-white"
              >
                <p className="text-sm font-medium text-black/72">{related.title}</p>
                <p className="mt-1 text-xs uppercase tracking-[0.14em] text-black/35">{compactPath(related.path)}</p>
              </button>
            ))}
          </div>
        </div>
      ) : null}

      <div className="mt-5">
        <div className="mb-4 flex items-center gap-2 text-[11px] uppercase tracking-[0.2em] text-black/35">
          <ScrollText className="h-3.5 w-3.5" />
          <span>Readable content</span>
        </div>
        <ReaderDocument content={item.content} />
      </div>
    </SectionFrame>
  )
}
