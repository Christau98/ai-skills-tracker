import { useEffect, useState } from 'react'
import { SkillRow, TipRow } from './Rows'
import { ago, failedSources, matches, newest, popular, sourceName } from './lib'
import type { Data } from './types'

const TABS = [
  { id: 'popular', label: '熱門' },
  { id: 'new', label: '新出' },
  { id: 'tips', label: 'AI tips' },
] as const
type Tab = (typeof TABS)[number]['id']

const SKILL_SOURCES = ['github', 'clawhub', 'anthropic']
const PAGE_SIZE = 30

export function App() {
  const [data, setData] = useState<Data | null>(null)
  const [failed, setFailed] = useState(false)
  const [tab, setTab] = useState<Tab>('popular')
  const [source, setSource] = useState(SKILL_SOURCES[0])
  const [words, setWords] = useState('')
  const [shown, setShown] = useState(PAGE_SIZE)

  useEffect(() => {
    fetch('./data/latest.json', { cache: 'no-cache' })
      .then((response) => {
        if (!response.ok) throw new Error(String(response.status))
        return response.json()
      })
      .then(setData)
      .catch(() => setFailed(true))
  }, [])

  function change(update: () => void) {
    update()
    setShown(PAGE_SIZE)
  }

  return (
    <div className="mx-auto min-h-dvh max-w-2xl pb-16">
      <header className="bg-body px-4 pt-[max(1.25rem,env(safe-area-inset-top))] pb-4 text-white sm:mt-4 sm:rounded-t-xl">
        <h1 className="text-2xl font-black">AI Skills 追蹤</h1>
        <p className="mt-0.5 min-h-5 text-sm text-white/85">
          {data && `最後更新：${ago(data.updated_at)}`}
        </p>
      </header>

      <div className="sticky top-0 z-10 border-b border-rule bg-plate">
        <nav className="grid grid-cols-3" aria-label="版面">
          {TABS.map(({ id, label }) => (
            <button
              key={id}
              type="button"
              aria-current={tab === id ? 'page' : undefined}
              onClick={() => change(() => setTab(id))}
              className="min-h-12 cursor-pointer border-b-4 border-transparent font-medium text-muted aria-[current]:border-fare aria-[current]:font-bold aria-[current]:text-ink"
            >
              {label}
            </button>
          ))}
        </nav>
        <div className="px-4 py-2">
          <input
            type="search"
            value={words}
            onChange={(event) => change(() => setWords(event.target.value))}
            placeholder="搜尋"
            aria-label="搜尋"
            className="h-11 w-full rounded-md border border-rule bg-page px-3 text-base placeholder:text-muted"
          />
        </div>
      </div>

      <main className="bg-plate">
        {failed && <Notice>載入唔到資料。檢查網絡，再重新整理頁面。</Notice>}
        {!data && !failed && <Notice>載入緊…</Notice>}
        {data && (
          <>
            {failedSources(data).length > 0 && (
              <p className="border-b border-rule px-4 py-3 text-sm text-muted">
                今次更新唔到：{failedSources(data).map(sourceName).join('、')}。如果之前有資料，會顯示舊嘅。
              </p>
            )}
            {tab === 'popular' && (
              <div className="flex gap-2 overflow-x-auto px-4 py-3" role="group" aria-label="來源">
                {SKILL_SOURCES.map((name) => (
                  <button
                    key={name}
                    type="button"
                    aria-pressed={source === name}
                    onClick={() => change(() => setSource(name))}
                    className="min-h-11 shrink-0 cursor-pointer rounded-md border border-rule px-3 text-sm aria-pressed:border-body aria-pressed:bg-body aria-pressed:font-bold aria-pressed:text-white"
                  >
                    {sourceName(name)}
                  </button>
                ))}
              </div>
            )}
            <List data={data} tab={tab} source={source} words={words.trim()} shown={shown} />
            <More data={data} tab={tab} source={source} words={words.trim()} shown={shown} onMore={() => setShown(shown + PAGE_SIZE)} />
          </>
        )}
      </main>

      <footer className="px-4 py-6 text-sm text-muted">
        熱門唔代表安全。安裝任何 skill 之前，先睇清楚佢嘅原始碼。
      </footer>
    </div>
  )
}

interface ListProps {
  data: Data
  tab: Tab
  source: string
  words: string
  shown: number
}

function select({ data, tab, source, words }: Omit<ListProps, 'shown'>) {
  if (tab === 'tips') return { skills: [], tips: data.tips.filter((t) => matches(t, words)) }
  const skills = tab === 'new' ? newest(data.skills) : popular(data.skills, source)
  // Rank before searching, so a result keeps its true place in the list.
  const ranked = skills.map((skill, index) => ({ skill, rank: index + 1 }))
  return { skills: ranked.filter(({ skill }) => matches(skill, words)), tips: [] }
}

function List(props: ListProps) {
  const { tab, words, shown } = props
  const { skills, tips } = select(props)

  if (skills.length + tips.length === 0) {
    if (words) return <Notice>搵唔到「{words}」。試下用英文或者少啲字。</Notice>
    if (tab === 'new') return <Notice>最近 14 日未見到新 skills。</Notice>
    return <Notice>呢個來源暫時未有資料。</Notice>
  }
  return (
    <ul>
      {skills.slice(0, shown).map(({ skill, rank }) => (
        <SkillRow
          key={skill.id}
          skill={skill}
          rank={tab === 'popular' && skill.metric !== null ? rank : undefined}
          showSource={tab === 'new'}
        />
      ))}
      {tips.slice(0, shown).map((tip) => (
        <TipRow key={tip.id} tip={tip} />
      ))}
    </ul>
  )
}

function More({ onMore, ...props }: ListProps & { onMore: () => void }) {
  const { skills, tips } = select(props)
  const left = skills.length + tips.length - props.shown
  if (left <= 0) return null
  return (
    <button
      type="button"
      onClick={onMore}
      className="min-h-12 w-full cursor-pointer border-t border-rule font-bold"
    >
      顯示更多（仲有 {left} 個）
    </button>
  )
}

function Notice({ children }: { children: React.ReactNode }) {
  return <p className="px-4 py-12 text-center text-muted">{children}</p>
}
