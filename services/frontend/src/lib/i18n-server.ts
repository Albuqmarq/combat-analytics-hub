import { cookies } from 'next/headers'
import { LANG_COOKIE, dictionaries, toLang } from './i18n'

/** Lingua escolhida pela pessoa, para os componentes que rodam no servidor. */
export async function getLang() {
  return toLang((await cookies()).get(LANG_COOKIE)?.value)
}

export async function getText() {
  return dictionaries[await getLang()]
}
