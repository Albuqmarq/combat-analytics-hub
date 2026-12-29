import { useState } from 'react'
import { useText } from '@/components/language'
import { heavierDivision, sharedDivisions, type Fighter } from '@/lib/fighters'
import { divisionLabel } from '@/lib/i18n'

/** Em que categoria seria a luta. So informa: mostra o cartel de cada um nela e avisa quem estrearia no peso. */
export function FightWeight({ red, blue }: { red: Fighter; blue: Fighter }) {
  const t = useText()
  const [chosen, setChosen] = useState<string | null>(null)
  const options = sharedDivisions(red.division, blue.division)
  const division = chosen && options.includes(chosen) ? chosen : heavierDivision(red.division, blue.division)
  if (!division) return null

  const label = divisionLabel(t, division)!
  const corners = [red, blue].map((fighter) => ({ fighter, record: fighter.records.find((r) => r.division === division)?.record }))
  const notices = corners.flatMap(({ fighter, record }) => {
    if (!record) return [t.weight.debut(fighter.name, label)]
    if (fighter.division !== division) return [t.weight.moving(fighter.name, divisionLabel(t, fighter.division)!)]
    return []
  })

  return (
    <section aria-labelledby="weight-title" className="rounded-md border border-border bg-card p-6 md:p-8">
      <h2 id="weight-title" className="font-display text-2xl font-bold uppercase md:text-3xl">{t.weight.title}</h2>
      {options.length > 0 ? (
        <>
          <label htmlFor="fight-division" className="mt-4 block text-sm text-muted-foreground">{t.weight.label}</label>
          <select
            id="fight-division"
            value={division}
            onChange={(e) => setChosen(e.target.value)}
            className="mt-2 w-full rounded-md border border-border bg-popover px-4 py-3 text-base text-foreground sm:max-w-xs"
          >
            {options.map((d) => <option key={d} value={d}>{divisionLabel(t, d)}</option>)}
          </select>

          <p className="mt-6 text-sm text-muted-foreground">{t.weight.record(label)}</p>
          <dl className="mt-1 divide-y divide-border">
            {corners.map(({ fighter, record }) => (
              <div key={fighter.id} className="flex items-baseline justify-between gap-4 py-2.5">
                <dt className="text-sm">{fighter.name}</dt>
                <dd className="font-display text-xl font-semibold tabular-nums">{record ?? '0-0'}</dd>
              </div>
            ))}
          </dl>
          {notices.length > 0 && (
            <ul role="status" className="mt-4 flex flex-col gap-1 rounded-md border border-border bg-secondary px-4 py-3 text-sm">
              {notices.map((n) => <li key={n}>{n}</li>)}
            </ul>
          )}
          <p className="mt-4 text-xs text-muted-foreground">{t.weight.disclaimer}</p>
        </>
      ) : (
        <p className="mt-4 text-sm">{t.weight.mixed}</p>
      )}
    </section>
  )
}
