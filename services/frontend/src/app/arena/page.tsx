import type { Metadata } from 'next'
import { Arena } from '@/components/arena/arena'
import { PageHeading } from '@/components/page-heading'
import { getText } from '@/lib/i18n-server'

export async function generateMetadata(): Promise<Metadata> {
  const { meta } = await getText()
  return { title: meta.arenaTitle, description: meta.arenaDescription }
}

export default async function ArenaPage({
  searchParams,
}: {
  searchParams: Promise<{ vermelho?: string; azul?: string }>
}) {
  const { vermelho, azul } = await searchParams
  const t = await getText()

  return (
    <main className="mx-auto max-w-6xl px-5 py-12 md:py-16">
      <PageHeading
        eyebrow={t.arena.eyebrow}
        title={t.arena.title}
        description={t.arena.description}
      />
      <Arena initialRedId={vermelho} initialBlueId={azul === vermelho ? undefined : azul} />
    </main>
  )
}
