// Puts the sentences our patches mark into the app's language files, translated by translations.json. Stops when one
// has no translation in one of the languages, or when translations.json holds a sentence the app no longer has.
//   cd <folder prepare.sh made, after bun install> && bun <this file>
import { execFileSync } from 'node:child_process'
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
import translations from './translations.json'

const file = (language: string) => `src/locales/${language}/messages.po`
const read = (language: string) => readFileSync(file(language), 'utf8')
const sentences = (po: string) => new Set([...po.matchAll(/^msgid (".+")$/gm)].map((m) => JSON.parse(m[1]) as string))
const placeholders = (text: string) => [...new Set(text.match(/\{\w+\}|<\/?\d+\/?>/g))].sort().join(' ')
const entry = (en: string, text = '') => `msgid ${JSON.stringify(en)}\nmsgstr ${JSON.stringify(text)}\n`

const languages = readdirSync('src/locales').filter((name) => !name.includes('.')) // en and the made-up en-XA too
const before = new Map(languages.map((language) => [language, read(language)]))
execFileSync(process.execPath, ['lingui', 'extract'], { stdio: ['ignore', 'ignore', 'inherit'] })

const known = sentences(before.get('en')!)
const now = sentences(read('en'))
const ours: Record<string, Record<string, string>> = translations
const wrong = Object.keys(ours).filter((en) => !now.has(en)).map((en) => `no longer in the app: ${en}`)
for (const language of languages.filter((name) => !name.startsWith('en'))) {
  let po = read(language)
  for (const [en, { [language]: text = '' }] of Object.entries(ours)) {
    if (text && placeholders(text) !== placeholders(en)) wrong.push(`${language} has other placeholders: ${en}`)
    po = po.replace(entry(en), () => entry(en, text))
  }
  for (const en of new Set([...now].filter((en) => !known.has(en)).concat(Object.keys(ours))))
    // Empty, or not there in this form, as a plural is not.
    if (po.includes(entry(en)) || !po.includes(entry(en).slice(0, -2))) wrong.push(`${language} is missing: ${en}`)
  writeFileSync(file(language), po)
}
if (wrong.length) {
  for (const [language, po] of before) writeFileSync(file(language), po) // so that a second run finds them too
  console.error(`::error title=A sentence of ours is not translated::translations.json, ${wrong.length} to fix\n${wrong.join('\n')}`)
  process.exit(1)
}
