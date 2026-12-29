import Link from 'next/link'
import { ArrowRight } from 'lucide-react'
import { useText } from '@/components/language'
import { FighterAvatar, PhotoCredit } from '@/components/fighter-avatar'
import { StyleRadar } from '@/components/style-radar'
import { STYLE_AXES, divisionLimitKg, type Fighter } from '@/lib/fighters'
import { countryLabel, currentRecord, dateLabel, divisionLabel, methodLabel, show } from '@/lib/i18n'
import { cn } from '@/lib/utils'

export function FighterProfile({ fighter }: { fighter: Fighter }) {
  const t = useText()
  const current = currentRecord(t, fighter)
  const stats = [
    { label: t.profile.strikes, value: show(t, fighter.strikeAccuracy, '%') },
    { label: t.profile.takedowns, value: show(t, fighter.takedownAccuracy, '%') },
    { label: t.profile.titleFights, value: fighter.titleFights },
  ]

  const physical = [
    { label: t.facts.height, value: show(t, fighter.heightCm, ' cm') },
    { label: t.facts.reach, value: show(t, fighter.reachCm, ' cm') },
    { label: t.facts.weight, value: show(t, divisionLimitKg(fighter.division), ' kg') },
    { label: t.facts.age, value: show(t, fighter.age, t.facts.years) },
  ]

  return (
    <article aria-labelledby="profile-name" className="rounded-md border border-border bg-card">
      <header className="flex flex-col gap-6 border-b border-border p-6 sm:flex-row sm:items-center md:p-8">
        <FighterAvatar name={fighter.name} photo={fighter.photo} corner="red" className="w-24 shrink-0 text-base md:w-28" />
        <div className="min-w-0 flex-1">
          {fighter.nickname && (
            <p className="font-display text-base font-semibold uppercase tracking-widest text-red-corner">
              &ldquo;{fighter.nickname}&rdquo;
            </p>
          )}
          <h2 id="profile-name" className="font-display text-4xl font-bold uppercase leading-none md:text-5xl">
            {fighter.name}
          </h2>
          <p className="mt-2 text-sm text-muted-foreground">
            {[divisionLabel(t, fighter.division), countryLabel(t, fighter), fighter.active ? null : t.inactive].filter(Boolean).join(' · ')}
          </p>
          <PhotoCredit photo={fighter.photo} className="mt-1" />
        </div>
        <div className="sm:text-right">
          <p className="font-display text-5xl font-bold leading-none tabular-nums">
            {current.value}
          </p>
          <p className="mt-1 font-display text-sm font-semibold uppercase tracking-widest text-muted-foreground">
            {t.facts.record} · {current.label}
          </p>
        </div>
      </header>

      <dl className="grid grid-cols-3 border-b border-border">
        {stats.map((s) => (
          <div key={s.label} className="border-r border-border p-5 last:border-r-0 md:p-6">
            <dt className="text-xs text-muted-foreground md:text-sm">{s.label}</dt>
            <dd className="mt-1 font-display text-3xl font-bold tabular-nums md:text-4xl">{s.value}</dd>
          </div>
        ))}
      </dl>

      <div className="grid gap-8 p-6 md:grid-cols-[1fr_1.2fr] md:p-8">
        <div className="flex flex-col gap-8">
          <section aria-labelledby="physical-title">
            <h3 id="physical-title" className="font-display text-sm font-semibold uppercase tracking-[0.2em] text-muted-foreground">
              {t.profile.physical}
            </h3>
            <dl className="mt-3 divide-y divide-border">
              {physical.map((p) => (
                <div key={p.label} className="flex justify-between py-2.5 text-sm">
                  <dt className="text-muted-foreground">{p.label}</dt>
                  <dd className="font-medium tabular-nums">{p.value}</dd>
                </div>
              ))}
            </dl>
          </section>

          <section aria-labelledby="style-bars-title">
            <h3 id="style-bars-title" className="font-display text-sm font-semibold uppercase tracking-[0.2em] text-muted-foreground">
              {t.profile.scores}
            </h3>
            <ul className="mt-3 flex flex-col gap-2.5">
              {STYLE_AXES.map((axis) => (
                <li key={axis} className="grid grid-cols-[124px_1fr_auto] items-center gap-3 text-sm">
                  <span className="text-muted-foreground">{t.styles[axis]}</span>
                  <span className="h-1.5 overflow-hidden rounded-full bg-secondary">
                    <span
                      className="block h-full rounded-full bg-foreground/80"
                      style={{ width: `${fighter.style[axis] ?? 0}%` }}
                    />
                  </span>
                  <span className="text-right tabular-nums">{show(t, fighter.style[axis])}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>

        <section aria-labelledby="radar-title" className="flex flex-col">
          <h3 id="radar-title" className="font-display text-sm font-semibold uppercase tracking-[0.2em] text-muted-foreground">
            {t.profile.radar}
          </h3>
          <StyleRadar
            className="mt-2 flex-1"
            series={[{ name: fighter.name, style: fighter.style, color: 'var(--red-corner)' }]}
          />
          <Link
            href={`/arena?vermelho=${fighter.id}`}
            className="group mt-4 inline-flex items-center justify-center gap-2 rounded-md border border-border px-4 py-3 font-display text-base font-semibold uppercase tracking-wide transition-colors hover:border-foreground/40"
          >
            {t.profile.toArena}
            <ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
          </Link>
        </section>
      </div>

      {fighter.records.length > 0 && (
        <section aria-labelledby="records-title" className="border-t border-border p-6 md:p-8">
          <h3 id="records-title" className="font-display text-sm font-semibold uppercase tracking-[0.2em] text-muted-foreground">
            {t.profile.records}
          </h3>
          <dl className="mt-3 divide-y divide-border">
            {fighter.records.map((r) => (
              <div key={r.division ?? 'other'} className="flex items-baseline justify-between gap-4 py-2.5">
                <dt className="text-sm">{r.division ? divisionLabel(t, r.division) : t.facts.otherWeights}</dt>
                <dd className="font-display text-xl font-semibold tabular-nums">{r.record}</dd>
              </div>
            ))}
            <div className="flex items-baseline justify-between gap-4 py-2.5">
              <dt className="text-sm text-muted-foreground">{t.facts.overall}</dt>
              <dd className="font-display text-xl font-semibold tabular-nums text-muted-foreground">{fighter.record}</dd>
            </div>
          </dl>
          {fighter.records.some((r) => !r.division) && (
            <p className="mt-2 text-xs text-muted-foreground">{t.profile.otherWeightsNote}</p>
          )}
        </section>
      )}

      {fighter.lastFights.length > 0 && (
        <section aria-labelledby="last-fights-title" className="border-t border-border p-6 md:p-8">
          <h3 id="last-fights-title" className="font-display text-sm font-semibold uppercase tracking-[0.2em] text-muted-foreground">
            {t.profile.lastFights}
          </h3>
          <ul className="mt-3 divide-y divide-border">
            {fighter.lastFights.map((fight) => (
              <li key={fight.date + fight.opponent} className="grid grid-cols-[2rem_1fr_auto] items-baseline gap-3 py-3 text-sm">
                <span
                  title={t.profile.results[fight.result].label}
                  className={cn('font-display text-lg font-bold', fight.result === 'V' ? 'text-foreground' : 'text-muted-foreground')}
                >
                  {t.profile.results[fight.result].short}
                </span>
                <span className="min-w-0">
                  <span className="block font-medium">{fight.opponent}</span>
                  <span className="block text-xs text-muted-foreground">
                    {[
                      methodLabel(t, fight.method),
                      // Decisao vai ate o fim: round e tempo so informam quando a luta acabou antes.
                      fight.round && fight.time && !fight.method?.startsWith('Decision') && `R${fight.round} ${fight.time}`,
                      fight.event,
                    ].filter(Boolean).join(' · ')}
                  </span>
                </span>
                <time dateTime={fight.date} className="tabular-nums text-muted-foreground">
                  {dateLabel(t, fight.date)}
                </time>
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  )
}
