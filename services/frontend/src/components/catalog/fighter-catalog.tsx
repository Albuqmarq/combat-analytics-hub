'use client'

import { useEffect, useRef, useState } from 'react'
import { Search } from 'lucide-react'
import { useText } from '@/components/language'
import { divisionLabel } from '@/lib/i18n'
import { listFighters, getFighter, type Fighter, type FighterLight } from '@/lib/fighters'
import { cn } from '@/lib/utils'
import { FighterProfile } from './fighter-profile'

export function FighterCatalog({ initialId }: { initialId?: string }) {
  const t = useText()
  const [query, setQuery] = useState('')
  const [activeOnly, setActiveOnly] = useState(true)
  const [total, setTotal] = useState(0)
  const [list, setList] = useState<FighterLight[]>([])
  const [selected, setSelected] = useState<Fighter | null>(null)
  const [selectedId, setSelectedId] = useState<string | null>(initialId ?? null)
  const [error, setError] = useState<'profile' | 'list' | null>(null)
  const debounce = useRef<ReturnType<typeof setTimeout> | null>(null)

  function loadDetail(id: string) {
    setSelectedId(id)
    getFighter(id).then(setSelected).catch(() => setError('profile'))
  }

  // Abre no atleta pedido na URL ou no primeiro da lista.
  useEffect(() => {
    if (!initialId) return
    getFighter(initialId).then(setSelected).catch(() => setError('profile'))
  }, [initialId])

  // Busca no backend (com espera curta enquanto a pessoa digita).
  useEffect(() => {
    if (debounce.current) clearTimeout(debounce.current)
    let stale = false
    debounce.current = setTimeout(() => {
      listFighters({ search: query, activeOnly, limit: 200 })
        .then(({ items, total }) => {
          if (stale) return
          setError(null)
          setList(items)
          setTotal(total)
          setSelectedId((current) => {
            if (!current && items[0]) loadDetail(items[0].id)
            return current
          })
        })
        .catch(() => !stale && setError('list'))
    }, query ? 300 : 0)
    return () => {
      stale = true
      if (debounce.current) clearTimeout(debounce.current)
    }
  }, [query, activeOnly])

  return (
    <div className="grid gap-6 lg:grid-cols-[340px_1fr]">
      <aside aria-label={t.catalog.list} className="flex flex-col overflow-hidden rounded-md border border-border bg-card">
        <div className="border-b border-border p-3">
          <label htmlFor="fighter-search" className="sr-only">{t.catalog.search}</label>
          <div className="relative">
            <Search className="absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden="true" />
            <input
              id="fighter-search"
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t.catalog.placeholder}
              className="w-full rounded-md border border-border bg-background py-2.5 pr-3 pl-9 text-sm placeholder:text-muted-foreground focus:border-foreground/40 focus:outline-none"
            />
          </div>
          <p className="mt-2 px-1 text-xs text-muted-foreground" aria-live="polite">
            {total.toLocaleString(t.locale)} {t.catalog.count(total)}
            {total > list.length && t.catalog.top(list.length)}
          </p>
          <label className="mt-2 flex cursor-pointer items-center gap-2 px-1 text-sm">
            <input
              type="checkbox"
              checked={activeOnly}
              onChange={(e) => setActiveOnly(e.target.checked)}
              className="size-4 accent-red-corner"
            />
            {t.catalog.activeOnly}
          </label>
        </div>

        <ul className="max-h-80 overflow-y-auto lg:max-h-[620px]">
          {list.map((f) => {
            const active = f.id === selectedId
            return (
              <li key={f.id}>
                <button
                  type="button"
                  onClick={() => loadDetail(f.id)}
                  aria-current={active ? 'true' : undefined}
                  className={cn(
                    'flex w-full items-center justify-between gap-3 border-b border-border/60 border-l-2 px-4 py-3 text-left transition-colors',
                    active ? 'border-l-red-corner bg-secondary' : 'border-l-transparent hover:bg-secondary/60',
                  )}
                >
                  <span className="min-w-0">
                    <span className="block truncate font-display text-lg font-semibold uppercase leading-tight">{f.name}</span>
                    <span className="block text-xs text-muted-foreground">{divisionLabel(t, f.division)}</span>
                  </span>
                  <span className="shrink-0 font-display text-base font-semibold tabular-nums text-muted-foreground">{f.record}</span>
                </button>
              </li>
            )
          })}
          {list.length === 0 && (
            <li className="px-4 py-10 text-center text-sm text-muted-foreground">
              {t.catalog.empty}
            </li>
          )}
        </ul>
      </aside>

      {error && !selected ? (
        <p role="alert" className="rounded-md border border-destructive/60 bg-destructive/10 p-6 text-sm">{t.catalog.errors[error]}</p>
      ) : selected ? (
        <FighterProfile fighter={selected} />
      ) : (
        <div className="rounded-md border border-border bg-card p-10 text-center text-sm text-muted-foreground" aria-busy="true">
          {t.catalog.loading}
        </div>
      )}
    </div>
  )
}
