import { createElement as h, useState } from 'react'

// Lightweight SVG charts for the Trading screen (web build): price with
// 20/50-day averages and a 1M/3M/6M switch, RSI with its 30/70 bands, and
// the score breakdown. No chart library needed.

const W = 340
const C = { close: '#4DA3FF', sma20: '#FF9F0A', sma50: '#BF5AF2', grid: '#2A2A2A', text: '#9A9A9A' }
const RANGES = [['1M', 21], ['3M', 63], ['6M', 126]]

function path(values, x, y) {
  let d = '', pen = false
  values.forEach((v, i) => {
    if (v == null) { pen = false; return }
    d += `${pen ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`
    pen = true
  })
  return d
}

const fmtDate = (s) => {
  const [y, m, d] = s.split('-').map(Number)
  return new Date(y, m - 1, d).toLocaleDateString(undefined, { day: 'numeric', month: 'short' })
}

export function PriceChart({ chart }) {
  const [range, setRange] = useState(63)
  if (!chart?.dates?.length) return null
  const n = Math.min(range, chart.dates.length)
  const slice = (k) => chart[k].slice(-n)
  const close = slice('close'), s20 = slice('sma20'), s50 = slice('sma50'), dates = slice('dates')
  const all = [...close, ...s20, ...s50].filter(v => v != null)
  const lo = Math.min(...all), hi = Math.max(...all), pad = (hi - lo) * 0.08 || 1
  const H = 170, L = 6, R = 44, T = 8, B = 20
  const x = (i) => L + (i / Math.max(1, n - 1)) * (W - L - R)
  const y = (v) => T + (1 - (v - (lo - pad)) / (hi - lo + 2 * pad)) * (H - T - B)
  const first = close.find(v => v != null), last = close[close.length - 1]
  const chg = first ? ((last - first) / first) * 100 : 0
  const ticks = [hi, (hi + lo) / 2, lo]

  return h('div', { style: box },
    h('div', { style: rowBetween },
      h('div', { style: { color: '#fff', fontWeight: 600, fontSize: 14 } }, 'Price',
        h('span', { style: { color: chg >= 0 ? '#30D158' : '#FF453A', marginLeft: 8, fontSize: 13 } },
          `${chg >= 0 ? '+' : ''}${chg.toFixed(1)}%`)),
      h('div', { style: { display: 'flex', gap: 4 } }, RANGES.map(([label, days]) =>
        h('button', {
          key: label, type: 'button', onClick: () => setRange(days),
          style: { ...chip, ...(range === days ? chipOn : {}) },
        }, label)))),
    h('svg', { width: '100%', viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': `Price chart, last ${n} trading days` },
      ticks.map((t, i) => h('g', { key: i },
        h('line', { x1: L, x2: W - R, y1: y(t), y2: y(t), stroke: C.grid, strokeWidth: 1 }),
        h('text', { x: W - R + 4, y: y(t) + 4, fill: C.text, fontSize: 10 }, t >= 1000 ? t.toFixed(0) : t.toFixed(2)))),
      h('path', { d: path(s50, x, y), fill: 'none', stroke: C.sma50, strokeWidth: 1.4, strokeDasharray: '4 3' }),
      h('path', { d: path(s20, x, y), fill: 'none', stroke: C.sma20, strokeWidth: 1.4 }),
      h('path', { d: path(close, x, y), fill: 'none', stroke: C.close, strokeWidth: 2 }),
      [0, Math.floor((n - 1) / 2), n - 1].map((i, k) =>
        h('text', { key: k, x: x(i), y: H - 5, fill: C.text, fontSize: 10, textAnchor: k === 0 ? 'start' : k === 2 ? 'end' : 'middle' }, fmtDate(dates[i])))),
    h('div', { style: legend },
      [['Price', C.close], ['20-day avg', C.sma20], ['50-day avg', C.sma50]].map(([label, color]) =>
        h('span', { key: label, style: { display: 'flex', alignItems: 'center', gap: 4 } },
          h('span', { style: { width: 12, height: 3, background: color, borderRadius: 2, display: 'inline-block' } }), label))))
}

export function RsiChart({ chart }) {
  if (!chart?.rsi?.length) return null
  const vals = chart.rsi.slice(-63), n = vals.length
  const H = 90, L = 6, R = 44, T = 6, B = 6
  const x = (i) => L + (i / Math.max(1, n - 1)) * (W - L - R)
  const y = (v) => T + (1 - v / 100) * (H - T - B)
  const last = [...vals].reverse().find(v => v != null)
  const zone = last > 70 ? ['Overbought', '#FF453A'] : last < 30 ? ['Oversold', '#30D158'] : ['Neutral', C.text]
  return h('div', { style: box },
    h('div', { style: rowBetween },
      h('div', { style: { color: '#fff', fontWeight: 600, fontSize: 14 } }, 'RSI (14-day, 3 months)'),
      h('div', { style: { color: zone[1], fontSize: 13 } }, `${last?.toFixed(0) ?? '-'} · ${zone[0]}`)),
    h('svg', { width: '100%', viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': `RSI chart, currently ${last?.toFixed(0)}` },
      h('rect', { x: L, width: W - L - R, y: y(100), height: y(70) - y(100), fill: 'rgba(255,69,58,0.10)' }),
      h('rect', { x: L, width: W - L - R, y: y(30), height: y(0) - y(30), fill: 'rgba(48,209,88,0.10)' }),
      [70, 30].map(t => h('g', { key: t },
        h('line', { x1: L, x2: W - R, y1: y(t), y2: y(t), stroke: C.grid, strokeDasharray: '3 3' }),
        h('text', { x: W - R + 4, y: y(t) + 4, fill: C.text, fontSize: 10 }, t))),
      h('path', { d: path(vals, x, y), fill: 'none', stroke: '#FFD60A', strokeWidth: 1.8 })))
}

export function ScoreBreakdown({ score, factors }) {
  if (score == null || !factors) return null
  const pct = (score + 100) / 2 // -100..100 -> 0..100
  return h('div', { style: box },
    h('div', { style: rowBetween },
      h('div', { style: { color: '#fff', fontWeight: 600, fontSize: 14 } }, 'Score'),
      h('div', { style: { color: score >= 25 ? '#30D158' : score <= -25 ? '#FF453A' : '#FF9F0A', fontWeight: 700 } },
        `${score > 0 ? '+' : ''}${score} / 100`)),
    h('div', { style: { position: 'relative', height: 10, borderRadius: 5, margin: '10px 0 4px',
      background: 'linear-gradient(90deg, #FF453A 0%, #FF453A 37.5%, #FF9F0A 37.5%, #FF9F0A 62.5%, #30D158 62.5%, #30D158 100%)' } },
      h('div', { style: { position: 'absolute', left: `calc(${pct}% - 6px)`, top: -3, width: 12, height: 16,
        borderRadius: 4, background: '#fff', boxShadow: '0 0 0 2px #0f0f0f' } })),
    h('div', { style: { ...rowBetween, color: C.text, fontSize: 11, marginBottom: 8 } },
      h('span', null, 'SELL ≤ −25'), h('span', null, 'HOLD'), h('span', null, 'BUY ≥ +25')),
    factors.map((f, i) => h('div', { key: i, style: { display: 'flex', gap: 10, padding: '6px 0', borderTop: '1px solid #222' } },
      h('div', { style: { width: 34, textAlign: 'right', fontWeight: 700, fontSize: 13, color: f.points > 0 ? '#30D158' : '#FF453A' } },
        `${f.points > 0 ? '+' : ''}${f.points}`),
      h('div', { style: { flex: 1 } },
        h('div', { style: { color: '#fff', fontSize: 13 } }, f.factor),
        h('div', { style: { color: C.text, fontSize: 12 } }, f.detail)))))
}

const font = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
const box = { background: '#1A1A1A', borderRadius: 12, padding: 12, marginTop: 12, fontFamily: font }
const rowBetween = { display: 'flex', justifyContent: 'space-between', alignItems: 'center' }
const legend = { display: 'flex', gap: 14, color: C.text, fontSize: 11, marginTop: 6 }
const chip = { border: '1px solid #333', background: 'transparent', color: C.text, borderRadius: 12,
  padding: '3px 9px', fontSize: 12, cursor: 'pointer', fontFamily: font }
const chipOn = { background: '#4DA3FF', borderColor: '#4DA3FF', color: '#fff' }
