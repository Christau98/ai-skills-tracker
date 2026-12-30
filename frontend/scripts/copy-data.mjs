// The page loads data/latest.json as a static file, so put a copy where Vite serves it.
import { cpSync, existsSync, mkdirSync } from 'node:fs'

const from = new URL('../../data/latest.json', import.meta.url)
if (!existsSync(from)) {
  console.error('No data yet. In backend/, run: python -m app.jobs.ingest')
  process.exit(1)
}
mkdirSync(new URL('../public/data/', import.meta.url), { recursive: true })
cpSync(from, new URL('../public/data/latest.json', import.meta.url))
