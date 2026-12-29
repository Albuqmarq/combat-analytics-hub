import { useText } from '@/components/language'
import { STYLE_AXES, type StyleProfile } from '@/lib/fighters'

type Series = { name: string; style: StyleProfile; color: string }

const SIZE = 340
const CENTER = SIZE / 2
const RADIUS = 110
const MAX = 100
const RINGS = [25, 50, 75, MAX]

function point(index: number, value: number) {
  const angle = (Math.PI * 2 * index) / STYLE_AXES.length - Math.PI / 2
  const r = (Math.max(0, Math.min(MAX, value)) / MAX) * RADIUS
  return [CENTER + r * Math.cos(angle), CENTER + r * Math.sin(angle)] as const
}

function polygon(values: number[]) {
  return values.map((v, i) => point(i, v).join(',')).join(' ')
}

/** Onde ficam o maximo, o nome e as notas de cada ponta, sempre fora do hexagono. */
function labelLayout(index: number) {
  const [x, y] = point(index, MAX)
  const above = y < CENTER
  if (Math.abs(x - CENTER) < 1) {
    return {
      max: { x, y: above ? y - 7 : y + 14, anchor: 'middle' as const },
      text: { x, anchor: 'middle' as const },
      name: above ? y - 36 : y + 30,
      values: above ? y - 21 : y + 45,
    }
  }
  const right = x > CENTER
  return {
    max: { x: x + (right ? 6 : -6), y: y + 3, anchor: right ? ('start' as const) : ('end' as const) },
    text: { x: right ? SIZE - 2 : 2, anchor: right ? ('end' as const) : ('start' as const) },
    name: above ? y - 30 : y + 28,
    values: above ? y - 15 : y + 43,
  }
}

export function StyleRadar({ series, className }: { series: Series[]; className?: string }) {
  const t = useText()
  const summary = series
    .map((s) => `${s.name}: ${STYLE_AXES.map((a) => `${t.styles[a]} ${s.style[a] ?? t.noData}`).join(', ')}`)
    .join('. ')

  // Sem medicao, um poligono colapsado no centro pareceria nota zero.
  const measured = series.filter((s) => STYLE_AXES.some((a) => s.style[a]))
  const missing = series.filter((s) => !measured.includes(s))

  return (
    <figure className={className}>
      <svg
        viewBox={`0 0 ${SIZE} ${SIZE}`}
        className="mx-auto h-auto w-full max-w-md"
        role="img"
        aria-label={`${t.radar.scale(MAX)}. ${summary}`}
      >
        {RINGS.map((ring) => (
          <polygon
            key={ring}
            points={polygon(STYLE_AXES.map(() => ring))}
            fill="none"
            stroke="var(--border)"
            strokeWidth={1}
          />
        ))}
        {STYLE_AXES.map((axis, i) => {
          const [x, y] = point(i, MAX)
          return <line key={axis} x1={CENTER} y1={CENTER} x2={x} y2={y} stroke="var(--border)" strokeWidth={1} />
        })}

        {measured.map((s) => (
          <polygon
            key={s.name}
            points={polygon(STYLE_AXES.map((a) => s.style[a] ?? 0))}
            fill={s.color}
            fillOpacity={0.16}
            stroke={s.color}
            strokeWidth={2}
            strokeLinejoin="round"
          />
        ))}

        {RINGS.slice(0, -1).map((ring) => (
          <text
            key={ring}
            x={CENTER + 4}
            y={point(0, ring)[1] - 3}
            className="fill-muted-foreground font-display text-[9px] tabular-nums"
          >
            {ring}
          </text>
        ))}

        {STYLE_AXES.map((axis, i) => {
          const { max, text, name, values } = labelLayout(i)
          return (
            <g key={axis} className="font-display">
              <text x={max.x} y={max.y} textAnchor={max.anchor} className="fill-muted-foreground text-[10px] tabular-nums">
                {MAX}
              </text>
              <text x={text.x} y={name} textAnchor={text.anchor} className="fill-foreground text-[12px] font-semibold uppercase">
                {t.styles[axis]}
              </text>
              <text x={text.x} y={values} textAnchor={text.anchor} className="text-[13px] font-bold tabular-nums">
                {series.map((s, n) => (
                  <tspan key={s.name} dx={n ? 8 : 0} fill={s.color} className="brightness-125">
                    {s.style[axis] ?? t.noDataShort}
                  </tspan>
                ))}
              </text>
            </g>
          )
        })}
      </svg>
      <figcaption className="mt-3 text-center text-xs text-muted-foreground">
        {t.radar.scale(MAX)}. {t.radar.note}
        {missing.length > 0 && <span className="block">{t.radar.missing} {missing.map((s) => s.name).join(', ')}</span>}
      </figcaption>
    </figure>
  )
}
