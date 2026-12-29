import { useText } from '@/components/language'
import type { FighterLight } from '@/lib/fighters'
import { currentRecord } from '@/lib/i18n'

/** Cartel na categoria atual, usado nas listas. A categoria ja aparece embaixo do nome. */
export function RecordBadge({ fighter }: { fighter: FighterLight }) {
  const t = useText()
  const { value, label } = currentRecord(t, fighter)
  return (
    <span className="shrink-0 text-right font-display text-base font-semibold tabular-nums text-muted-foreground">
      {value}
      {!fighter.divisionRecord && <span className="block text-xs font-medium">{label}</span>}
    </span>
  )
}
