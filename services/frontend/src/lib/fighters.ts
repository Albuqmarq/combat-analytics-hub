// Adaptador: busca os dados REAIS no nosso backend (via BFF) e os mapeia para o
// formato de Fighter que os componentes do design esperam. Nada de dados estaticos.

export type StyleProfile = {
  volume: number | null
  finalizacao: number | null
  wrestling: number | null
  jiujitsu: number | null
  defQueda: number | null
  defPe: number | null
}

// Fotos do Wikimedia Commons: a licenca exige mostrar autor, licenca e origem.
export type Photo = {
  src: string
  author: string
  license: string
  licenseUrl: string | null
  source: string
}

export type PastFight = {
  date: string
  event: string
  opponent: string
  result: 'V' | 'D' | 'E' | 'NC'
  method: string | null
}

// null = a fonte nao tem o dado. A tela mostra "—", nunca um valor inventado.
export type Fighter = {
  id: string
  name: string
  nickname: string | null
  division: string | null
  country: string | null
  photo: Photo | null
  record: string
  heightCm: number | null
  reachCm: number | null
  weightKg: number | null
  age: number | null
  elo: number
  streak: number
  strikeAccuracy: number | null
  takedownAccuracy: number | null
  titleFights: number
  active: boolean
  lastFights: PastFight[]
  style: StyleProfile
}

// Projecao leve usada nas listas/seletores.
export type FighterLight = Pick<Fighter, 'id' | 'name' | 'division' | 'record' | 'country' | 'elo'>

export const STYLE_AXES: { key: keyof StyleProfile; label: string }[] = [
  { key: 'volume', label: 'Volume' },
  { key: 'finalizacao', label: 'Finalização' },
  { key: 'wrestling', label: 'Wrestling' },
  { key: 'jiujitsu', label: 'Jiu-Jitsu' },
  { key: 'defQueda', label: 'Def. Queda' },
  { key: 'defPe', label: 'Def. em Pé' },
]

// Nossas categorias vem em ingles; traduzimos para as divisoes do UFC em pt-BR.
const DIVISION_PT: Record<string, string> = {
  Strawweight: 'Peso-palha',
  Flyweight: 'Peso-mosca',
  Bantamweight: 'Peso-galo',
  Featherweight: 'Peso-pena',
  Lightweight: 'Peso-leve',
  Welterweight: 'Meio-médio',
  Middleweight: 'Peso-médio',
  'Light Heavyweight': 'Meio-pesado',
  Heavyweight: 'Peso-pesado',
  "Women's Strawweight": 'Peso-palha feminino',
  "Women's Flyweight": 'Peso-mosca feminino',
  "Women's Bantamweight": 'Peso-galo feminino',
  "Women's Featherweight": 'Peso-pena feminino',
}

export function divisionLabel(category: string | null): string | null {
  return category && (DIVISION_PT[category] ?? category)
}

export function show(value: string | number | null, unit = ''): string {
  if (value === null) return '—'
  const text = typeof value === 'number' ? value.toLocaleString('pt-BR', { maximumFractionDigits: 0 }) : value
  return text + unit
}

export function initials(name: string) {
  const parts = name.split(' ').filter(Boolean)
  return ((parts[0]?.[0] ?? '') + (parts[parts.length - 1]?.[0] ?? '')).toUpperCase()
}

const STYLE_FROM_SUBJECT: Record<string, keyof StyleProfile> = {
  Volume: 'volume',
  Finalização: 'finalizacao',
  Wrestling: 'wrestling',
  'Jiu-Jitsu': 'jiujitsu',
  'Def. Queda': 'defQueda',
  'Def. em Pé': 'defPe',
}

type RadarPoint = { subject: string; A: number | null; fullMark: number }

function toStyle(radar: RadarPoint[]): StyleProfile {
  const style: StyleProfile = {
    volume: null, finalizacao: null, wrestling: null, jiujitsu: null, defQueda: null, defPe: null,
  }
  for (const p of radar ?? []) {
    const key = STYLE_FROM_SUBJECT[p.subject]
    if (key && p.A !== null) style[key] = Math.round((p.A / (p.fullMark || 150)) * 100)
  }
  return style
}

/* eslint-disable @typescript-eslint/no-explicit-any */
function adapt(d: any): Fighter {
  return {
    id: d.id,
    name: d.name,
    nickname: d.nickname ?? null,
    division: divisionLabel(d.category),
    country: d.country ?? null,
    photo: d.photo?.local ? { ...d.photo, src: d.photo.local } : null,
    record: d.record,
    heightCm: d.heightCm,
    reachCm: d.reachCm,
    weightKg: d.weightKg,
    age: d.age,
    elo: d.elo,
    streak: d.streak,
    strikeAccuracy: d.stats?.striking ?? null,
    takedownAccuracy: d.stats?.takedown ?? null,
    titleFights: d.stats?.titleFights ?? 0,
    active: d.active,
    lastFights: d.lastFights ?? [],
    style: toStyle(d.radar),
  }
}

export async function listFighters({ search = '', activeOnly = true, limit = 5000 } = {}): Promise<{
  total: number
  items: FighterLight[]
}> {
  const qs = new URLSearchParams({ search, limit: String(limit) })
  if (activeOnly) qs.set('active', 'true')
  const res = await fetch(`/api/fighters?${qs}`)
  if (!res.ok) throw new Error('Falha ao listar lutadores')
  const data = await res.json()
  return {
    total: data.total,
    items: data.items.map((it: any) => ({
      id: it.id,
      name: it.name,
      division: divisionLabel(it.category),
      record: it.record,
      country: it.country,
      elo: it.elo,
    })),
  }
}

export async function getFighter(id: string): Promise<Fighter> {
  const res = await fetch(`/api/fighters/${encodeURIComponent(id)}`)
  if (!res.ok) throw new Error('Falha ao buscar o perfil do lutador')
  return adapt(await res.json())
}
