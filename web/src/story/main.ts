import { Vector3 } from 'three'
import { editionOf, type EditionId } from '../data/editions'
import type { ClipId } from '../data/clips'
import { Stage } from '../stage/stage'
import { Studio } from '../studio/studio'
import { Director } from './director'
import { Ground } from './ground'

const $ = <T extends Element>(q: string) => document.querySelector<T>(q)!
const root = document.documentElement
root.dataset.awake = '' // Page.astro shows the page without scripts if this never happens
const ask = new URLSearchParams(location.search)
const base = import.meta.env.BASE_URL.replace(/\/?$/, '/')
const calm = matchMedia('(prefers-reduced-motion: reduce)')
const canvas = $<HTMLCanvasElement>('#miso')
const news = $<HTMLElement>('#news')

const ground = new Ground($('#ground'))
const director = new Director(ground, canvas, calm.matches, (id) => {
  const r = document.querySelector<HTMLInputElement>(`input[name=bath][value=${id}]`)
  if (r) r.checked = true
})
let stage: Stage | null = null
let studio: Studio | null = null

/** A computer without a graphics card, or a phone: fewer pixels, smaller maps, the same movements. */
function lightweight() {
  if (ask.has('light')) return true
  return matchMedia('(pointer: coarse)').matches || (navigator.hardwareConcurrency ?? 8) <= 4
}

const spares = [...document.querySelectorAll<HTMLImageElement>('.still[loading=lazy]')]
const NOTHING = 'data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=='
/** While he is here himself, pictures of him that have not been fetched yet are not fetched. Without him they come back. */
function spare(on: boolean) {
  for (const i of spares) {
    if (on && !i.complete) {
      Object.assign(i.dataset, { src: i.src, set: i.srcset })
      i.removeAttribute('srcset')
      i.src = NOTHING
    } else if (!on && i.dataset.src) {
      i.srcset = i.dataset.set!
      i.src = i.dataset.src
      delete i.dataset.src
    }
  }
}

async function begin(retry = false) {
  try {
    stage = new Stage({ canvas, base: `${base}miso/`, edition: director.edition, shot: 'hero', still: director.still, light: lightweight() })
  } catch {
    return without('This browser cannot show him in three dimensions. The pictures stay.')
  }
  stage.onLost = () => {
    root.classList.remove('ready')
    spare(false)
    if (studio?.isOpen) {
      history.replaceState(null, '', location.pathname + location.search)
      studio.close()
    }
    without('The live picture stopped. The still pictures are back.')
  }
  canvas.addEventListener('webglcontextrestored', () => location.reload(), { once: true })
  if (ask.has('debug')) (window as unknown as { miso: unknown }).miso = { stage, director, studio: () => studio }
  director.begin(stage)
  try {
    await stage.open()
  } catch (e) {
    stage.dispose()
    stage = director.stage = null
    if (!retry && navigator.onLine === false) {
      addEventListener('online', () => begin(true), { once: true })
    }
    console.warn('MISO could not be loaded:', e)
    return without('He could not be brought to the table. The pictures stay.')
  }
  if (stage.gl.getContext().isContextLost()) return
  studio = new Studio(stage, canvas, director, ground)
  let lid = -1
  const mark = $<HTMLElement>('.wordmark')
  stage.onFrame = () => {
    const him = stage!.him
    if (!him) return
    if (Math.abs(him.lid - lid) > 0.015) mark.style.setProperty('--lid', (lid = him.lid).toFixed(3))
    ground.level(stage!.level)
    studio!.frame()
    director.frame()
    leaders()
  }
  root.classList.remove('no3d')
  root.classList.add('ready')
  spare(true)
  $('#main').setAttribute('data-ready', 'true')
  route()
  director.arrive()
}
function without(why: string) {
  root.classList.add('no3d')
  $('#main').setAttribute('data-ready', 'without')
  news.textContent = why
}

// the studio has an address, so the back button leaves it
let opener: HTMLElement | null = null
function route() {
  if (!studio) return
  if (location.hash === '#studio') studio.open(opener)
  else studio.close()
}
addEventListener('hashchange', route)
document.addEventListener('click', (e) => {
  const a = (e.target as Element).closest<HTMLElement>('a[href="#studio"]')
  if (a) opener = a
  else if (studio?.isOpen && (e.target as Element).closest('#leave, .home')) {
    e.preventDefault()
    history.replaceState(null, '', location.pathname + location.search)
    route()
  }
})
addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && studio?.isOpen) $<HTMLElement>('#leave').click()
})

// hold still: for those who read, and for those who cannot bear movement
const still = $<HTMLButtonElement>('#still')
function holdStill(on: boolean) {
  director.hold(on)
  still.setAttribute('aria-pressed', String(on))
  stage?.setStill(on)
}
still.addEventListener('click', () => holdStill(still.getAttribute('aria-pressed') !== 'true'))
calm.addEventListener('change', () => holdStill(calm.matches))
holdStill(calm.matches)

// stirring him: the button, or a poke
$('#stir').addEventListener('click', () => director.act('startle'))
document.querySelectorAll<HTMLElement>('[data-again]').forEach((b) => b.addEventListener('click', () => director.act(b.dataset.again as ClipId)))
document.addEventListener('click', (e) => {
  if (!stage?.him || studio?.isOpen || getSelection()?.toString()) return
  if ((e.target as Element).closest('a, button, input, label, select')) return
  if (!canvas.getBoundingClientRect().height || stage.stir(e.clientX, e.clientY)) return
  if (stage.hits(e.clientX, e.clientY)) director.act('startle')
})
document.querySelectorAll<HTMLInputElement>('input[name=bath]').forEach((r) => r.addEventListener('change', () => {
  director.bath(r.value as EditionId)
  news.textContent = `${editionOf(r.value).name}. ${editionOf(r.value).note}`
}))

// the strip: one step along, and from the last one back to the first
const strip = $<HTMLElement>('.strip')
$('#next-step').addEventListener('click', () => {
  const edge = strip.scrollLeft + parseFloat(getComputedStyle(strip).scrollPaddingLeft)
  const at = [...strip.children].map((li) => (li as HTMLElement).offsetLeft - strip.offsetLeft)
  const end = strip.scrollLeft + strip.clientWidth >= strip.scrollWidth - 2
  const next = end ? 0 : (at.find((x) => x > edge + 8) ?? 0) - parseFloat(getComputedStyle(strip).scrollPaddingLeft)
  strip.scrollTo({ left: Math.max(0, next), behavior: director.still ? 'instant' : 'smooth' })
})

// he follows a mouse with his eyes, only at rest, and only after a while
if (matchMedia('(hover: hover) and (pointer: fine)').matches) {
  let late = 0
  addEventListener('pointermove', (e) => {
    clearTimeout(late)
    if (director.still) return
    late = window.setTimeout(() => {
      stage?.him?.look((e.clientX / innerWidth) * 2 - 1.2, 1 - (e.clientY / innerHeight) * 2)
      late = window.setTimeout(() => stage?.him?.look(0, 0), 3200)
    }, 160)
  }, { passive: true })
}

// four lines from the words to the parts
const list = $<HTMLElement>('#leaders')
const scene = $<HTMLElement>('#lines')
const NS = 'http://www.w3.org/2000/svg'
const leads = document.createElementNS(NS, 'svg')
leads.setAttribute('class', 'leads')
leads.setAttribute('aria-hidden', 'true')
const rows = [...list.children].map((row, i) => {
  const path = document.createElementNS(NS, 'path')
  const dot = document.createElementNS(NS, 'circle')
  path.setAttribute('pathLength', '1')
  dot.setAttribute('r', '5')
  for (const x of [path, dot]) x.style.setProperty('--i', String(i))
  leads.append(path, dot)
  const at = (row as HTMLElement).dataset.at!.split(' ').map(Number)
  return { word: row.querySelector('dt')!, path, dot, at: new Vector3(at[0], at[1], at[2]) }
})
scene.append(leads)
const v = new Vector3()
function leaders() {
  if (root.dataset.now !== 'lines' || !stage || getComputedStyle(leads).display === 'none') return
  const s = scene.getBoundingClientRect()
  const c = canvas.getBoundingClientRect()
  for (const r of rows) {
    v.copy(r.at).applyAxisAngle(UP, (stage.rig.turn * Math.PI) / 180).project(stage.rig.camera)
    const x = c.left - s.left + ((v.x + 1) / 2) * c.width
    const y = c.top - s.top + ((1 - v.y) / 2) * c.height
    const w = r.word.getBoundingClientRect()
    const x0 = w.left - s.left - 14
    const y0 = w.top - s.top + w.height / 2
    const knee = Math.min(x0 - 24, x + Math.abs(y0 - y) + 30)
    r.path.setAttribute('d', `M${x0.toFixed(1)} ${y0.toFixed(1)}L${knee.toFixed(1)} ${y0.toFixed(1)}L${x.toFixed(1)} ${y.toFixed(1)}`)
    r.dot.setAttribute('cx', x.toFixed(1))
    r.dot.setAttribute('cy', y.toFixed(1))
  }
}
const UP = new Vector3(0, 1, 0)
// he holds still, so nothing is drawn, but the page moves under him
let due = 0
addEventListener('scroll', () => {
  if (director.still && !due) due = requestAnimationFrame(() => { due = 0; leaders() })
}, { passive: true })

// pictures are uncovered once. The figure is watched, not its frame: a frame that is still covered counts as a line at its lower edge
const see = new IntersectionObserver((all) => {
  for (const e of all) if (e.isIntersecting) {
    e.target.querySelector('.frame')?.classList.add('open')
    see.unobserve(e.target)
  }
}, { rootMargin: '0px 0px -12% 0px' })
document.querySelectorAll('.plate').forEach((f) => see.observe(f))

// the page comes first: he is fetched when it has been painted
requestAnimationFrame(() => setTimeout(() => begin(), 0))
