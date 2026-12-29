import Link from 'next/link'
import { getText } from '@/lib/i18n-server'

export async function SiteFooter() {
  const t = await getText()

  return (
    <footer className="border-t border-border/70">
      <div className="mx-auto flex max-w-6xl flex-col gap-4 px-5 py-8 text-sm text-muted-foreground md:flex-row md:items-center md:justify-between">
        <p>
          <span className="font-display font-bold uppercase tracking-wide text-foreground">Combat Analytics Hub</span>
          <span className="ml-3">{t.footer.tagline}</span>
        </p>
        <nav aria-label={t.nav.footer} className="flex gap-5">
          <Link href="/arena" className="hover:text-foreground">
            {t.footer.arena}
          </Link>
          <Link href="/lutadores" className="hover:text-foreground">
            {t.footer.fighters}
          </Link>
        </nav>
      </div>
    </footer>
  )
}
