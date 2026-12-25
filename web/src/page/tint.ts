/** The bar takes the colours of the part of the page it stands on. Parts carry them as --bg and --ink. */
export function tinted(parts: HTMLElement[], home?: { bg: string; ink: string }) {
  const root = document.documentElement
  const theme = document.querySelector<HTMLMetaElement>('meta[name=theme-color]')!
  const bar = document.querySelector<HTMLElement>('#bar')!
  const tint = () => {
    const line = bar.offsetHeight * 0.6
    const under = parts.find((p) => { const r = p.getBoundingClientRect(); return r.top <= line && r.bottom > line })
    const s = under && getComputedStyle(under)
    const bg = s?.getPropertyValue('--bg').trim() || home?.bg
    const ink = s?.getPropertyValue('--ink').trim() || home?.ink
    if (!bg || !ink || root.style.getPropertyValue('--ground') === bg) return
    root.style.setProperty('--ground', bg)
    root.style.setProperty('--type', ink)
    theme.content = bg
  }
  let due = false
  addEventListener('scroll', () => {
    if (due) return
    due = true
    requestAnimationFrame(() => {
      due = false
      tint()
    })
  }, { passive: true })
  addEventListener('resize', tint)
  tint()
  return tint
}
/** Marks things when they are seen for the first time. */
export function once(q: string, then: (el: HTMLElement) => void) {
  const eye = new IntersectionObserver((seen) => {
    for (const s of seen) if (s.isIntersecting) {
      eye.unobserve(s.target)
      then(s.target as HTMLElement)
    }
  }, { rootMargin: '0px 0px -14% 0px' })
  document.querySelectorAll<HTMLElement>(q).forEach((p) => eye.observe(p))
}
