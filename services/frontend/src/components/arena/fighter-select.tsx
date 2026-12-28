'use client'

import { useMemo, useRef, useState } from 'react'
import { Search } from 'lucide-react'
import { searchFighters, type FighterLight } from '@/lib/fighters'
import { cn } from '@/lib/utils'

const MAX_RESULTS = 50

export function FighterSelect({
  id,
  label,
  corner,
  value,
  excludeId,
  fighters,
  onChange,
}: {
  id: string
  label: string
  corner: 'red' | 'blue'
  value: string
  excludeId: string
  fighters: FighterLight[]
  onChange: (id: string) => void
}) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [highlighted, setHighlighted] = useState(0)
  const input = useRef<HTMLInputElement>(null)
  const list = useRef<HTMLUListElement>(null)

  const selected = fighters.find((f) => f.id === value)
  const matches = useMemo(
    () => (open ? searchFighters(fighters, query).filter((f) => f.id !== excludeId) : []),
    [open, fighters, query, excludeId],
  )
  const visible = matches.slice(0, MAX_RESULTS)
  const listId = `${id}-list`

  function show() {
    if (open) return
    setQuery('')
    setHighlighted(0)
    setOpen(true)
  }

  function pick(fighter: FighterLight | undefined) {
    if (!fighter) return
    onChange(fighter.id)
    setOpen(false)
    input.current?.blur()
  }

  function highlight(index: number) {
    const next = Math.max(0, Math.min(visible.length - 1, index))
    setHighlighted(next)
    list.current?.children[next]?.scrollIntoView({ block: 'nearest' })
  }

  function onKeyDown(e: React.KeyboardEvent) {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault()
      if (open) highlight(highlighted + (e.key === 'ArrowDown' ? 1 : -1))
      else show()
    } else if (e.key === 'Enter' && open) {
      e.preventDefault()
      pick(visible[highlighted])
    } else if (e.key === 'Escape') {
      setOpen(false)
    }
  }

  return (
    <div>
      <label
        htmlFor={id}
        className={cn(
          'mb-2 flex items-center gap-2 font-display text-sm font-semibold uppercase tracking-[0.2em]',
          corner === 'red' ? 'text-red-corner' : 'text-blue-corner md:justify-end',
        )}
      >
        {label}
      </label>
      <div className="relative">
        <input
          ref={input}
          id={id}
          type="text"
          role="combobox"
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={open && visible[highlighted] ? `${id}-${visible[highlighted].id}` : undefined}
          autoComplete="off"
          spellCheck={false}
          value={open ? query : (selected?.name ?? '')}
          placeholder={open ? 'Digite nome, apelido ou categoria' : 'Buscar lutador'}
          onFocus={show}
          onClick={show}
          onBlur={() => setOpen(false)}
          onChange={(e) => {
            setOpen(true)
            setQuery(e.target.value)
            setHighlighted(0)
            list.current?.scrollTo({ top: 0 })
          }}
          onKeyDown={onKeyDown}
          className={cn(
            'w-full rounded-md border border-border border-l-4 bg-card py-3.5 pr-11 pl-4 font-display text-xl font-semibold uppercase tracking-wide placeholder:text-base placeholder:font-medium placeholder:normal-case placeholder:text-muted-foreground focus:border-foreground/40 focus:outline-none',
            corner === 'red' ? 'border-l-red-corner' : 'border-l-blue-corner',
          )}
        />
        <Search
          className="pointer-events-none absolute top-1/2 right-4 size-5 -translate-y-1/2 text-muted-foreground"
          aria-hidden="true"
        />

        {open && (
          // preventDefault no mousedown: clicar na lista nao tira o foco do campo antes da escolha.
          <div
            onMouseDown={(e) => e.preventDefault()}
            className="absolute inset-x-0 top-full z-30 mt-1 overflow-hidden rounded-md border border-border bg-popover shadow-xl shadow-black/50"
          >
            <ul ref={list} id={listId} role="listbox" aria-label={label} className="max-h-80 overflow-y-auto">
              {visible.map((f, i) => (
                <li
                  key={f.id}
                  id={`${id}-${f.id}`}
                  role="option"
                  aria-selected={f.id === value}
                  onMouseMove={() => i !== highlighted && setHighlighted(i)}
                  onClick={() => pick(f)}
                  className={cn(
                    'flex cursor-pointer items-center justify-between gap-3 border-b border-border/60 px-4 py-2.5 last:border-b-0',
                    i === highlighted && 'bg-secondary',
                  )}
                >
                  <span className="min-w-0">
                    <span className="block truncate font-display text-lg font-semibold uppercase leading-tight">{f.name}</span>
                    <span className="block truncate text-xs text-muted-foreground">
                      {[f.nickname && `“${f.nickname}”`, f.division, f.active ? null : 'Fora de atividade'].filter(Boolean).join(' · ')}
                    </span>
                  </span>
                  <span className="shrink-0 font-display text-base font-semibold tabular-nums text-muted-foreground">{f.record}</span>
                </li>
              ))}
            </ul>
            <p role="status" className={cn('px-4 text-xs text-muted-foreground', visible.length < matches.length || !visible.length ? 'py-2.5' : 'sr-only')}>
              {!matches.length
                ? 'Nenhum lutador encontrado. Confira o nome e tente de novo.'
                : visible.length < matches.length
                  ? `Mostrando ${visible.length} de ${matches.length.toLocaleString('pt-BR')}. Digite para filtrar.`
                  : `${matches.length} ${matches.length === 1 ? 'resultado' : 'resultados'}`}
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
