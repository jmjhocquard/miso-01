import { useId } from 'react'
import { NUMBER, WORD } from './lettering'

/** The lettering of the carton, drawn with its own round strokes. */
export function Wordmark({ number = false, className }: { number?: boolean; className?: string }) {
  const m = 9
  const w = WORD.width + (number ? 46 + NUMBER.width * 0.5 : 0)
  return (
    <svg className={className} viewBox={`${-m} ${-m} ${w + 2 * m} ${100 + 2 * m}`} aria-hidden="true" focusable="false">
      <g fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round">
        <path d={WORD.d} strokeWidth="15" />
        {number && <path d={NUMBER.d} strokeWidth="19" transform={`translate(${WORD.width + 46} 50) scale(.5)`} />}
      </g>
    </svg>
  )
}

/**
 * One of MISO's eyes. `lid` is how far the upper lid has come down: 0 wide open, 1 shut on the lower lid.
 * The colours come from the edition on show.
 */
export function Eye({ lid, size = 40, gaze = 0 }: { lid: number; size?: number; gaze?: number }) {
  const id = useId()
  return (
    <svg className="eye" width={size} height={size} viewBox="0 0 64 64" aria-hidden="true" focusable="false">
      <defs>
        <clipPath id={id}>
          <circle cx="32" cy="32" r="29" />
        </clipPath>
      </defs>
      <g clipPath={`url(#${id})`}>
        <rect width="64" height="64" fill="var(--white)" />
        <g style={{ transform: `translateX(${gaze}px)` }}>
          <circle cx="32" cy="33" r="18" fill="var(--iris)" />
          <circle cx="32" cy="33" r="13" fill="var(--ink)" />
          <circle cx="26" cy="33" r="3.6" fill="var(--white)" />
        </g>
        <path d="M0 50Q32 62 64 50V70H0Z" fill="var(--paint)" />
        <g className="eye-lid" style={{ transform: `translateY(${(1 - lid) * -45}px)` }}>
          <path d="M-4 -30H68V46Q32 58 -4 46Z" fill="var(--paint)" />
          <path d="M-4 46Q32 58 68 46" fill="none" stroke="var(--ink)" strokeWidth="4.5" />
        </g>
      </g>
      <circle cx="32" cy="32" r="29.5" fill="none" stroke="var(--ink)" strokeOpacity=".28" strokeWidth="1.5" />
    </svg>
  )
}

/** Edition chip: a soybean in the skin colour, dipped in the paint colour. */
export function Bean({ skin, paint, ink, size = 44 }: { skin: string; paint: string; ink: string; size?: number }) {
  const id = useId()
  return (
    <svg width={size} height={size * 0.8} viewBox="0 0 60 48" aria-hidden="true" focusable="false">
      <clipPath id={id}>
        <ellipse cx="30" cy="24" rx="27" ry="21" transform="rotate(-14 30 24)" />
      </clipPath>
      <g clipPath={`url(#${id})`}>
        <rect width="60" height="48" fill={skin} />
        <path d="M-2 -2H46C44 10 36 12 30 20C24 29 12 26 -2 34Z" fill={paint} />
        <path d="M37 33q6 -1 10 -5" stroke={ink} strokeWidth="4" strokeLinecap="round" fill="none" />
      </g>
    </svg>
  )
}
