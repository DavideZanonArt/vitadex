import { useCallback, useEffect, useRef } from 'react'
import { BookOpenText, FileText, FolderClock, Search } from 'lucide-react'

import { KnowledgeDetail } from '@/components/KnowledgeDetail'
import { KnowledgeList } from '@/components/KnowledgeList'
import { MetricCard } from '@/components/MetricCard'
import { SectionFrame } from '@/components/SectionFrame'
import { useOpsStore } from '@/store/useOpsStore'
import type { KnowledgeItem } from '@/types'

const scopes = ['all', 'public', 'personal'] as const
const sources = ['all', 'docs', 'memory', 'workspace'] as const

export default function KnowledgePage() {
  const readerRef = useRef<HTMLDivElement>(null)
  const libraryRef = useRef<HTMLDivElement>(null)
  const knowledgeSnapshot = useOpsStore((state) => state.knowledgeSnapshot)
  const knowledgeItems = useOpsStore((state) => state.knowledgeItems)
  const selectedKnowledgeItem = useOpsStore((state) => state.selectedKnowledgeItem)
  const knowledgeFilters = useOpsStore((state) => state.knowledgeFilters)
  const setKnowledgeFilters = useOpsStore((state) => state.setKnowledgeFilters)
  const refreshKnowledgeSnapshot = useOpsStore((state) => state.refreshKnowledgeSnapshot)
  const refreshKnowledgeItems = useOpsStore((state) => state.refreshKnowledgeItems)
  const selectKnowledgeItem = useOpsStore((state) => state.selectKnowledgeItem)

  useEffect(() => {
    void refreshKnowledgeSnapshot()
  }, [refreshKnowledgeSnapshot])

  useEffect(() => {
    void refreshKnowledgeItems()
  }, [knowledgeFilters.scope, knowledgeFilters.search, knowledgeFilters.source, refreshKnowledgeItems])

  const visibleSelectedKnowledgeItem =
    selectedKnowledgeItem && knowledgeItems.some((item) => item.id === selectedKnowledgeItem.id) ? selectedKnowledgeItem : null

  useEffect(() => {
    if (!visibleSelectedKnowledgeItem && knowledgeItems.length > 0) {
      void selectKnowledgeItem(knowledgeItems[0].id)
    }
  }, [knowledgeItems, selectKnowledgeItem, visibleSelectedKnowledgeItem])

  const counts = knowledgeSnapshot?.health.counts
  const architectureLanes = [
    {
      key: 'docs',
      title: 'Operating model',
      description: 'Public-safe docs explain the product rules, workflows, and architecture.',
      count: counts?.public ?? 0,
      items: knowledgeSnapshot?.mainDocs ?? [],
      icon: BookOpenText,
    },
    {
      key: 'memory',
      title: 'Personal memory',
      description: 'Private memory captures durable context, preferences, decisions, and constraints.',
      count: counts?.memory ?? 0,
      items: knowledgeSnapshot?.personalContext ?? [],
      icon: FileText,
    },
    {
      key: 'workspace',
      title: 'Current life stream',
      description: 'Workspace notes and outputs show what is actively being populated now.',
      count: counts?.workspace ?? 0,
      items: knowledgeSnapshot?.recentWorkspaceFiles ?? [],
      icon: FolderClock,
    },
  ]
  const relatedKnowledgeItems = visibleSelectedKnowledgeItem
    ? knowledgeItems
        .filter((item) => item.id !== visibleSelectedKnowledgeItem.id)
        .map((item) => ({
          item,
          score: relatedScore(visibleSelectedKnowledgeItem, item),
        }))
        .filter(({ score }) => score > 0)
        .sort((a, b) => b.score - a.score)
        .map(({ item }) => item)
    : []
  const scrollToReader = useCallback(() => {
    window.requestAnimationFrame(() => {
      readerRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    })
  }, [])
  const scrollToLibrary = useCallback(() => {
    window.requestAnimationFrame(() => {
      libraryRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    })
  }, [])
  const openKnowledgeItem = useCallback(
    async (item: KnowledgeItem) => {
      await selectKnowledgeItem(item.id)
      scrollToReader()
    },
    [scrollToReader, selectKnowledgeItem],
  )
  const filterKnowledge = useCallback(
    (filters: Partial<typeof knowledgeFilters>) => {
      setKnowledgeFilters(filters)
      scrollToLibrary()
    },
    [scrollToLibrary, setKnowledgeFilters],
  )

  return (
    <div className="space-y-6">
      <section className="rounded-[32px] border border-black/8 bg-white/88 px-6 py-7 shadow-[0_28px_80px_rgba(30,29,27,0.07)]">
        <p className="text-[11px] uppercase tracking-[0.26em] text-black/35">Life map</p>
        <div className="mt-4 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="font-serif text-4xl text-black/85">Everything that matters, readable over time.</h2>
            <p className="mt-3 max-w-2xl text-sm leading-7 text-black/48">
              A read-only view of the operating model, private memory, and current workspace so the system becomes a clear
              narrative instead of a pile of files.
            </p>
          </div>
          <p className="max-w-xs text-sm leading-6 text-black/45">
            {knowledgeSnapshot?.health.personalAvailable
              ? 'Private roots are connected locally. Public code stays data-free.'
              : 'Private roots are unavailable, showing the public model only.'}
          </p>
        </div>
      </section>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Total signals"
          value={counts?.total ?? 0}
          note="Approved files currently readable."
          onClick={() => filterKnowledge({ scope: 'all', source: 'all', search: '' })}
        />
        <MetricCard
          label="Public model"
          value={counts?.public ?? 0}
          note="Safe docs and workflows."
          onClick={() => filterKnowledge({ scope: 'public', source: 'docs', search: '' })}
        />
        <MetricCard
          label="Memory"
          value={counts?.memory ?? 0}
          note="Private durable context."
          onClick={() => filterKnowledge({ scope: 'personal', source: 'memory', search: '' })}
        />
        <MetricCard
          label="Workspace"
          value={counts?.workspace ?? 0}
          note="Current notes and outputs."
          onClick={() => filterKnowledge({ scope: 'personal', source: 'workspace', search: '' })}
        />
      </div>

      <SectionFrame
        eyebrow="Architecture"
        title="How the personal system is organized"
        subtitle="Start from the layers, then open the documents that explain or populate each layer."
      >
        <div className="grid gap-4 lg:grid-cols-3">
          {architectureLanes.map(({ key, title, description, count, items, icon: Icon }) => (
            <article key={key} className="rounded-[24px] border border-black/8 bg-[var(--paper-strong)] p-5">
              <div className="flex items-start justify-between gap-4">
                <div className="flex items-center gap-3">
                  <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-white text-black/60 shadow-sm">
                    <Icon className="h-4 w-4" />
                  </span>
                  <div>
                    <h3 className="text-base font-medium text-black/78">{title}</h3>
                    <p className="text-xs uppercase tracking-[0.16em] text-black/35">{count} items</p>
                  </div>
                </div>
              </div>
              <p className="mt-4 text-sm leading-6 text-black/50">{description}</p>
              <div className="mt-5 space-y-2">
                {items.slice(0, 3).map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    aria-label={`Open layer item: ${item.title}`}
                    onClick={() => void openKnowledgeItem(item)}
                    className="block w-full rounded-2xl border border-black/6 bg-white/64 px-3 py-3 text-left text-sm text-black/62 transition hover:border-black/14 hover:text-black/80"
                  >
                    {item.title}
                  </button>
                ))}
                {!items.length ? <p className="text-sm leading-6 text-black/42">Nothing indexed in this layer yet.</p> : null}
              </div>
            </article>
          ))}
        </div>
      </SectionFrame>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,0.92fr)_minmax(0,1.08fr)]">
        <div ref={libraryRef}>
          <SectionFrame
            eyebrow="Library"
            title="Browse the approved reading list"
            subtitle="Use this when you want to move from the map into the full local index."
          >
            <div className="mb-5 space-y-3">
              <label className="flex items-center gap-3 rounded-2xl border border-black/10 bg-[var(--paper-strong)] px-4 py-3 text-sm text-black/58 transition focus-within:border-black/20">
                <Search className="h-4 w-4 text-black/30" />
                <input
                  value={knowledgeFilters.search}
                  onChange={(event) => setKnowledgeFilters({ search: event.target.value })}
                  placeholder="Search title, preview, path, or tag"
                  className="min-w-0 flex-1 bg-transparent outline-none placeholder:text-black/34"
                />
              </label>
              <div className="grid gap-3 md:grid-cols-2">
                <select
                  value={knowledgeFilters.scope}
                  onChange={(event) => setKnowledgeFilters({ scope: event.target.value as typeof knowledgeFilters.scope })}
                  className="rounded-2xl border border-black/10 bg-[var(--paper-strong)] px-4 py-3 text-sm outline-none"
                >
                  {scopes.map((scope) => (
                    <option key={scope} value={scope}>
                      {scope === 'all' ? 'All scopes' : scope}
                    </option>
                  ))}
                </select>
                <select
                  value={knowledgeFilters.source}
                  onChange={(event) => setKnowledgeFilters({ source: event.target.value as typeof knowledgeFilters.source })}
                  className="rounded-2xl border border-black/10 bg-[var(--paper-strong)] px-4 py-3 text-sm outline-none"
                >
                  {sources.map((source) => (
                    <option key={source} value={source}>
                      {source === 'all' ? 'All sources' : source}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <KnowledgeList
              items={knowledgeItems}
              selectedId={visibleSelectedKnowledgeItem?.id}
              emptyLabel="No knowledge item matches the current filters."
              onSelect={(item) => void openKnowledgeItem(item)}
            />
          </SectionFrame>
        </div>

        <div ref={readerRef}>
          <KnowledgeDetail
            item={visibleSelectedKnowledgeItem}
            relatedItems={relatedKnowledgeItems}
            onSelectRelated={(item) => void openKnowledgeItem(item)}
          />
        </div>
      </div>
    </div>
  )
}

function relatedScore(selected: KnowledgeItem, candidate: KnowledgeItem) {
  const selectedTags = new Set(selected.tags)
  const tagMatches = candidate.tags.filter((tag) => selectedTags.has(tag)).length
  const sourceMatch = candidate.source === selected.source ? 2 : 0
  const scopeMatch = candidate.scope === selected.scope ? 1 : 0

  return tagMatches + sourceMatch + scopeMatch
}
