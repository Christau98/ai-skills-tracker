import { METRIC_NAMES, REVIEW_NAMES, ago, compact, safeUrl, sourceName } from './lib'
import type { Skill, Tip } from './types'

const link = 'font-bold break-words underline decoration-rule decoration-2 underline-offset-4'

export function SkillRow({ skill, rank, showSource }: { skill: Skill; rank?: number; showSource: boolean }) {
  return (
    <li className="flex gap-3 border-t border-rule px-4 py-4">
      {rank && (
        <span className="w-9 shrink-0 text-2xl leading-7 font-black text-fare tabular-nums">{rank}</span>
      )}
      <div className="min-w-0 flex-1">
        <div className="flex items-start justify-between gap-3">
          <a className={link} href={safeUrl(skill.url)} target="_blank" rel="noopener noreferrer">
            {skill.name}
          </a>
          {skill.metric !== null && (
            <span className="shrink-0 text-sm tabular-nums">
              <b>{compact(skill.metric)}</b> {METRIC_NAMES[skill.source]}
            </span>
          )}
        </div>
        <p className="text-sm break-words text-muted">
          {skill.owner}
          {showSource && `（${sourceName(skill.source)}）`}
        </p>
        {skill.description && <p className="mt-1.5 leading-relaxed break-words">{skill.description}</p>}
        <p className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted">
          {skill.new_since && (
            <span className="rounded-sm bg-tag px-1.5 font-bold text-[#14231d]">新，{ago(skill.new_since)}</span>
          )}
          <span>{REVIEW_NAMES[skill.review]}</span>
        </p>
      </div>
    </li>
  )
}

export function TipRow({ tip }: { tip: Tip }) {
  return (
    <li className="border-t border-rule px-4 py-4">
      <a className={link} href={safeUrl(tip.url)} target="_blank" rel="noopener noreferrer">
        {tip.title}
      </a>
      {tip.summary && <p className="mt-1.5 leading-relaxed break-words">{tip.summary}</p>}
      <p className="mt-2 flex flex-wrap gap-x-3 text-sm text-muted">
        <span>{sourceName(tip.source)}</span>
        <span>{ago(tip.published_at)}</span>
        {tip.discussion_url && (
          <a className="underline" href={safeUrl(tip.discussion_url)} target="_blank" rel="noopener noreferrer">
            討論（{tip.points} 分）
          </a>
        )}
      </p>
    </li>
  )
}
