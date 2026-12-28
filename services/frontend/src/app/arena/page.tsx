import type { Metadata } from 'next'
import { Arena } from '@/components/arena/arena'
import { PageHeading } from '@/components/page-heading'

export const metadata: Metadata = {
  title: 'Arena | Combat Hub',
  description: 'Escolha dois lutadores, compare os números e veja quem leva a melhor.',
}

export default async function ArenaPage({
  searchParams,
}: {
  searchParams: Promise<{ vermelho?: string; azul?: string }>
}) {
  const { vermelho, azul } = await searchParams

  return (
    <main className="mx-auto max-w-6xl px-5 py-12 md:py-16">
      <PageHeading
        eyebrow="Arena de simulação"
        title="Monte a luta"
        description="Busque dois lutadores, compare os números e veja quem tem mais chance de vencer."
      />
      <Arena initialRedId={vermelho} initialBlueId={azul === vermelho ? undefined : azul} />
    </main>
  )
}
