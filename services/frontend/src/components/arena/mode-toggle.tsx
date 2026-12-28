import { useText } from '@/components/language'
import type { PredictionMode } from '@/lib/predict'
import { cn } from '@/lib/utils'

const modes = [
  { value: 'absoluto', key: 'absolute' },
  { value: 'p4p', key: 'p4p' },
] as const

export function ModeToggle({ mode, onChange }: { mode: PredictionMode; onChange: (m: PredictionMode) => void }) {
  const { arena } = useText()

  return (
    <fieldset>
      <legend className="sr-only">{arena.mode}</legend>
      <div className="grid gap-3 sm:grid-cols-2">
        {modes.map((m) => {
          const active = m.value === mode
          return (
            <label
              key={m.value}
              className={cn(
                'flex cursor-pointer gap-4 rounded-md border p-4 transition-colors has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring',
                active ? 'border-foreground/50 bg-secondary' : 'border-border hover:border-foreground/25',
              )}
            >
              <input
                type="radio"
                name="mode"
                value={m.value}
                checked={active}
                onChange={() => onChange(m.value)}
                className="sr-only"
              />
              <span
                aria-hidden="true"
                className={cn(
                  'mt-1 flex size-4 shrink-0 items-center justify-center rounded-full border',
                  active ? 'border-foreground' : 'border-muted-foreground',
                )}
              >
                {active && <span className="size-2 rounded-full bg-foreground" />}
              </span>
              <span>
                <span className="block font-display text-lg font-bold uppercase tracking-wide">{arena[m.key].title}</span>
                <span className="block text-sm text-muted-foreground">{arena[m.key].text}</span>
              </span>
            </label>
          )
        })}
      </div>
    </fieldset>
  )
}
