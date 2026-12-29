// Textos do site nas duas linguas. O ingles e o padrao; `pt` precisa ter as mesmas chaves.
import type { StyleProfile } from './fighters'

export type Lang = 'en' | 'pt'
export const LANG_COOKIE = 'lang'

export function toLang(value: string | undefined): Lang {
  return value === 'pt' ? 'pt' : 'en'
}

const en = {
  locale: 'en-US',
  htmlLang: 'en',
  noData: 'No data',
  noDataShort: 'N/A',
  inactive: 'Inactive',
  meta: {
    title: 'Combat Analytics Hub | Who wins this fight?',
    description: 'Set up any UFC matchup, compare the fighters and see who is more likely to win.',
    arenaTitle: 'Arena | Combat Analytics Hub',
    arenaDescription: 'Pick two fighters, compare the numbers and see who comes out ahead.',
    fightersTitle: 'Fighters | Combat Analytics Hub',
    fightersDescription: 'UFC fighter catalog with records, stats and style profiles.',
  },
  nav: { home: 'Home', arena: 'Arena', fighters: 'Fighters', main: 'Main', footer: 'Footer', homeLabel: 'Combat Analytics Hub, home page', language: 'Language' },
  footer: { tagline: 'Made by MMA fans, for MMA fans.', arena: 'Simulate a matchup', fighters: 'Fighter catalog' },
  hero: {
    eyebrow: 'MMA analysis for people who live the fight',
    title: ['Who wins ', 'when', ' the octagon door closes?'],
    text: 'Pick two UFC fighters, compare their numbers side by side and see each one’s chance of winning. The prediction uses real fights and shows what weighed on the result.',
    arena: 'Set up a matchup',
    fighters: 'Explore fighters',
  },
  how: {
    title: 'How it works',
    text: 'From fight history to an explained result.',
    steps: [
      { title: 'The history', text: 'We gather more than 11,000 real fights, with each fighter’s results and numbers.' },
      { title: 'The reading', text: 'We compare current form, age, reach, level of opposition and strikes per minute.' },
      { title: 'The pick', text: 'You choose the two fighters and see each one’s chance of winning.' },
      { title: 'The reason', text: 'We show the factors that weighed the most, with numbers for both.' },
    ],
  },
  cta: {
    red: 'Red corner', redText: 'Your favorite', blue: 'Blue corner', blueText: 'The challenger',
    title: 'That “who wins?” argument? Settle it now.', button: 'Go to the arena',
  },
  arena: {
    eyebrow: 'Simulation arena',
    title: 'Make the fight',
    description: 'Search for two fighters, compare the numbers and see who is more likely to win.',
    mode: 'Simulation mode',
    absolute: { title: 'Real fight', text: 'As it would happen: height and reach count.' },
    p4p: { title: 'Pound for Pound', text: 'As if they were the same size: only skill decides.' },
    red: 'Red corner',
    blue: 'Blue corner',
    loading: 'Loading fighters…',
    styles: 'Clash of styles',
    verdict: 'See the verdict',
    calculating: 'Calculating…',
    teaser: (red: string, blue: string) => `${red} or ${blue}? See each one’s chances.`,
    errors: {
      list: 'Could not load the fighters.',
      fighter: 'Could not load the fighter.',
      verdict: 'Could not calculate the verdict. Please try again.',
    },
  },
  search: {
    placeholder: 'Search fighter',
    typing: 'Type a name, nickname or division',
    empty: 'No fighter found. Check the name and try again.',
    showing: (n: number, total: string) => `Showing ${n} of ${total}. Type to filter.`,
    results: (n: number) => `${n} ${n === 1 ? 'result' : 'results'}`,
  },
  weight: {
    title: 'Fight weight',
    label: 'Division of the fight',
    record: (division: string) => `Record at ${division}`,
    debut: (name: string, division: string) => `${name} has no recorded fight at ${division}. It would be a debut at this weight.`,
    moving: (name: string, division: string) => `${name} currently fights at ${division}.`,
    mixed: 'These two fight in divisions that never face each other. Take the percentage as a curiosity.',
    disclaimer: 'The percentage does not change with the weight chosen: the model has no information about how each fighter adapts to it.',
  },
  tape: {
    title: 'Tale of the tape',
    caption: (red: string, blue: string) => `Comparison between ${red} and ${blue}`,
    attribute: 'Attribute',
    ignored: 'not counted',
    streak: 'Streak',
    win: 'W',
    loss: 'L',
  },
  facts: { record: 'Record', overall: 'Overall', otherWeights: 'Other weights', height: 'Height', reach: 'Reach', weight: 'Weight limit', age: 'Age', rating: 'Rating', years: '' },
  result: {
    eyebrow: 'The verdict',
    even: 'Too close to call. It could go either way.',
    favorite: (name: string) => `${name} comes in as the favorite.`,
    clear: (name: string) => `${name} is the clear favorite.`,
    bar: (red: string, r: number, blue: string, b: number) => `${red} ${r}% against ${blue} ${b}%`,
    factors: 'What weighed the most',
    order: 'In order of importance to the result.',
    none: 'No factor stood out. The two are practically even.',
    reset: 'New simulation',
  },
  catalog: {
    eyebrow: 'Fighter catalog',
    title: 'Fighters',
    description: 'Find a fighter and see their record, numbers and latest fights.',
    list: 'Fighter list',
    search: 'Search fighter',
    placeholder: 'Name or nickname',
    count: (n: number): string => (n === 1 ? 'fighter' : 'fighters'),
    top: (n: number) => ` (showing the ${n} highest rated)`,
    activeOnly: 'Only those who fought in the last two years',
    empty: 'No fighter with that name. Try another search.',
    loading: 'Loading profile…',
    errors: { profile: 'Could not load the profile.', list: 'Could not load the catalog.' },
  },
  profile: {
    strikes: 'Striking accuracy',
    takedowns: 'Takedown accuracy',
    titleFights: 'Title fights',
    physical: 'Physical',
    scores: 'Style scores',
    radar: 'Fighting profile',
    toArena: 'Take to the arena',
    lastFights: 'Latest fights',
    records: 'Record by division',
    otherWeightsNote: 'Other weights: catchweight and openweight fights, and events whose divisions had different limits, such as PRIDE.',
    results: {
      V: { short: 'W', label: 'Win' }, D: { short: 'L', label: 'Loss' },
      E: { short: 'D', label: 'Draw' }, NC: { short: 'NC', label: 'No contest' },
    },
  },
  photo: 'Photo:',
  radar: {
    scale: (max: number) => `Scores from 0 to ${max}`,
    note: '90 means higher than 90% of active fighters with five or more fights, in any division. With few fights, the score stays close to the average.',
    missing: 'No recorded stats:',
  },
  styles: {
    volume: 'Volume', finalizacao: 'Finishing', wrestling: 'Wrestling',
    jiujitsu: 'Jiu-Jitsu', defQueda: 'Takedown defense', defPe: 'Striking defense',
  } as Record<keyof StyleProfile, string>,
  // Categorias e metodos ja vem em ingles da fonte: so se traduz o que for diferente.
  divisions: {} as Record<string, string>,
  methods: {
    'Decision - Unanimous': 'Unanimous decision',
    'Decision - Split': 'Split decision',
    'Decision - Majority': 'Majority decision',
    "TKO - Doctor's Stoppage": 'Doctor’s stoppage',
    'Could Not Continue': 'Could not continue',
    DQ: 'Disqualification',
  } as Record<string, string>,
  england: 'England',
}

export type Dictionary = typeof en

const pt: Dictionary = {
  locale: 'pt-BR',
  htmlLang: 'pt-BR',
  noData: 'Sem dado',
  noDataShort: 'n/d',
  inactive: 'Fora de atividade',
  meta: {
    title: 'Combat Analytics Hub | Previsão de lutas do UFC',
    description: 'Monte qualquer confronto do UFC, compare os atletas e entenda quem tem mais chance de vencer.',
    arenaTitle: 'Arena | Combat Analytics Hub',
    arenaDescription: 'Escolha dois lutadores, compare os números e veja quem leva a melhor.',
    fightersTitle: 'Lutadores | Combat Analytics Hub',
    fightersDescription: 'Catálogo de atletas do UFC com cartel, estatísticas e perfil de estilo.',
  },
  nav: { home: 'Início', arena: 'Arena', fighters: 'Lutadores', main: 'Principal', footer: 'Rodapé', homeLabel: 'Combat Analytics Hub, página inicial', language: 'Idioma' },
  footer: { tagline: 'Feito por fãs de MMA, para fãs de MMA.', arena: 'Simular confronto', fighters: 'Catálogo de atletas' },
  hero: {
    eyebrow: 'Análise de MMA para quem vive a luta',
    title: ['Quem vence ', 'quando', ' a porta do octógono fecha?'],
    text: 'Escolha dois lutadores do UFC, compare os números lado a lado e veja a chance de cada um vencer. A previsão usa lutas reais e mostra o que pesou no resultado.',
    arena: 'Montar um confronto',
    fighters: 'Explorar atletas',
  },
  how: {
    title: 'Como funciona',
    text: 'Do histórico das lutas até a explicação do resultado.',
    steps: [
      { title: 'O histórico', text: 'Juntamos mais de 11 mil lutas reais, com o resultado e os números de cada atleta.' },
      { title: 'A leitura', text: 'Comparamos fase atual, idade, alcance, nível dos adversários e golpes por minuto.' },
      { title: 'O palpite', text: 'Você escolhe os dois lutadores e vê a chance de vitória de cada um.' },
      { title: 'O porquê', text: 'Mostramos os fatores que mais pesaram, com os números dos dois.' },
    ],
  },
  cta: {
    red: 'Corner vermelho', redText: 'Seu favorito', blue: 'Corner azul', blueText: 'O desafiante',
    title: 'Aquela discussão de “quem ganha”? Resolva agora.', button: 'Ir para a arena',
  },
  arena: {
    eyebrow: 'Arena de simulação',
    title: 'Monte a luta',
    description: 'Busque dois lutadores, compare os números e veja quem tem mais chance de vencer.',
    mode: 'Modo de simulação',
    absolute: { title: 'Absoluto', text: 'Luta de verdade: altura e alcance contam.' },
    p4p: { title: 'Pound for Pound', text: 'Como se fossem do mesmo tamanho: só a técnica decide.' },
    red: 'Corner vermelho',
    blue: 'Corner azul',
    loading: 'Carregando atletas…',
    styles: 'Choque de estilos',
    verdict: 'Ver o veredito',
    calculating: 'Calculando…',
    teaser: (red, blue) => `${red} ou ${blue}? Veja a chance de cada um.`,
    errors: {
      list: 'Não foi possível carregar os atletas.',
      fighter: 'Não foi possível carregar o atleta.',
      verdict: 'Não foi possível calcular o veredito. Tente novamente.',
    },
  },
  search: {
    placeholder: 'Buscar lutador',
    typing: 'Digite nome, apelido ou categoria',
    empty: 'Nenhum lutador encontrado. Confira o nome e tente de novo.',
    showing: (n, total) => `Mostrando ${n} de ${total}. Digite para filtrar.`,
    results: (n) => `${n} ${n === 1 ? 'resultado' : 'resultados'}`,
  },
  weight: {
    title: 'Peso da luta',
    label: 'Categoria da luta',
    record: (division) => `Cartel na categoria ${division}`,
    debut: (name, division) => `${name} não tem luta registrada na categoria ${division}. Seria uma estreia neste peso.`,
    moving: (name, division) => `${name} luta hoje na categoria ${division}.`,
    mixed: 'Os dois são de categorias que nunca se enfrentam. Veja a porcentagem só como curiosidade.',
    disclaimer: 'A porcentagem não muda com o peso escolhido: o modelo não sabe como cada um se adapta a ele.',
  },
  tape: {
    title: 'Frente a frente',
    caption: (red, blue) => `Comparação entre ${red} e ${blue}`,
    attribute: 'Atributo',
    ignored: 'fora do cálculo',
    streak: 'Sequência',
    win: 'V',
    loss: 'D',
  },
  facts: { record: 'Cartel', overall: 'Geral', otherWeights: 'Outros pesos', height: 'Altura', reach: 'Envergadura', weight: 'Peso até', age: 'Idade', rating: 'Rating', years: ' anos' },
  result: {
    eyebrow: 'O veredito',
    even: 'Luta parelha. Pode ir para qualquer lado.',
    favorite: (name) => `${name} chega como favorito.`,
    clear: (name) => `${name} é favorito claro.`,
    bar: (red, r, blue, b) => `${red} ${r}% contra ${blue} ${b}%`,
    factors: 'O que mais pesou',
    order: 'Em ordem de importância para o resultado.',
    none: 'Nenhum fator se destacou. Os dois chegam praticamente empatados.',
    reset: 'Nova simulação',
  },
  catalog: {
    eyebrow: 'Catálogo de atletas',
    title: 'Lutadores',
    description: 'Procure um atleta e veja o cartel, os números e as últimas lutas dele.',
    list: 'Lista de atletas',
    search: 'Buscar atleta',
    placeholder: 'Nome ou apelido',
    count: (n) => (n === 1 ? 'atleta' : 'atletas'),
    top: (n) => ` (mostrando os ${n} de maior rating)`,
    activeOnly: 'Só quem lutou nos últimos dois anos',
    empty: 'Nenhum atleta com esse nome. Tente outra busca.',
    loading: 'Carregando perfil…',
    errors: { profile: 'Não foi possível carregar o perfil.', list: 'Não foi possível carregar o catálogo.' },
  },
  profile: {
    strikes: 'Acerto de golpes',
    takedowns: 'Precisão de quedas',
    titleFights: 'Lutas por título',
    physical: 'Ficha física',
    scores: 'Notas de estilo',
    radar: 'Perfil de luta',
    toArena: 'Levar para a arena',
    lastFights: 'Últimas lutas',
    records: 'Cartel por categoria',
    otherWeightsNote: 'Outros pesos: lutas em peso casado ou aberto e eventos em que as categorias tinham outro limite, como o PRIDE.',
    results: {
      V: { short: 'V', label: 'Vitória' }, D: { short: 'D', label: 'Derrota' },
      E: { short: 'E', label: 'Empate' }, NC: { short: 'NC', label: 'Sem resultado' },
    },
  },
  photo: 'Foto:',
  radar: {
    scale: (max) => `Notas de 0 a ${max}`,
    note: '90 quer dizer acima de 90% dos atletas em atividade com cinco lutas ou mais, de qualquer categoria. Com poucas lutas, a nota fica perto da média.',
    missing: 'Sem estatísticas registradas:',
  },
  styles: {
    volume: 'Volume', finalizacao: 'Finalização', wrestling: 'Wrestling',
    jiujitsu: 'Jiu-Jitsu', defQueda: 'Defesa de queda', defPe: 'Defesa em pé',
  },
  divisions: {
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
  },
  methods: {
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
  },
  england: 'Inglaterra',
}

export const dictionaries: Record<Lang, Dictionary> = { en, pt }

/** Cartel na categoria atual, com o nome dela. Sem luta comparavel na categoria, mostra o geral e diz isso. */
export function currentRecord(t: Dictionary, f: { division: string | null; record: string; divisionRecord: string | null }) {
  return f.divisionRecord
    ? { value: f.divisionRecord, label: divisionLabel(t, f.division) }
    : { value: f.record, label: t.facts.overall }
}

export function divisionLabel(t: Dictionary, division: string | null) {
  return division && (t.divisions[division] ?? division)
}

export function methodLabel(t: Dictionary, method: string | null) {
  return method && (t.methods[method] ?? method)
}

// Paises que vem sem bandeira na fonte.
const ENGLAND = ['Inglaterra', 'ingleses']
const CODE_WITHOUT_FLAG: Record<string, string> = { 'Reino da Dinamarca': 'DK' }

/** Nome do pais na lingua da tela, a partir do codigo que forma a bandeira. */
export function countryLabel(t: Dictionary, { country, flag }: { country: string | null; flag: string | null }) {
  if (!country) return null
  if (ENGLAND.includes(country)) return t.england
  const code = flag
    ? [...flag].map((c) => String.fromCharCode(c.codePointAt(0)! - 0x1f1e6 + 65)).join('')
    : CODE_WITHOUT_FLAG[country]
  return code && /^[A-Z]{2}$/.test(code) ? new Intl.DisplayNames([t.locale], { type: 'region' }).of(code) ?? country : country
}

export function show(t: Dictionary, value: string | number | null, unit = '') {
  if (value === null) return t.noData
  return (typeof value === 'number' ? value.toLocaleString(t.locale, { maximumFractionDigits: 0 }) : value) + unit
}

export function dateLabel(t: Dictionary, date: string) {
  const options: Intl.DateTimeFormatOptions = t.locale === 'pt-BR' ? {} : { year: 'numeric', month: 'short', day: 'numeric' }
  return new Date(`${date}T00:00:00Z`).toLocaleDateString(t.locale, { ...options, timeZone: 'UTC' })
}
