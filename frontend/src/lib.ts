import type { Data, Skill, Tip } from './types'

export const SOURCE_NAMES: Record<string, string> = {
  github: 'GitHub',
  clawhub: 'ClawHub',
  anthropic: 'Anthropic 官方',
  claude_code: 'Claude Code 更新',
  simon_willison: 'Simon Willison',
  openai: 'OpenAI',
  hacker_news: 'Hacker News',
}
export const sourceName = (source: string) => SOURCE_NAMES[source] ?? source

export const METRIC_NAMES: Record<string, string> = { github: 'stars', clawhub: '下載' }

export const REVIEW_NAMES: Record<Skill['review'], string> = {
  none: '未審查',
  listed: 'Anthropic 官方清單收錄',
  not_flagged: 'ClawHub 未標記可疑',
}

/** One source at a time: stars and downloads can't be compared. */
export function popular(skills: Skill[], source: string): Skill[] {
  return skills
    .filter((s) => s.source === source)
    .sort((a, b) => (b.metric ?? -1) - (a.metric ?? -1))
}

/** New skills of one source, most used first. Without numbers: most recent first. */
export function newest(skills: Skill[], source: string): Skill[] {
  return skills
    .filter((s) => s.source === source && s.new_since)
    .sort(
      (a, b) =>
        (b.metric ?? -1) - (a.metric ?? -1) || Date.parse(b.new_since!) - Date.parse(a.new_since!),
    )
}

export function matches(item: Skill | Tip, words: string): boolean {
  const text = Object.values(
    'title' in item ? [item.title, item.summary] : [item.name, item.owner, item.description],
  )
  const haystack = text.join(' ').toLowerCase()
  return words.toLowerCase().split(/\s+/).every((word) => haystack.includes(word))
}

export function compact(n: number): string {
  if (n < 1000) return String(n)
  if (n < 999_500) return `${(n / 1000).toFixed(n < 99_950 ? 1 : 0).replace('.0', '')}k`
  return `${(n / 1_000_000).toFixed(1).replace('.0', '')}m`
}

export function ago(iso: string, now = Date.now()): string {
  const hours = Math.floor((now - Date.parse(iso)) / 3_600_000)
  if (hours < 1) return '啱啱'
  if (hours < 24) return `${hours} 小時前`
  return `${Math.floor(hours / 24)} 日前`
}

/** Only web links reach the page, whatever the data file says. */
export const safeUrl = (url: string) => (/^https?:\/\//.test(url) ? url : undefined)

export const failedSources = (data: Data) =>
  Object.keys(data.sources).filter((name) => !data.sources[name].ok)
