/** Cubic Bezier easing as a function, for everything that is not CSS. */
export function bezier(x1: number, y1: number, x2: number, y2: number) {
  const at = (a: number, b: number, t: number) => ((1 - 3 * b + 3 * a) * t + (3 * b - 6 * a)) * t * t + 3 * a * t
  return (x: number) => {
    if (x <= 0) return 0
    if (x >= 1) return 1
    let lo = 0
    let hi = 1
    for (let i = 0; i < 22; i++) {
      const t = (lo + hi) / 2
      if (at(x1, x2, t) < x) lo = t
      else hi = t
    }
    return at(y1, y2, (lo + hi) / 2)
  }
}
/** Seconds. The same values as in styles/tokens.css. */
export const TIME = { blink: 0.14, glance: 0.38, lid: 0.9, settle: 1.6 } as const
export const EASE = { glance: bezier(0.3, 0, 0.1, 1), lid: bezier(0.7, 0, 0.15, 1), settle: bezier(0.35, 0, 0.1, 1) } as const
