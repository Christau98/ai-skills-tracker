import { expect, test } from 'vitest'
import { ago, compact, matches, newest, popular, safeUrl } from './lib'
import type { Skill } from './types'

const skill = (changes: Partial<Skill>): Skill => ({
  id: 'x', source: 'github', name: 'PDF tools', owner: 'someone', url: 'https://x.com',
  description: 'Fill forms', review: 'none', metric: null, created_at: null, new_since: null,
  ...changes,
})

test('popular ranks one source, unknown counts last', () => {
  const list = [skill({ id: 'a' }), skill({ id: 'b', metric: 5 }), skill({ id: 'c', source: 'clawhub', metric: 9 })]
  expect(popular(list, 'github').map((s) => s.id)).toEqual(['b', 'a'])
})

test('newest keeps new skills of one source, most used first', () => {
  const list = [
    skill({ id: 'a' }),
    skill({ id: 'b', new_since: '2026-12-01T00:00:00Z' }),
    skill({ id: 'c', new_since: '2026-12-02T00:00:00Z' }),
    skill({ id: 'd', new_since: '2026-12-01T00:00:00Z', metric: 9 }),
    skill({ id: 'e', new_since: '2026-12-02T00:00:00Z', source: 'clawhub' }),
  ]
  expect(newest(list, 'github').map((s) => s.id)).toEqual(['d', 'c', 'b'])
})

test('search needs every word, in any order', () => {
  expect(matches(skill({}), 'forms pdf')).toBe(true)
  expect(matches(skill({}), 'pdf excel')).toBe(false)
})

test('numbers and times', () => {
  expect([999, 1000, 12_345, 999_499, 999_500, 1_500_000].map(compact)).toEqual(['999', '1k', '12.3k', '999k', '1m', '1.5m'])
  const now = Date.parse('2026-12-30T12:00:00Z')
  expect(ago('2026-12-30T11:30:00Z', now)).toBe('啱啱')
  expect(ago('2026-12-28T11:00:00Z', now)).toBe('2 日前')
})

test('only web links are allowed', () => {
  expect(safeUrl('javascript:alert(1)')).toBeUndefined()
})
