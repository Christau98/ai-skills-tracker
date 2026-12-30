// The shape of data/latest.json. Keep in step with backend/app/models.py.
export interface Skill {
  id: string
  source: string
  name: string
  owner: string
  url: string
  description: string
  review: 'none' | 'listed' | 'not_flagged'
  metric: number | null
  created_at: string | null
  new_since: string | null
}

export interface Tip {
  id: string
  source: string
  title: string
  url: string
  summary: string
  published_at: string
  discussion_url: string | null
  points: number | null
}

export interface Data {
  updated_at: string
  sources: Record<string, { ok: boolean; last_ok: string | null }>
  skills: Skill[]
  tips: Tip[]
}
