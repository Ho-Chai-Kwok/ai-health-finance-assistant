// Turning the meal log (one row per food, UTC timestamps) into what the
// screens show: readable names, local times, and days with totals.

// "rice, fried, nfs" -> "Rice, fried"; AI estimates lose their suffix.
export function prettyFood(name) {
  let n = String(name || '').replace(/ \(ai estimate\)$/i, '')
  n = n.replace(/,\s*(nfs|ns as to [^,]*)\b/gi, '').replace(/\s*,\s*$/, '').trim()
  return n ? n[0].toUpperCase() + n.slice(1) : 'Food'
}

export function entryTitle(entry) {
  return `${prettyFood(entry.food)}${entry.source === 'scan' ? ' (scan)' : ''}`
}

const pad = (x) => String(x).padStart(2, '0')

// Local calendar day of an ISO timestamp, as YYYY-MM-DD.
export function localDay(iso) {
  const d = new Date(iso)
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

export function timeLabel(iso) {
  const d = new Date(iso)
  return `${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function todayKey() {
  return localDay(new Date().toISOString())
}

export function dayLabel(key) {
  const today = todayKey()
  const y = new Date(); y.setDate(y.getDate() - 1)
  if (key === today) return 'Today'
  if (key === localDay(y.toISOString())) return 'Yesterday'
  const [yy, mm, dd] = key.split('-').map(Number)
  return new Date(yy, mm - 1, dd).toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'short' })
}

const sum = (entries, k) => entries.reduce((a, e) => a + (e[k] || 0), 0)

export function totals(entries) {
  return {
    calories: sum(entries, 'calories'), protein: sum(entries, 'protein'),
    carbs: sum(entries, 'carbs'), fat: sum(entries, 'fat'), count: entries.length,
  }
}

// [{ key, label, entries, totals }] newest day first.
export function groupByDay(history) {
  const days = new Map()
  for (const e of history || []) {
    if (!e.logged_at) continue
    const key = localDay(e.logged_at)
    if (!days.has(key)) days.set(key, [])
    days.get(key).push(e)
  }
  return [...days.entries()]
    .sort((a, b) => (a[0] < b[0] ? 1 : -1))
    .map(([key, entries]) => ({ key, label: dayLabel(key), entries, totals: totals(entries) }))
}

// Within a day: scanned foods and foods added by search, each with totals.
export function bySource(entries) {
  return [
    { key: 'scan',   label: 'Scanned',        icon: 'camera' },
    { key: 'manual', label: 'Added manually', icon: 'create' },
  ].map(g => {
    const list = entries.filter(e => (e.source === 'scan' ? 'scan' : 'manual') === g.key)
    return { ...g, entries: list, totals: totals(list) }
  }).filter(g => g.entries.length)
}

export function confirmDelete(message) {
  // Web build: the browser's own confirm dialog.
  return typeof window !== 'undefined' && window.confirm ? window.confirm(message) : true
}
