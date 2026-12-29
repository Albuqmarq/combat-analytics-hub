// Adaptador: busca os dados REAIS no nosso backend (via BFF) e os mapeia para o
// formato de Fighter que os componentes do design esperam. Nada de dados estaticos.

import { dictionaries } from './i18n'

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
  round: number | null
  time: string | null
}

// null = a fonte nao tem o dado. A tela diz isso, nunca mostra um valor inventado.
// Categoria, pais e metodo ficam como vieram; quem traduz e lib/i18n.ts.
export type Fighter = {
  id: string
  name: string
  nickname: string | null
  division: string | null
  country: string | null
  flag: string | null
  photo: Photo | null
  record: string
  /** Cartel so na categoria atual; null se as lutas dela tinham outro limite de peso (PRIDE, UFC antigo). */
  divisionRecord: string | null
  /** Uma linha por categoria, da mais recente para a mais antiga. division null = outros pesos. */
  records: { division: string | null; record: string; fights: number }[]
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
export type FighterLight = Pick<Fighter, 'id' | 'name' | 'nickname' | 'division' | 'record' | 'divisionRecord' | 'country' | 'flag' | 'elo' | 'active'>

export const STYLE_AXES: (keyof StyleProfile)[] = ['volume', 'finalizacao', 'wrestling', 'jiujitsu', 'defQueda', 'defPe']

// Limite oficial de cada categoria, em kg. O peso do perfil no UFC Stats fica desatualizado
// quando o atleta muda de categoria.
const DIVISION_LIMIT_KG: Record<string, number> = {
  Strawweight: 52.2, Flyweight: 56.7, Bantamweight: 61.2, Featherweight: 65.8, Lightweight: 70.3,
  Welterweight: 77.1, Middleweight: 83.9, 'Light Heavyweight': 93, Heavyweight: 120.2,
}

export function divisionLimitKg(division: string | null): number | null {
  return DIVISION_LIMIT_KG[division?.replace("Women's ", '') ?? ''] ?? null
}

const isWomens = (division: string) => division.startsWith("Women's ")

/** Categorias em que os dois podem se enfrentar, da mais leve para a mais pesada. */
export function sharedDivisions(a: string | null, b: string | null): string[] {
  const known = [a, b].filter((d) => d !== null)
  if (!known.length || (a && b && isWomens(a) !== isWomens(b))) return []
  // O UFC tem quatro categorias femininas, do palha ao pena.
  return isWomens(known[0])
    ? Object.keys(DIVISION_LIMIT_KG).slice(0, 4).map((d) => `Women's ${d}`)
    : Object.keys(DIVISION_LIMIT_KG).slice(1)
}

/** A luta costuma ser na categoria do mais pesado dos dois. */
export function heavierDivision(a: string | null, b: string | null): string | null {
  return (divisionLimitKg(a) ?? 0) >= (divisionLimitKg(b) ?? 0) ? a : b
}

function normalize(text: string) {
  // Sem acento nem apostrofo, e hifen vale como espaco: "omalley" acha "O'Malley".
  return text.normalize('NFD').replace(/[\u0300-\u036f'’.]/g, '').replace(/-/g, ' ').toLowerCase().trim()
}

function divisionNames(division: string | null) {
  return division ? `${division} ${dictionaries.pt.divisions[division] ?? ''}` : ''
}

/** Busca por nome, apelido ou categoria (em ingles ou portugues). Vem antes quem casa no inicio de uma palavra do
 *  nome e quem esta em atividade; o empate mantem a ordem da lista (maior rating). */
export function searchFighters(fighters: FighterLight[], query: string): FighterLight[] {
  const words = normalize(query).split(/\s+/).filter(Boolean)
  return fighters
    .flatMap((fighter) => {
      const name = ` ${normalize(fighter.name)}`
      const all = `${name} ${normalize(`${fighter.nickname ?? ''} ${divisionNames(fighter.division)}`)}`
      if (!words.every((w) => all.includes(w))) return []
      const rank = (words.every((w) => name.includes(` ${w}`)) ? 0 : 2) + (fighter.active ? 0 : 1)
      return [{ fighter, rank }]
    })
    .sort((a, b) => a.rank - b.rank)
    .map(({ fighter }) => fighter)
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
    if (key && p.A !== null) style[key] = Math.round((p.A / p.fullMark) * 100)
  }
  return style
}

/* eslint-disable @typescript-eslint/no-explicit-any */
function adapt(d: any): Fighter {
  return {
    id: d.id,
    name: d.name,
    nickname: d.nickname ?? null,
    division: d.category ?? null,
    country: d.country ?? null,
    flag: d.flag ?? null,
    photo: d.photo?.local ? { ...d.photo, src: d.photo.local } : null,
    record: d.record,
    divisionRecord: d.divisionRecord ?? null,
    records: d.records ?? [],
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
      nickname: it.nickname ?? null,
      division: it.category ?? null,
      record: it.record,
      divisionRecord: it.divisionRecord ?? null,
      country: it.country,
      flag: it.flag ?? null,
      elo: it.elo,
      active: it.active,
    })),
  }
}

export async function getFighter(id: string): Promise<Fighter> {
  const res = await fetch(`/api/fighters/${encodeURIComponent(id)}`)
  if (!res.ok) throw new Error('Falha ao buscar o perfil do lutador')
  return adapt(await res.json())
}
