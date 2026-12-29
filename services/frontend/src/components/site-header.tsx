'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { LanguageToggle, useText } from '@/components/language'
import { cn } from '@/lib/utils'

const links = [
  { href: '/', key: 'home' },
  { href: '/arena', key: 'arena' },
  { href: '/lutadores', key: 'fighters' },
] as const

export function SiteHeader() {
  const pathname = usePathname()
  const { nav } = useText()

  return (
    <header className="sticky top-0 z-40 border-b border-border/70 bg-background/85 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
        <Link href="/" className="flex items-center gap-2.5" aria-label={nav.homeLabel}>
          <span aria-hidden="true" className="flex h-7 items-center gap-0.5">
            <span className="h-full w-1.5 rounded-sm bg-red-corner" />
            <span className="h-full w-1.5 rounded-sm bg-blue-corner" />
          </span>
          <span className="hidden whitespace-nowrap font-display text-xl font-bold uppercase tracking-wide sm:inline">Combat Analytics Hub</span>
        </Link>

        <div className="flex items-center gap-2 sm:gap-4">
          <nav aria-label={nav.main}>
            <ul className="flex items-center gap-1">
              {links.map((link) => {
                const active = link.href === '/' ? pathname === '/' : pathname.startsWith(link.href)
                return (
                  <li key={link.href}>
                    <Link
                      href={link.href}
                      aria-current={active ? 'page' : undefined}
                      className={cn(
                        'relative px-2 py-2 sm:px-3 font-display text-sm font-semibold uppercase tracking-wider transition-colors',
                        active ? 'text-foreground' : 'text-muted-foreground hover:text-foreground',
                      )}
                    >
                      {nav[link.key]}
                      {active && (
                        <span
                          aria-hidden="true"
                          className="absolute inset-x-2 -bottom-[17px] h-0.5 bg-red-corner"
                        />
                      )}
                    </Link>
                  </li>
                )
              })}
            </ul>
          </nav>
          <LanguageToggle />
        </div>
      </div>
    </header>
  )
}
