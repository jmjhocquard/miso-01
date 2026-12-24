import { useEffect, useRef, useState } from 'react'
import { GALLERY, TURN, type Shot } from '../content'
import { BUILD, FILES, FULL, REPO } from '../release'
import { useMedia } from './hooks'

const base = import.meta.env.BASE_URL
const WIDTHS = [640, 1280, 1920]

/** A still in three sizes, with a link to the full-size file of the release. */
function Still({ shot, sizes, className }: { shot: Shot; sizes: string; className?: string }) {
  const widths = WIDTHS.filter((w) => w <= shot.w)
  const url = (w: number) => `${base}gallery/${shot.file}-${w}.webp`
  return (
    <figure className={className}>
      <img src={url(widths.at(-1)!)} srcSet={widths.map((w) => `${url(w)} ${w}w`).join(', ')} sizes={sizes} width={shot.w} height={shot.h} alt={shot.alt} loading="lazy" decoding="async" />
      <figcaption>
        {shot.caption}{' '}
        <a href={`${FULL}miso_01_${shot.file}.png`} aria-label={`Full size, PNG, ${shot.w} by ${shot.h} pixels: ${shot.caption}`}>
          Full size, PNG
        </a>
      </figcaption>
    </figure>
  )
}

/** The film plays only when it is on screen and never on its own for people who asked for less motion. */
function Film() {
  const ref = useRef<HTMLVideoElement>(null)
  const reduced = useMedia('(prefers-reduced-motion: reduce)')
  useEffect(() => {
    const v = ref.current
    if (!v || reduced) return
    const o = new IntersectionObserver(([e]) => (e.isIntersecting ? v.play().catch(() => {}) : v.pause()), { threshold: 0.35 })
    o.observe(v)
    return () => o.disconnect()
  }, [reduced])
  return (
    <figure className="film">
      <video ref={ref} src={`${base}film/miso_01_loop.mp4`} poster={`${base}film/poster.webp`} width="1080" height="1350" muted loop playsInline controls preload="none" aria-label="Six-second loop: MISO nods off, is woken by its own ladle, jumps, pats its belly and yawns itself back to sleep. No sound." />
      <figcaption>Six seconds, no end. The ladle always wins.</figcaption>
    </figure>
  )
}

/** One picture over another with the same camera: drag the edge to go from grey clay to painted vinyl. */
function Compare() {
  const [x, setX] = useState(52)
  return (
    <figure className="compare" style={{ '--x': `${x}%` } as React.CSSProperties}>
      <div>
        <img src={`${base}making/clay-1280.webp`} width="1280" height="1600" alt="The sculpt of MISO in plain grey clay" loading="lazy" />
        <img className="over" src={`${base}making/paint-1280.webp`} width="1280" height="1600" alt="The same view, painted" loading="lazy" />
        <input type="range" min="0" max="100" value={x} onChange={(e) => setX(+e.target.value)} aria-label="Slide from the painted toy to the clay sculpt" />
      </div>
      <figcaption>Drag across: paint on the left, sculpt on the right.</figcaption>
    </figure>
  )
}

export function Pages() {
  const g = GALLERY
  return (
    <>
      <section id="gallery" className="gallery" aria-labelledby="t-gallery">
        <h2 id="t-gallery">Eighteen centimetres of not being impressed</h2>
        <Still shot={g.packshot} sizes="100vw" className="full" />
        <div className="pair">
          <Still shot={g.hero} sizes="(min-width: 900px) 50vw, 100vw" />
          <div>
            <Still shot={g.ladle} sizes="(min-width: 900px) 36vw, 100vw" />
            <Still shot={g.face} sizes="(min-width: 900px) 42vw, 100vw" />
          </div>
        </div>
        <Film />
        <div className="hands">
          <Still shot={g.handL} sizes="(min-width: 900px) 54vw, 100vw" />
          <Still shot={g.handR} sizes="(min-width: 900px) 39vw, 100vw" />
        </div>
        <Still shot={g.feet} sizes="100vw" className="full" />
        <div className="hands flip">
          <Still shot={g.back} sizes="(min-width: 900px) 37vw, 100vw" />
          <Still shot={g.soles} sizes="(min-width: 900px) 55vw, 100vw" />
        </div>
        <ul className="turn" aria-label="The figure from four sides">
          {TURN.map((t) => (
            <li key={t.file}>
              <Still shot={t} sizes="(min-width: 700px) 25vw, 50vw" />
            </li>
          ))}
        </ul>
      </section>

      <section id="making" className="making" aria-labelledby="t-making">
        <div className="lead">
          <h2 id="t-making">A garlic bulb that grew its own ladle</h2>
          <p>
            MISO is the spirit of the last bowl of soup of the day. The head is a bulb of garlic whose stalk has bent over and become a ladle. The ears are edamame pods, the belt is the
            braided hoop of a miso barrel, and the one soybean in the ladle is the start of everything. MISO has been awake for far too long.
          </p>
        </div>
        <Compare />
        <div className="facts">
          <h3>Sculpted in numbers</h3>
          <p>
            There is no sculpting brush in this toy. Every part is a formula that says how far any point in space is from the surface: spheres, tubes and cuts, melted into each other. The
            meshes are taken from those formulas, so a finger can be made fuller by changing one number and building again.
          </p>
          <h3>Printed, not textured</h3>
          <p>
            The orange dip, the lash lines, the freckles and the lettering on the carton are stored as distances to an edge instead of as pictures. That is why the print stays sharp when you
            zoom in above, and why the colours can change without a new file.
          </p>
          <h3>Checked on every frame</h3>
          <p>
            A test suite measures {BUILD.states} states of the toy, every frame of the loop and every pose: hands against belly, bean against bowl, soles against floor. Then {BUILD.faults}{' '}
            faults are planted on purpose, to prove that the tests would notice. The first version of the bean went straight through its bowl. That test is still there.
          </p>
        </div>
        <figure className="bones">
          <img src={`${base}making/rig-1600.webp`} width="1600" height="1000" alt="The skeleton of MISO drawn over the figure: 28 controls from the soles to the four joints of the stalk" loading="lazy" />
          <figcaption>28 controls. Four of them only bend the stalk.</figcaption>
        </figure>
      </section>

      <section id="downloads" className="downloads" aria-labelledby="t-downloads">
        <h2 id="t-downloads">Take MISO home</h2>
        <p>
          For looking at, studying and playing with in private. The character and its artwork stay with their author, so please do not publish or sell them. The{' '}
          <a href={`${REPO}/blob/main/LICENSE-ARTWORK.md`}>artwork terms</a> say exactly what you can do.
        </p>
        <ul>
          {FILES.map((f) => (
            <li key={f.url}>
              <a href={f.url}>{f.name}</a>
              <span>{f.what}</span>
              <span className="size">{f.size}</span>
            </li>
          ))}
        </ul>
        <p className="end">
          MISO / 01 is an original digital design, not a product you can buy. You can read the scripts that build it in the <a href={REPO}>source code</a>. Other people's work it relies on is
          listed in the <a href={`${REPO}/blob/main/CREDITS.md`}>credits</a> and <a href={`${base}licences.txt`}>licences</a>. <a href="#top">Back to the toy</a>
        </p>
      </section>
    </>
  )
}
