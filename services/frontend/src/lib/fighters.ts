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
  round: number | null
  time: string | null
}

// null = a fonte nao tem o dado. A tela mostra "Sem dado", nunca um valor inventado.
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
export type FighterLight = Pick<Fighter, 'id' | 'name' | 'nickname' | 'division' | 'record' | 'country' | 'elo' | 'active'>

export const STYLE_AXES: { key: keyof StyleProfile; label: string }[] = [
  { key: 'volume', label: 'Volume' },
  { key: 'finalizacao', label: 'Finalização' },
  { key: 'wrestling', label: 'Wrestling' },
  { key: 'jiujitsu', label: 'Jiu-Jitsu' },
  { key: 'defQueda', label: 'Defesa de queda' },
  { key: 'defPe', label: 'Defesa em pé' },
]

// Nossas categorias vem em ingles; traduzimos para as divisoes do UFC em pt-BR.
const DIVISION_PT: Record<string, string> = {
  Strawweight: 'Palha',
  Flyweight: 'Mosca',
  Bantamweight: 'Galo',
  Featherweight: 'Pena',
  Lightweight: 'Leve',
  Welterweight: 'Meio-médio',
  Middleweight: 'Médio',
  'Light Heavyweight': 'Meio-pesado',
  Heavyweight: 'Pesado',
  "Women's Strawweight": 'Palha feminino',
  "Women's Flyweight": 'Mosca feminino',
  "Women's Bantamweight": 'Galo feminino',
  "Women's Featherweight": 'Pena feminino',
}

export function divisionLabel(category: string | null): string | null {
  return category && (DIVISION_PT[category] ?? category)
}

// Como a luta acabou, nos termos usados no Brasil.
const METHOD_PT: Record<string, string> = {
  'KO/TKO': 'Nocaute',
  Submission: 'Finalização',
  Decision: 'Decisão',
  'Decision - Unanimous': 'Decisão unânime',
  'Decision - Split': 'Decisão dividida',
  'Decision - Majority': 'Decisão majoritária',
  "TKO - Doctor's Stoppage": 'Interrupção médica',
  'Could Not Continue': 'Não pôde continuar',
  DQ: 'Desclassificação',
  Overturned: 'Resultado anulado',
  Other: 'Outro',
}

export function methodLabel(method: string | null): string | null {
  return method && (METHOD_PT[method] ?? method)
}

// Limite oficial de cada categoria, em kg. O peso do perfil no UFC Stats fica desatualizado
// quando o atleta muda de categoria.
const DIVISION_LIMIT_KG: Record<string, number> = {
  Palha: 52.2, Mosca: 56.7, Galo: 61.2, Pena: 65.8, Leve: 70.3,
  'Meio-médio': 77.1, Médio: 83.9, 'Meio-pesado': 93, Pesado: 120.2,
}

export function divisionLimitKg(division: string | null): number | null {
  return DIVISION_LIMIT_KG[division?.replace(' feminino', '') ?? ''] ?? null
}

export function show(value: string | number | null, unit = ''): string {
  if (value === null) return 'Sem dado'
  const text = typeof value === 'number' ? value.toLocaleString('pt-BR', { maximumFractionDigits: 0 }) : value
  return text + unit
}

function normalize(text: string) {
  // Sem acento nem apostrofo, e hifen vale como espaco: "omalley" acha "O'Malley".
  return text.normalize('NFD').replace(/[\u0300-\u036f'’.]/g, '').replace(/-/g, ' ').toLowerCase().trim()
}

/** Busca por nome, apelido ou categoria. Vem antes quem casa no inicio de uma palavra do
 *  nome e quem esta em atividade; o empate mantem a ordem da lista (maior rating). */
export function searchFighters(fighters: FighterLight[], query: string): FighterLight[] {
  const words = normalize(query).split(/\s+/).filter(Boolean)
  return fighters
    .flatMap((fighter) => {
      const name = ` ${normalize(fighter.name)}`
      const all = `${name} ${normalize(`${fighter.nickname ?? ''} ${fighter.division ?? ''}`)}`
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
      nickname: it.nickname ?? null,
      division: divisionLabel(it.category),
      record: it.record,
      country: it.country,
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
