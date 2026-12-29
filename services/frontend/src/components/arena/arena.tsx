'use client'

import { useEffect, useState } from 'react'
import { listFighters, getFighter, type Fighter, type FighterLight } from '@/lib/fighters'
import { predictFight, type Prediction, type PredictionMode } from '@/lib/predict'
import { useText } from '@/components/language'
import { StyleRadar } from '@/components/style-radar'
import { FightWeight } from './fight-weight'
import { FighterSelect } from './fighter-select'
import { ModeToggle } from './mode-toggle'
import { TaleOfTheTape } from './tale-of-the-tape'
import { PredictionResult } from './prediction-result'

type ArenaError = 'list' | 'fighter' | 'verdict'

function loadCorner(id: string, set: (f: Fighter) => void, setError: (error: ArenaError) => void) {
  if (!id) return
  let stale = false
  getFighter(id)
    .then((f) => { if (!stale) set(f) })
    .catch(() => { if (!stale) setError('fighter') })
  return () => { stale = true }
}

export function Arena({ initialRedId, initialBlueId }: { initialRedId?: string; initialBlueId?: string }) {
  const { arena: t } = useText()
  const [mode, setMode] = useState<PredictionMode>('absoluto')
  const [list, setList] = useState<FighterLight[]>([])
  const [redId, setRedId] = useState(initialRedId ?? '')
  const [blueId, setBlueId] = useState(initialBlueId ?? '')
  const [red, setRed] = useState<Fighter | null>(null)
  const [blue, setBlue] = useState<Fighter | null>(null)
  const [prediction, setPrediction] = useState<Prediction | null>(null)
  const [predicting, setPredicting] = useState(false)
  const [error, setError] = useState<ArenaError | null>(null)

  // Comeca com quem esta em atividade. Sem atleta na URL, comeca com os dois
  // melhores ratings da mesma categoria: uma luta que poderia acontecer.
  useEffect(() => {
    listFighters()
      .then(({ items }) => {
        setList(items)
        const first = items.find((f) => f.id === initialRedId) ?? items.find((f) => f.id !== initialBlueId)
        const redPick = initialRedId ?? first?.id ?? ''
        const division = first?.division
        const second = items.find((f) => f.id !== redPick && f.division === division) ?? items.find((f) => f.id !== redPick)
        setRedId(redPick)
        setBlueId(initialBlueId ?? second?.id ?? '')
      })
      .catch(() => setError('list'))
      // Depois entram tambem os aposentados, para a busca achar qualquer atleta do catalogo.
      .then(() => listFighters({ activeOnly: false }))
      .then(({ items }) => setList(items))
      .catch(() => {})
  }, [initialRedId, initialBlueId])

  // Perfis completos dos dois cantos (buscados sob demanda). O `stale` evita que uma
  // resposta atrasada troque o atleta ja escolhido.
  useEffect(() => loadCorner(redId, setRed, setError), [redId])
  useEffect(() => loadCorner(blueId, setBlue, setError), [blueId])

  // Quem veio pela URL pode ainda nao estar na lista: entra como opcao extra.
  const options = [...[red, blue].filter((f) => f !== null && !list.some((l) => l.id === f.id)), ...list] as FighterLight[]

  function pickRed(id: string) { setError(null); setPrediction(null); setRedId(id) }
  function pickBlue(id: string) { setError(null); setPrediction(null); setBlueId(id) }
  function changeMode(m: PredictionMode) { setMode(m); setPrediction(null) }

  async function runPrediction() {
    setPredicting(true)
    setError(null)
    try {
      setPrediction(await predictFight(redId, blueId, mode))
    } catch {
      setError('verdict')
    } finally {
      setPredicting(false)
    }
  }

  const ready = red && blue && red.id === redId && blue.id === blueId

  return (
    <div className="flex flex-col gap-10">
      <ModeToggle mode={mode} onChange={changeMode} />

      <div className="grid items-end gap-4 md:grid-cols-[1fr_auto_1fr]">
        <FighterSelect
          id="red-fighter"
          label={t.red}
          corner="red"
          value={redId}
          excludeId={blueId}
          fighters={options}
          onChange={pickRed}
        />
        <span
          aria-hidden="true"
          className="hidden pb-3 font-display text-2xl font-bold uppercase text-muted-foreground md:block"
        >
          vs
        </span>
        <FighterSelect
          id="blue-fighter"
          label={t.blue}
          corner="blue"
          value={blueId}
          excludeId={redId}
          fighters={options}
          onChange={pickBlue}
        />
      </div>

      {error && (
        <p role="alert" className="rounded-md border border-destructive/60 bg-destructive/10 px-4 py-3 text-sm text-foreground">
          {t.errors[error]}
        </p>
      )}

      {!ready ? (
        <div className="rounded-md border border-border bg-card p-10 text-center text-sm text-muted-foreground" aria-busy="true">
          {t.loading}
        </div>
      ) : (
        <>
          <TaleOfTheTape red={red} blue={blue} mode={mode} />
          {mode === 'absoluto' && <FightWeight key={`${red.id}-${blue.id}`} red={red} blue={blue} />}

          <section aria-labelledby="style-compare-title" className="rounded-md border border-border bg-card p-6 md:p-8">
            <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
              <h2 id="style-compare-title" className="font-display text-2xl font-bold uppercase md:text-3xl">
                {t.styles}
              </h2>
              <ul className="flex gap-5 text-sm">
                <li className="flex items-center gap-2">
                  <span aria-hidden="true" className="size-2.5 rounded-sm bg-red-corner" />
                  {red.name}
                </li>
                <li className="flex items-center gap-2">
                  <span aria-hidden="true" className="size-2.5 rounded-sm bg-blue-corner" />
                  {blue.name}
                </li>
              </ul>
            </div>
            <StyleRadar
              className="mt-4"
              series={[
                { name: red.name, style: red.style, color: 'var(--red-corner)' },
                { name: blue.name, style: blue.style, color: 'var(--blue-corner)' },
              ]}
            />
          </section>

          {prediction ? (
            <PredictionResult red={red} blue={blue} prediction={prediction} onReset={() => setPrediction(null)} />
          ) : (
            <div className="flex flex-col items-center gap-3 border-t border-border pt-10 text-center">
              <button
                type="button"
                onClick={runPrediction}
                disabled={predicting}
                className="rounded-md bg-foreground px-8 py-4 font-display text-xl font-bold uppercase tracking-wide text-background transition-colors hover:bg-foreground/90 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {predicting ? t.calculating : t.verdict}
              </button>
              <p className="text-sm text-muted-foreground">
                {t.teaser(red.name.split(' ').at(-1)!, blue.name.split(' ').at(-1)!)}
              </p>
            </div>
          )}
        </>
      )}
    </div>
  )
}
