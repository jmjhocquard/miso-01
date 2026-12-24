import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState, type ComponentType, type CSSProperties } from 'react'
import { BOX_OPEN_VIEW, BOX_VIEW, EDITIONS, HOME, MOTION, PARTS, POSES, type Act, type Edition, type Part } from './content'
import { Orbit, type View } from './logic/orbit'
import { chooseQuality } from './logic/quality'
import { roomTone } from './logic/room'
import type { StageProps } from './scene/Stage'
import { Box, Detail, Play, type Mode } from './ui/Controls'
import { useMedia, useOnScreen, useOrbitInput } from './ui/hooks'
import { Lid } from './ui/Lid'
import { Wordmark } from './ui/Marks'
import { Pages } from './ui/Pages'

// the 3D engine is a separate file: the page, and browsers without WebGL, do not wait for it
const load = () => import('./scene/Stage')
const HERO = POSES[0]
/** Where controls stand on the floor of the picture: [share of the width, plus pixels] from the left and from the right. The shadow of the toy fades out there. */
const NO_LABELS: StageProps['labels'] = { left: [0, 0], right: [0, 0] }
const COLUMN_LABELS: StageProps['labels'] = { left: [0.034, 235], right: [0.034, 265] }
const SIDE_LABELS: StageProps['labels'] = { left: [0, 0], right: [0.48, 0] }
/** Lowest camera, in radians: any lower and the floor turns into a line. */
const LOW = -0.06
const find = (id: string) => [...POSES, ...MOTION].find((a) => a.id === id)!
const webgl = (() => {
  if (new URLSearchParams(location.search).has('nogl')) return false
  try {
    return !!document.createElement('canvas').getContext('webgl2')
  } catch {
    return false
  }
})()

if (webgl) load().catch(() => {}) // start fetching at once; the lazy component reports a failure
const Stage = lazy<ComponentType<StageProps>>(() => load().catch(() => ({ default: Broken })))
/** Stands in for the stage when its code could not be fetched. */
function Broken({ onError }: StageProps) {
  useEffect(() => onError(new Error('The 3D code did not load')), [])
  return null
}

export function App() {
  return (
    <>
      <a className="skip" href="#gallery">
        Skip the 3D viewer
      </a>
      <Viewer />
      <Pages />
    </>
  )
}

function Viewer() {
  const stage = useRef<HTMLElement>(null)
  const pad = useRef<HTMLDivElement>(null)
  const reduced = useMedia('(prefers-reduced-motion: reduce)')
  const low = useMedia('(max-height: 640px) and (min-aspect-ratio: 4/3)') // a phone held sideways or a low window
  const wide = useMedia('(min-width: 900px)')
  const onScreen = useOnScreen(stage)
  const quality = useMemo(chooseQuality, [])
  const orbit = useMemo(() => new Orbit(HOME, { polar: [LOW, 1.35], distance: [0.75, 7] }), [])
  const [mode, setMode] = useState<Mode>('play')
  const [act, setAct] = useState<Act>(HERO)
  const [take, setTake] = useState(0)
  const [face, setFace] = useState('own')
  const [edition, setEdition] = useState<Edition>(EDITIONS[0])
  const [light, setLight] = useState('studio')
  const [part, setPart] = useState<Part>(PARTS[0])
  const [boxOpen, setBoxOpen] = useState(false)
  const [paused, setPaused] = useState(false)
  const [view, setView] = useState<View>(HOME)
  const [progress, setProgress] = useState(0)
  const [run, setRun] = useState(0)
  const [state, setState] = useState<'loading' | 'ready' | 'failed'>(webgl ? 'loading' : 'failed')
  const wake = useRef<() => void>(() => {})
  const look = useRef<(x: number, y: number) => void>(() => {})
  useOrbitInput(pad, orbit, () => wake.current(), (x, y) => look.current(x, y))

  const touched = useRef(false)
  const doAct = useCallback((a: Act) => {
    touched.current = true
    setAct(a)
    setTake((n) => n + 1)
    setFace('own')
    setPaused(false)
  }, [])
  // It has just been woken up: a yawn, once the lid is out of the way and unless the visitor was quicker.
  const ready = useCallback(() => {
    setState('ready')
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches && !new URLSearchParams(location.search).has('still')) setTimeout(() => !touched.current && doAct(find('yawn')), 700)
  }, [doAct])
  const showPart = useCallback(
    (x: Part) => {
      setPart(x)
      setView(x.view)
      doAct(find(x.pose))
      orbit.limits.polar[0] = x.id === 'soles' ? -0.9 : LOW
    },
    [doAct, orbit],
  )
  const go = (m: Mode) => {
    setMode(m)
    setBoxOpen(false)
    orbit.limits.polar[0] = LOW
    if (m === 'detail') showPart(part)
    else {
      setView(m === 'box' ? { ...BOX_VIEW } : { ...HOME })
      doAct(HERO)
    }
  }
  // the camera goes up with a toy that hangs in the air
  const height = act.id === 'air' ? HOME.y + 0.18 : HOME.y
  useEffect(() => {
    if (mode !== 'play') return
    orbit.rise(height, reduced)
    wake.current()
  }, [mode, height, view, orbit, reduced])
  const home = () => {
    orbit.limits.polar[0] = mode === 'detail' && part.id === 'soles' ? -0.9 : LOW
    setView(mode === 'detail' ? { ...part.view } : mode === 'box' ? { ...(boxOpen ? BOX_OPEN_VIEW : BOX_VIEW) } : { ...HOME, y: height })
  }

  const tone = roomTone(edition, light)
  const vars = {
    '--skin': edition.skin,
    '--paint': edition.paint,
    '--leaf': edition.leaf,
    '--iris': edition.iris,
    '--ink': edition.ink,
    '--white': edition.white,
    '--wall': tone.wall,
    '--text': tone.dark ? '#FFF3DF' : edition.ink,
  } as CSSProperties
  useEffect(() => {
    document.querySelector('meta[name=theme-color]')?.setAttribute('content', tone.wall)
  }, [tone.wall])

  return (
    <main ref={stage} className="stage" data-mode={mode} data-ready={state === 'ready'} data-dark={tone.dark} style={vars}>
      <h1 className="sr">MISO / 01, a collectible vinyl figure</h1>
      {state !== 'failed' ? (
        <>
          <div ref={pad} className="pad" tabIndex={0} role="group" aria-label="3D view of MISO. Drag or use the arrow keys to turn it, plus and minus to zoom." aria-describedby="hint">
            <Suspense fallback={null}>
              <Stage
                key={run} quality={quality} edition={edition} act={act} take={take} face={face} light={light} part={mode === 'detail' ? part : null} view={view}
                inset={low ? { left: 0.04, right: 0.46, bottom: 0 } : wide ? (mode === 'play' ? { left: 0.25, right: 0.19, bottom: 0 } : { left: 0.38, right: 0, bottom: 0 }) : { left: 0, right: mode === 'box' ? 0.08 : 0, bottom: mode === 'play' ? 0.12 : boxOpen || (mode === 'detail' && part.id === 'soles') ? 0.29 : 0.36 }}
                labels={mode !== 'play' ? NO_LABELS : low ? SIDE_LABELS : wide ? COLUMN_LABELS : NO_LABELS}
                paused={paused || !onScreen} reduced={reduced} box={mode === 'box'} boxOpen={boxOpen} orbit={orbit} wake={wake} look={look}
                onProgress={setProgress} onReady={ready} onBeatEnd={() => setAct(HERO)} onLost={() => (setState('loading'), setProgress(0.2), setRun((n) => n + 1))} onError={(e) => (console.error(e), setState('failed'))}
              />
            </Suspense>
          </div>
          <Lid progress={progress} open={state === 'ready'} reduced={reduced} />
        </>
      ) : (
        <Fallback noWebgl={!webgl} />
      )}
      <header>
        <a className="word" href="#top" aria-label="MISO / 01, to the top">
          <Wordmark number />
        </a>
        {state !== 'failed' && (
          <div className="modes" role="group" aria-label="View">
            {(
              [
                ['play', 'Play'],
                ['detail', 'Look closer'],
                ['box', 'The box'],
              ] as const
            ).map(([id, name]) => (
              <button key={id} aria-pressed={mode === id} onClick={() => go(id)}>
                {name}
              </button>
            ))}
          </div>
        )}
        <nav aria-label="Page">
          <a href="#gallery">Gallery</a>
          <a href="#making">Making of</a>
          <a href="#downloads">Downloads</a>
        </nav>
      </header>
      {state !== 'failed' && (
        <>
          {mode === 'play' && <Play {...{ act, face, edition, light, paused }} onAct={doAct} onFace={(f) => ((touched.current = true), setFace(f))} onEdition={setEdition} onLight={setLight} />}
          {mode === 'detail' && <Detail part={part} onPart={showPart} />}
          {mode === 'box' && <Box open={boxOpen} onOpen={(v) => (setBoxOpen(v), setView(v ? { ...BOX_OPEN_VIEW } : { ...BOX_VIEW }))} />}
          <div className="camera" role="group" aria-label="Camera">
            <button onClick={() => (orbit.zoom(1 / 1.3), wake.current())} aria-label="Zoom in" title="Zoom in">
              <Icon d="M10 4v12M4 10h12" />
            </button>
            <button onClick={() => (orbit.zoom(1.3), wake.current())} aria-label="Zoom out" title="Zoom out">
              <Icon d="M4 10h12" />
            </button>
            <button onClick={home} aria-label="Reset the view" title="Reset the view">
              <Icon d="M5 7.5A6 6 0 1 1 4 11M5 3.5v4h4" />
            </button>
            <button onClick={() => setPaused((x) => !x)} aria-pressed={paused} aria-label="Pause" title={paused ? 'Go on' : 'Pause'}>
              <Icon d={paused ? 'M7 4.5l8 5.5-8 5.5z' : 'M7 5v10M13 5v10'} />
            </button>
          </div>
          <p id="hint" className="hint">
            Drag to turn. Pinch, or hold ctrl and scroll, to zoom.
          </p>
        </>
      )}
    </main>
  )
}

const Icon = ({ d }: { d: string }) => (
  <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d={d} />
  </svg>
)

function Fallback({ noWebgl }: { noWebgl: boolean }) {
  const base = import.meta.env.BASE_URL
  return (
    <div className="fallback">
      <img src={`${base}gallery/hero-1280.webp`} width="1280" height="1600" alt="MISO, a cream and orange garlic-shaped vinyl figure, with a hand on its belly and a soybean in the ladle that grows from its head" />
      <div>
        <h2>{noWebgl ? 'This browser cannot show the 3D toy' : 'The 3D toy did not load'}</h2>
        <p>
          {noWebgl
            ? 'It needs WebGL 2, which is switched off or missing here. The pictures, the film and the files below work without it.'
            : 'The connection may have dropped. The pictures, the film and the files below are still here.'}
        </p>
        {!noWebgl && (
          <button className="big" onClick={() => location.reload()}>
            Try again
          </button>
        )}
      </div>
    </div>
  )
}
