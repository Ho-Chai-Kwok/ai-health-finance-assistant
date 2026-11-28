import { useEffect, useRef, useState } from 'react'

// Zoom into a photo and drag it so only the food is in the frame. Web
// only (like the rest of the scanner): mouse drag / touch drag to move,
// wheel / pinch / slider / buttons to zoom. Reports the framed part in
// the image's own pixels so cropToFile can cut it out before analysis.

const MIN_ZOOM = 1
const MAX_ZOOM = 4
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v))

export default function PhotoCropper({ uri, onChange }) {
  const boxRef = useRef(null)
  const [box, setBox] = useState({ w: 300, h: 300 })
  const [nat, setNat] = useState(null) // natural image size
  const [zoom, setZoom] = useState(1)
  const [pan, setPan] = useState({ x: 0, y: 0 })
  const drag = useRef(null)
  const pointers = useRef(new Map())

  // Viewport: as wide as the screen allows, square, at most 340 px.
  useEffect(() => {
    const measure = () => {
      const w = Math.min(boxRef.current?.parentElement?.clientWidth || 300, 340)
      setBox({ w, h: w })
    }
    measure()
    window.addEventListener('resize', measure)
    return () => window.removeEventListener('resize', measure)
  }, [])

  useEffect(() => {
    const img = new window.Image()
    img.onload = () => setNat({ w: img.naturalWidth, h: img.naturalHeight })
    img.src = uri
    setZoom(1); setPan({ x: 0, y: 0 })
  }, [uri])

  const base = nat ? Math.max(box.w / nat.w, box.h / nat.h) : 1 // "cover" fit
  const s = base * zoom
  const dispW = nat ? nat.w * s : box.w
  const dispH = nat ? nat.h * s : box.h
  const clampPan = (p, sw = dispW, sh = dispH) => ({
    x: clamp(p.x, -(sw - box.w) / 2, (sw - box.w) / 2),
    y: clamp(p.y, -(sh - box.h) / 2, (sh - box.h) / 2),
  })
  const left = (box.w - dispW) / 2 + pan.x
  const top = (box.h - dispH) / 2 + pan.y

  // Tell the parent what's framed, in natural pixels.
  useEffect(() => {
    if (!nat || !onChange) return
    onChange({ zoom, sx: -left / s, sy: -top / s, sw: box.w / s, sh: box.h / s })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nat, zoom, pan.x, pan.y, box.w])

  const setZoomKeepingCentre = (z) => {
    const nz = clamp(z, MIN_ZOOM, MAX_ZOOM)
    const k = nz / zoom
    const nw = nat ? nat.w * base * nz : box.w
    const nh = nat ? nat.h * base * nz : box.h
    setZoom(nz)
    setPan(p => clampPan({ x: p.x * k, y: p.y * k }, nw, nh))
  }

  const onPointerDown = (e) => {
    e.currentTarget.setPointerCapture?.(e.pointerId)
    pointers.current.set(e.pointerId, { x: e.clientX, y: e.clientY })
    drag.current = { x: e.clientX, y: e.clientY, pan, zoom, dist: null }
    if (pointers.current.size === 2) {
      const [a, b] = [...pointers.current.values()]
      drag.current.dist = Math.hypot(a.x - b.x, a.y - b.y)
    }
  }
  const onPointerMove = (e) => {
    if (!drag.current || !pointers.current.has(e.pointerId)) return
    pointers.current.set(e.pointerId, { x: e.clientX, y: e.clientY })
    if (pointers.current.size === 2 && drag.current.dist) {
      const [a, b] = [...pointers.current.values()]
      setZoomKeepingCentre(drag.current.zoom * (Math.hypot(a.x - b.x, a.y - b.y) / drag.current.dist))
      return
    }
    const d = drag.current
    setPan(clampPan({ x: d.pan.x + (e.clientX - d.x), y: d.pan.y + (e.clientY - d.y) }))
  }
  const onPointerUp = (e) => {
    pointers.current.delete(e.pointerId)
    if (pointers.current.size === 0) drag.current = null
  }
  const onWheel = (e) => {
    e.preventDefault?.()
    setZoomKeepingCentre(zoom * (e.deltaY < 0 ? 1.1 : 1 / 1.1))
  }

  return (
    <div ref={boxRef} style={{ width: box.w, margin: '0 auto', fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif' }}>
      <div
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        onPointerCancel={onPointerUp}
        onWheel={onWheel}
        aria-label="Photo: drag to move, zoom to frame the food"
        style={{
          position: 'relative', width: box.w, height: box.h, overflow: 'hidden',
          borderRadius: 14, background: '#000', touchAction: 'none',
          cursor: zoom > 1 ? 'grab' : 'default', userSelect: 'none',
        }}
      >
        <img
          src={uri}
          alt="Your food photo"
          draggable={false}
          style={{ position: 'absolute', left, top, width: dispW, height: dispH, maxWidth: 'none', pointerEvents: 'none' }}
        />
        <div style={{
          position: 'absolute', inset: 0, border: '2px solid rgba(255,255,255,0.7)',
          borderRadius: 14, pointerEvents: 'none',
        }} />
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 10 }}>
        <button type="button" onClick={() => setZoomKeepingCentre(zoom / 1.25)} aria-label="Zoom out" style={btn}>−</button>
        <input
          type="range" min={MIN_ZOOM} max={MAX_ZOOM} step={0.05} value={zoom}
          onChange={e => setZoomKeepingCentre(parseFloat(e.target.value))}
          aria-label="Zoom" style={{ flex: 1 }}
        />
        <button type="button" onClick={() => setZoomKeepingCentre(zoom * 1.25)} aria-label="Zoom in" style={btn}>+</button>
        <button type="button" onClick={() => { setZoom(1); setPan({ x: 0, y: 0 }) }} style={{ ...btn, width: 'auto', padding: '0 10px', fontSize: 13 }}>Reset</button>
      </div>
      <div style={{ fontSize: 12, color: '#8E8E93', textAlign: 'center', marginTop: 4 }}>
        {zoom > 1 ? `${zoom.toFixed(1)}× · drag to move. Only the framed part is analysed.` : 'Zoom in and drag to frame just the food'}
      </div>
    </div>
  )
}

const btn = {
  width: 34, height: 34, borderRadius: 17, border: '1px solid #E5E5EA',
  background: '#fff', fontSize: 18, cursor: 'pointer', lineHeight: '30px',
  fontFamily: 'inherit', color: '#1C1C1E',
}

// Cut the framed part out of the photo. Returns the original file when
// not zoomed (nothing to cut), otherwise a JPEG of the framed square.
export async function cropToFile(uri, crop, originalFile) {
  if (!crop || crop.zoom <= 1.001) return { file: originalFile, uri }
  const img = await new Promise((resolve, reject) => {
    const i = new window.Image()
    i.onload = () => resolve(i)
    i.onerror = reject
    i.src = uri
  })
  const size = Math.round(Math.min(1024, crop.sw))
  const canvas = document.createElement('canvas')
  canvas.width = size
  canvas.height = Math.round(size * (crop.sh / crop.sw))
  canvas.getContext('2d').drawImage(img, crop.sx, crop.sy, crop.sw, crop.sh, 0, 0, canvas.width, canvas.height)
  const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.92))
  const file = new File([blob], 'food-crop.jpg', { type: 'image/jpeg' })
  return { file, uri: URL.createObjectURL(blob) }
}
