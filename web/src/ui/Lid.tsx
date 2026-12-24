import { useEffect, useState } from 'react'
import { Wordmark } from './Marks'

/** The page starts as one closed eyelid. It lifts a little while the toy loads and opens when it is ready. */
export function Lid({ progress, open, reduced }: { progress: number; open: boolean; reduced: boolean }) {
  const [gone, setGone] = useState(false)
  useEffect(() => {
    if (!open) return
    const t = setTimeout(() => setGone(true), reduced ? 250 : 1150)
    return () => clearTimeout(t)
  }, [open, reduced])
  if (gone) return null
  return (
    <div className="lid" data-open={open} style={{ '--lift': open ? 1 : progress * 0.16 } as React.CSSProperties} {...(open ? { 'aria-hidden': true } : { role: 'progressbar', 'aria-label': 'Loading MISO', 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': Math.round(progress * 100) })}>
      <svg className="lid-skin" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        <path d="M0 0H100V91Q50 107 0 91Z" fill="var(--paint)" />
        <path d="M0 91Q50 107 100 91" fill="none" stroke="var(--ink)" strokeWidth="14" vectorEffect="non-scaling-stroke" />
      </svg>
      <Wordmark className="lid-word" />
    </div>
  )
}
