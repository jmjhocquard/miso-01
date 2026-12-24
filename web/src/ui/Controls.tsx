import { useState } from 'react'
import { EDITIONS, FACES, LIGHTS, MOTION, PARTS, POSES, type Act, type Edition, type Part } from '../content'
import { Bean, Eye } from './Marks'

export type Mode = 'play' | 'detail' | 'box'

interface PlayProps {
  act: Act
  face: string
  edition: Edition
  light: string
  paused: boolean
  onAct: (a: Act) => void
  onFace: (id: string) => void
  onEdition: (e: Edition) => void
  onLight: (id: string) => void
}
const TABS = [
  ['moves', 'Moves'],
  ['poses', 'Poses'],
  ['faces', 'Faces'],
  ['colours', 'Colours'],
  ['light', 'Light'],
] as const
type Tab = (typeof TABS)[number][0]

/** Everything MISO can do. On wide screens all of it is laid out round the toy; on phones one group at a time. */
export function Play(p: PlayProps) {
  const [tab, setTab] = useState<Tab>('moves')
  return (
    <div className="play" data-tab={tab}>
      <div className="tabs" role="group" aria-label="What to change">
        {TABS.map(([id, name]) => (
          <button key={id} aria-pressed={tab === id} onClick={() => setTab(id)}>
            {name}
          </button>
        ))}
      </div>
      <div className="acts">
        <section className="moves" data-group="moves" aria-labelledby="h-moves">
          <h2 id="h-moves">Make MISO move</h2>
          <ul>
            {MOTION.map((a) => (
              <li key={a.id}>
                <button aria-pressed={p.act.id === a.id} onClick={() => p.onAct(a)} title={a.hint}>
                  <Eye lid={p.act.id === a.id ? a.lid : 0.45} />
                  {a.name}
                </button>
              </li>
            ))}
          </ul>
        </section>
        <section className="poses" data-group="poses" aria-labelledby="h-poses">
          <h2 id="h-poses">Hold a pose</h2>
          <ul>
            {POSES.map((a) => (
              <li key={a.id}>
                <button aria-pressed={p.act.id === a.id} onClick={() => p.onAct(a)} title={a.hint}>
                  {a.name}
                </button>
              </li>
            ))}
          </ul>
        </section>
        <section className="faces" data-group="faces" aria-labelledby="h-faces">
          <h2 id="h-faces">Change the face</h2>
          <ul>
            {FACES.map((f) => (
              <li key={f.id}>
                <button aria-pressed={p.face === f.id} onClick={() => p.onFace(f.id)}>
                  <Eye lid={f.id === 'own' ? p.act.lid : f.lid} size={38} gaze={f.id === 'side' ? 9 : 0} />
                  <span>{f.name}</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      </div>
      <div className="looks">
        <section className="light" data-group="light" aria-labelledby="h-light">
          <h2 id="h-light">Light</h2>
          <ul>
            {LIGHTS.map((l) => (
              <li key={l.id}>
                <button aria-pressed={p.light === l.id} onClick={() => p.onLight(l.id)}>
                  {l.name}
                </button>
              </li>
            ))}
          </ul>
        </section>
        <section className="colours" data-group="colours" aria-labelledby="h-colours">
          <h2 id="h-colours">Colours</h2>
          <ul>
            {EDITIONS.map((e) => (
              <li key={e.id}>
                <button aria-pressed={p.edition.id === e.id} aria-label={e.name} title={e.name} onClick={() => p.onEdition(e)}>
                  <Bean skin={e.skin} paint={e.paint} ink={e.ink} />
                </button>
              </li>
            ))}
          </ul>
          <p aria-live="polite">
            <strong>{p.edition.name}</strong> {p.edition.note}
          </p>
        </section>
      </div>
    </div>
  )
}

export function Detail({ part, onPart }: { part: Part; onPart: (p: Part) => void }) {
  const i = PARTS.indexOf(part)
  const go = (d: number) => onPart(PARTS[(i + d + PARTS.length) % PARTS.length])
  return (
    <div className="detail">
      <h2 className="sr">Look closer</h2>
      <ul>
        {PARTS.map((x) => (
          <li key={x.id} data-on={x === part}>
            <button aria-pressed={x === part} onClick={() => onPart(x)}>
              {x.name}
            </button>
          </li>
        ))}
      </ul>
      <div className="detail-text" aria-live="polite">
        <h3>{part.name}</h3>
        <p>{part.text}</p>
        <div className="step">
          <button onClick={() => go(-1)}>Previous</button>
          <button onClick={() => go(1)}>Next</button>
        </div>
      </div>
    </div>
  )
}

export function Box({ open, onOpen }: { open: boolean; onOpen: (v: boolean) => void }) {
  return (
    <div className="box">
      <h2>One bean inside. Not for soup.</h2>
      <p>
        The carton is a lift-off box in 1.2 millimetre board, sized so the toy really fits. The half-shut eye wraps round the corner, so it looks at you from the front and from the side of the shelf.
      </p>
      <button className="big" aria-pressed={open} onClick={() => onOpen(!open)}>
        {open ? 'Close the lid' : 'Lift the lid'}
      </button>
    </div>
  )
}
