'use client'

import { createContext, useContext } from 'react'
import { useRouter } from 'next/navigation'
import { LANG_COOKIE, dictionaries, type Lang } from '@/lib/i18n'
import { cn } from '@/lib/utils'

const LanguageContext = createContext<Lang>('en')

export function LanguageProvider({ lang, children }: { lang: Lang; children: React.ReactNode }) {
  return <LanguageContext value={lang}>{children}</LanguageContext>
}

export function useLang() {
  return useContext(LanguageContext)
}

export function useText() {
  return dictionaries[useLang()]
}

function remember(lang: Lang) {
  document.cookie = `${LANG_COOKIE}=${lang}; path=/; max-age=31536000; samesite=lax`
}

const OPTIONS: { lang: Lang; label: string; name: string }[] = [
  { lang: 'en', label: 'EN', name: 'English' },
  { lang: 'pt', label: 'PT', name: 'Português' },
]

export function LanguageToggle() {
  const current = useLang()
  const t = useText()
  const router = useRouter()

  function choose(lang: Lang) {
    remember(lang)
    // O servidor refaz a pagina na outra lingua; a luta montada na tela continua.
    router.refresh()
  }

  return (
    <div role="group" aria-label={t.nav.language} className="flex overflow-hidden rounded-md border border-border">
      {OPTIONS.map((o) => (
        <button
          key={o.lang}
          type="button"
          lang={o.lang}
          aria-label={o.name}
          aria-pressed={o.lang === current}
          onClick={() => choose(o.lang)}
          className={cn(
            'px-2 py-1.5 font-display text-sm font-semibold tracking-wider transition-colors sm:px-2.5',
            o.lang === current ? 'bg-foreground text-background' : 'text-muted-foreground hover:text-foreground',
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  )
}
