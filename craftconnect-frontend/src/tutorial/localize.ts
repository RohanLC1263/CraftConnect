import type { Lang } from './steps'

export type LocalizedText = Record<Lang, string>

export function pick(lang: Lang, text: LocalizedText) {
    return text[lang] ?? text.en
}
