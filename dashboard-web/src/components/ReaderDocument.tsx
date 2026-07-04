import { Code2, ListTree } from 'lucide-react'

import { cn } from '@/lib/utils'

type ReaderDocumentProps = {
  content: string
}

type HeadingBlock = {
  type: 'heading'
  level: 1 | 2 | 3
  text: string
  id: string
}

type ParagraphBlock = {
  type: 'paragraph' | 'quote'
  text: string
}

type ListBlock = {
  type: 'list'
  ordered: boolean
  items: string[]
}

type CodeBlock = {
  type: 'code'
  text: string
}

type Block = HeadingBlock | ParagraphBlock | ListBlock | CodeBlock

export function ReaderDocument({ content }: ReaderDocumentProps) {
  const blocks = parseReaderBlocks(content)
  const headings = blocks.filter((block): block is HeadingBlock => block.type === 'heading')

  if (!content.trim()) {
    return <p className="text-sm leading-7 text-black/48">This document has no readable content yet.</p>
  }

  return (
    <div className="grid gap-5 xl:grid-cols-[15rem_minmax(0,1fr)]">
      <aside className="rounded-[20px] border border-black/8 bg-[var(--paper-strong)] p-4 xl:sticky xl:top-6 xl:self-start">
        <div className="flex items-center gap-2 text-[11px] uppercase tracking-[0.2em] text-black/36">
          <ListTree className="h-3.5 w-3.5" />
          <span>Internal links</span>
        </div>
        {headings.length ? (
          <nav className="mt-4 space-y-1">
            {headings.slice(0, 12).map((heading) => (
              <a
                key={heading.id}
                href={`#${heading.id}`}
                className={cn(
                  'block rounded-xl px-3 py-2 text-sm leading-5 text-black/58 transition hover:bg-black/[0.04] hover:text-black/78',
                  heading.level === 3 && 'pl-6 text-xs text-black/45',
                )}
              >
                {heading.text}
              </a>
            ))}
          </nav>
        ) : (
          <p className="mt-4 text-sm leading-6 text-black/45">No headings found. The reader keeps this as a clean note.</p>
        )}
      </aside>

      <article className="min-w-0 rounded-[24px] border border-black/8 bg-white/82 px-5 py-6">
        <div className="mx-auto max-w-3xl space-y-5">
          {blocks.map((block, index) => (
            <ReaderBlock key={`${block.type}-${index}`} block={block} />
          ))}
        </div>
      </article>
    </div>
  )
}

function ReaderBlock({ block }: { block: Block }) {
  if (block.type === 'heading') {
    const Tag = block.level === 1 ? 'h2' : block.level === 2 ? 'h3' : 'h4'
    return (
      <Tag id={block.id} className={cn('scroll-mt-8 font-serif text-black/86', block.level === 1 ? 'text-3xl' : block.level === 2 ? 'text-2xl' : 'text-xl')}>
        {block.text}
      </Tag>
    )
  }

  if (block.type === 'quote') {
    return <blockquote className="border-l-2 border-black/18 pl-4 text-base leading-8 text-black/58">{renderInline(block.text)}</blockquote>
  }

  if (block.type === 'list') {
    const Tag = block.ordered ? 'ol' : 'ul'
    return (
      <Tag className={cn('space-y-2 text-base leading-7 text-black/68', block.ordered ? 'list-decimal pl-6' : 'list-disc pl-5')}>
        {block.items.map((item, index) => (
          <li key={`${item}-${index}`}>{renderInline(item)}</li>
        ))}
      </Tag>
    )
  }

  if (block.type === 'code') {
    return (
      <details className="rounded-[18px] border border-black/8 bg-black/[0.025] p-4">
        <summary className="flex cursor-pointer list-none items-center gap-2 text-sm font-medium text-black/58">
          <Code2 className="h-4 w-4" />
          Technical block folded by reader mode
        </summary>
        <pre className="mt-4 max-h-72 overflow-auto whitespace-pre-wrap rounded-xl bg-white/80 p-4 font-mono text-xs leading-6 text-black/62">
          {block.text}
        </pre>
      </details>
    )
  }

  return <p className="text-base leading-8 text-black/68">{renderInline(block.text)}</p>
}

function parseReaderBlocks(content: string): Block[] {
  const lines = content.replace(/\r\n/g, '\n').split('\n')
  const blocks: Block[] = []
  const headingCounts = new Map<string, number>()
  let index = 0

  while (index < lines.length) {
    const rawLine = lines[index]
    const line = rawLine.trim()

    if (!line) {
      index += 1
      continue
    }

    if (line.startsWith('```')) {
      const codeLines: string[] = []
      index += 1
      while (index < lines.length && !lines[index].trim().startsWith('```')) {
        codeLines.push(lines[index])
        index += 1
      }
      blocks.push({ type: 'code', text: codeLines.join('\n').trim() })
      index += 1
      continue
    }

    const heading = /^(#{1,3})\s+(.+)$/.exec(line)
    if (heading) {
      const text = cleanInlineMarkdown(heading[2])
      blocks.push({
        type: 'heading',
        level: heading[1].length as 1 | 2 | 3,
        text,
        id: uniqueSlug(text, headingCounts),
      })
      index += 1
      continue
    }

    const unordered = /^[-*]\s+(.+)$/.exec(line)
    const ordered = /^\d+[.)]\s+(.+)$/.exec(line)
    if (unordered || ordered) {
      const items: string[] = []
      const isOrdered = Boolean(ordered)
      while (index < lines.length) {
        const current = lines[index].trim()
        const match = isOrdered ? /^\d+[.)]\s+(.+)$/.exec(current) : /^[-*]\s+(.+)$/.exec(current)
        if (!match) {
          break
        }
        items.push(cleanInlineMarkdown(match[1]))
        index += 1
      }
      blocks.push({ type: 'list', ordered: isOrdered, items })
      continue
    }

    if (line.startsWith('>')) {
      const quoteLines: string[] = []
      while (index < lines.length && lines[index].trim().startsWith('>')) {
        quoteLines.push(lines[index].trim().replace(/^>\s?/, ''))
        index += 1
      }
      blocks.push({ type: 'quote', text: cleanInlineMarkdown(quoteLines.join(' ')) })
      continue
    }

    const paragraphLines: string[] = []
    while (index < lines.length) {
      const current = lines[index].trim()
      if (!current || current.startsWith('```') || /^(#{1,3})\s+/.test(current) || /^[-*]\s+/.test(current) || /^\d+[.)]\s+/.test(current)) {
        break
      }
      paragraphLines.push(current)
      index += 1
    }
    blocks.push({ type: 'paragraph', text: cleanInlineMarkdown(paragraphLines.join(' ')) })
  }

  return blocks
}

function cleanInlineMarkdown(value: string) {
  return value
    .replace(/`([^`]+)`/g, '$1')
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/\*([^*]+)\*/g, '$1')
    .replace(/__([^_]+)__/g, '$1')
    .replace(/_([^_]+)_/g, '$1')
    .trim()
}

function renderInline(text: string) {
  const parts: Array<string | JSX.Element> = []
  const linkPattern = /\[([^\]]+)\]\(([^)]+)\)/g
  let cursor = 0
  let match: RegExpExecArray | null

  while ((match = linkPattern.exec(text)) !== null) {
    if (match.index > cursor) {
      parts.push(text.slice(cursor, match.index))
    }
    const href = match[2]
    const isExternal = /^https?:\/\//i.test(href)
    parts.push(
      <a
        key={`${href}-${match.index}`}
        href={href}
        target={isExternal ? '_blank' : undefined}
        rel={isExternal ? 'noreferrer' : undefined}
        className="font-medium text-black/82 underline decoration-black/18 underline-offset-4 hover:decoration-black/45"
      >
        {match[1]}
      </a>,
    )
    cursor = match.index + match[0].length
  }

  if (cursor < text.length) {
    parts.push(text.slice(cursor))
  }

  return parts.length ? parts : text
}

function uniqueSlug(value: string, counts: Map<string, number>) {
  const base = value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '') || 'section'
  const next = (counts.get(base) ?? 0) + 1
  counts.set(base, next)
  return next === 1 ? base : `${base}-${next}`
}
