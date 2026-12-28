import type { Metadata } from 'next'
import { FighterCatalog } from '@/components/catalog/fighter-catalog'
import { PageHeading } from '@/components/page-heading'
import { getText } from '@/lib/i18n-server'

export async function generateMetadata(): Promise<Metadata> {
  const { meta } = await getText()
  return { title: meta.fightersTitle, description: meta.fightersDescription }
}

export default async function FightersPage({
  searchParams,
}: {
  searchParams: Promise<{ atleta?: string }>
}) {
  const { atleta } = await searchParams
  const t = await getText()

  return (
    <main className="mx-auto max-w-6xl px-5 py-12 md:py-16">
      <PageHeading
        eyebrow={t.catalog.eyebrow}
        title={t.catalog.title}
        description={t.catalog.description}
      />
      <FighterCatalog key={atleta} initialId={atleta} />
    </main>
  )
}
