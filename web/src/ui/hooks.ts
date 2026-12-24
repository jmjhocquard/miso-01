import { useEffect, useRef, useState, type RefObject } from 'react'
import type { Orbit } from '../logic/orbit'

export function useMedia(query: string): boolean {
  const [on, set] = useState(() => matchMedia(query).matches)
  useEffect(() => {
    const m = matchMedia(query)
    const f = () => set(m.matches)
    f()
    m.addEventListener('change', f)
    return () => m.removeEventListener('change', f)
  }, [query])
  return on
}

/** True while any part of the element is on screen: the scene stops drawing when it is not. */
export function useOnScreen(ref: RefObject<HTMLElement | null>): boolean {
  const [on, set] = useState(true)
  useEffect(() => {
    if (!ref.current) return
    const o = new IntersectionObserver(([e]) => set(e.isIntersecting), { threshold: 0.02 })
    o.observe(ref.current)
    return () => o.disconnect()
  }, [ref])
  return on
}

/**
 * Turning and zooming. One finger or the mouse turns the toy, two fingers or ctrl + wheel zoom.
 * The plain wheel and a vertical swipe keep scrolling the page.
 */
export function useOrbitInput(ref: RefObject<HTMLElement | null>, orbit: Orbit, wake: () => void, look: (x: number, y: number) => void) {
  const live = useRef({ wake, look })
  live.current = { wake, look }
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const held = new Map<number, { x: number; y: number }>()
    let gap = 0
    const spread = () => {
      const [a, b] = [...held.values()]
      return Math.hypot(a.x - b.x, a.y - b.y)
    }
    const down = (e: PointerEvent) => {
      if (e.button !== 0) return
      held.set(e.pointerId, { x: e.clientX, y: e.clientY })
      el.setPointerCapture(e.pointerId)
      if (held.size === 2) gap = spread()
      el.dataset.held = ''
    }
    const move = (e: PointerEvent) => {
      const r = el.getBoundingClientRect()
      if (e.pointerType === 'mouse') live.current.look(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2)
      const p = held.get(e.pointerId)
      if (!p) return
      const dx = e.clientX - p.x
      const dy = e.clientY - p.y
      held.set(e.pointerId, { x: e.clientX, y: e.clientY })
      if (held.size === 1) {
        const k = 5.2 / Math.min(r.width, 900)
        orbit.drag(-dx * k, dy * k * 0.7)
      } else if (held.size === 2) {
        const now = spread()
        if (gap > 0 && now > 0) orbit.zoom(gap / now)
        gap = now
      }
      live.current.wake()
    }
    const up = (e: PointerEvent) => {
      held.delete(e.pointerId)
      gap = 0
      if (!held.size) delete el.dataset.held
    }
    const wheel = (e: WheelEvent) => {
      if (!e.ctrlKey && !e.metaKey) return
      e.preventDefault()
      orbit.zoom(Math.exp(Math.max(-60, Math.min(60, e.deltaY)) * 0.006))
      live.current.wake()
    }
    const key = (e: KeyboardEvent) => {
      if (e.target !== el || e.altKey || e.ctrlKey || e.metaKey) return
      const step = Math.PI / 12
      if (e.key === 'ArrowLeft') orbit.drag(-step, 0)
      else if (e.key === 'ArrowRight') orbit.drag(step, 0)
      else if (e.key === 'ArrowUp') orbit.drag(0, step / 2)
      else if (e.key === 'ArrowDown') orbit.drag(0, -step / 2)
      else if (e.key === '+' || e.key === '=') orbit.zoom(1 / 1.25)
      else if (e.key === '-') orbit.zoom(1.25)
      else return
      e.preventDefault()
      live.current.wake()
    }
    el.addEventListener('pointerdown', down)
    el.addEventListener('pointermove', move)
    el.addEventListener('pointerup', up)
    el.addEventListener('pointercancel', up)
    el.addEventListener('wheel', wheel, { passive: false })
    el.addEventListener('keydown', key)
    return () => {
      el.removeEventListener('pointerdown', down)
      el.removeEventListener('pointermove', move)
      el.removeEventListener('pointerup', up)
      el.removeEventListener('pointercancel', up)
      el.removeEventListener('wheel', wheel)
      el.removeEventListener('keydown', key)
    }
  }, [ref, orbit])
}
