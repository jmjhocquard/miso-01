export type Quality = 'desktop' | 'mobile'

/** Light files for phones and small machines; `?quality=mobile` or `?quality=desktop` overrides the choice. */
export function chooseQuality(): Quality {
  const asked = new URLSearchParams(location.search).get('quality')
  if (asked === 'mobile' || asked === 'desktop') return asked
  const nav = navigator as Navigator & { deviceMemory?: number }
  const small = matchMedia('(pointer: coarse)').matches && Math.min(innerWidth, innerHeight) < 900
  return small || (nav.deviceMemory ?? 8) <= 4 || (nav.hardwareConcurrency ?? 8) <= 4 ? 'mobile' : 'desktop'
}
