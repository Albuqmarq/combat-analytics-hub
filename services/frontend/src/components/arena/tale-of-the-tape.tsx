import { FighterAvatar, PhotoCredit } from '@/components/fighter-avatar'
import { useText } from '@/components/language'
import { divisionLimitKg, type Fighter } from '@/lib/fighters'
import { countryLabel, currentRecord, divisionLabel, show } from '@/lib/i18n'
import type { PredictionMode } from '@/lib/predict'
import { cn } from '@/lib/utils'

type Row = {
  label: string
  red: string
  blue: string
  better?: 'red' | 'blue' | null
  physical?: boolean
  /** Linha menor embaixo do valor de cada lado. */
  notes?: { red: string | null; blue: string | null }
}

function compare(a: number | null, b: number | null, higherIsBetter = true): 'red' | 'blue' | null {
  if (a === null || b === null || a === b) return null
  return a > b === higherIsBetter ? 'red' : 'blue'
}

export function TaleOfTheTape({ red, blue, mode }: { red: Fighter; blue: Fighter; mode: PredictionMode }) {
  const t = useText()
  const streak = (n: number) => (n === 0 ? '0' : `${Math.abs(n)} ${n > 0 ? t.tape.win : t.tape.loss}`)
  const [redRecord, blueRecord] = [currentRecord(t, red), currentRecord(t, blue)]
  const rows: Row[] = [
    { label: t.facts.record, red: redRecord.value, blue: blueRecord.value, notes: { red: redRecord.label, blue: blueRecord.label } },
    { label: t.facts.height, red: show(t, red.heightCm, ' cm'), blue: show(t, blue.heightCm, ' cm'), physical: true },
    { label: t.facts.reach, red: show(t, red.reachCm, ' cm'), blue: show(t, blue.reachCm, ' cm'), better: compare(red.reachCm, blue.reachCm), physical: true },
    { label: t.facts.weight, red: show(t, divisionLimitKg(red.division), ' kg'), blue: show(t, divisionLimitKg(blue.division), ' kg'), physical: true },
    { label: t.facts.age, red: show(t, red.age), blue: show(t, blue.age), better: compare(red.age, blue.age, false) },
    { label: t.facts.rating, red: `${Math.round(red.elo)}`, blue: `${Math.round(blue.elo)}`, better: compare(red.elo, blue.elo) },
    { label: t.tape.streak, red: streak(red.streak), blue: streak(blue.streak), better: compare(red.streak, blue.streak) },
  ]

  return (
    <section aria-labelledby="tape-title" className="rounded-md border border-border bg-card">
      <h2 id="tape-title" className="border-b border-border px-6 py-4 text-center font-display text-sm font-semibold uppercase tracking-[0.25em] text-muted-foreground">
        {t.tape.title}
      </h2>

      <div className="grid grid-cols-[1fr_auto_1fr] items-start gap-4 p-6 md:grid-cols-[160px_1fr_160px] md:gap-8 md:p-8">
        <FighterCard fighter={red} corner="red" />

        <table className="col-span-3 row-start-2 w-full md:col-span-1 md:row-start-1 md:col-start-2">
          <caption className="sr-only">
            {t.tape.caption(red.name, blue.name)}
          </caption>
          <thead className="sr-only">
            <tr>
              <th scope="col">{red.name}</th>
              <th scope="col">{t.tape.attribute}</th>
              <th scope="col">{blue.name}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => {
              const ignored = mode === 'p4p' && row.physical
              return (
                <tr key={row.label} className={cn('border-b border-border/60 last:border-b-0', ignored && 'opacity-40')}>
                  <td className={cn('py-3 text-right font-display text-xl font-semibold tabular-nums md:text-2xl', row.better === 'red' && !ignored ? 'text-foreground' : 'text-muted-foreground')}>
                    {row.better === 'red' && !ignored && (
                      <span aria-hidden="true" className="mr-2 inline-block size-1.5 -translate-y-1 rounded-full bg-red-corner" />
                    )}
                    {row.red}
                    {row.notes && <span className="block font-sans text-xs font-normal">{row.notes.red}</span>}
                  </td>
                  <th scope="row" className="px-3 py-3 text-center text-xs font-medium uppercase tracking-widest text-muted-foreground md:px-6">
                    {row.label}
                    {ignored && <span className="block text-[10px] normal-case tracking-normal">{t.tape.ignored}</span>}
                  </th>
                  <td className={cn('py-3 text-left font-display text-xl font-semibold tabular-nums md:text-2xl', row.better === 'blue' && !ignored ? 'text-foreground' : 'text-muted-foreground')}>
                    {row.blue}
                    {row.better === 'blue' && !ignored && (
                      <span aria-hidden="true" className="ml-2 inline-block size-1.5 -translate-y-1 rounded-full bg-blue-corner" />
                    )}
                    {row.notes && <span className="block font-sans text-xs font-normal">{row.notes.blue}</span>}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>

        <FighterCard fighter={blue} corner="blue" className="col-start-3 row-start-1" />
      </div>
    </section>
  )
}

function FighterCard({ fighter, corner, className }: { fighter: Fighter; corner: 'red' | 'blue'; className?: string }) {
  const t = useText()

  return (
    <div className={cn('flex flex-col gap-3', corner === 'blue' && 'items-end text-right', className)}>
      <FighterAvatar name={fighter.name} photo={fighter.photo} corner={corner} className="w-24 text-sm md:w-full md:text-lg" />
      <div>
        <p className="font-display text-xl font-bold uppercase leading-tight">{fighter.name}</p>
        <p className="text-sm text-muted-foreground">{[divisionLabel(t, fighter.division), countryLabel(t, fighter)].filter(Boolean).join(' · ')}</p>
        <PhotoCredit photo={fighter.photo} className="mt-1" />
      </div>
    </div>
  )
}
