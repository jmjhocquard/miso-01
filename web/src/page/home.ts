/** The first page. Pictures of him that move are animated AVIFs with a clear ground, filmed from the playground: no 3D is loaded here. */
import { once, tinted } from './tint'

const $ = <T extends Element>(q: string) => document.querySelector<T>(q)!
const all = <T extends Element>(q: string) => [...document.querySelectorAll<T>(q)]
const base = import.meta.env.BASE_URL.replace(/\/?$/, '/')
const calm = matchMedia('(prefers-reduced-motion: reduce)')
const thrifty = (navigator as { connection?: { saveData?: boolean } }).connection?.saveData === true
let held = false
const quiet = () => held || calm.matches

// ------------------------------------------------------------------ moving pictures
const reels = new Map<string, Promise<Blob | null>>()
/** One pixel, asked once: a browser without AVIF is spared the clips. */
const avif = new Promise<boolean>((yes) => {
  const p = new Image()
  p.onload = () => yes(p.width > 0)
  p.onerror = () => yes(false)
  p.src = `${base}miso/still/dot.avif`
})
/** Fetches a clip once. Null where the browser cannot show it: then the still picture says it all. */
function reel(id: string): Promise<Blob | null> {
  let r = reels.get(id)
  if (!r) {
    r = avif.then((can) => (can ? fetch(`${base}miso/act/${id}.avif`) : null)).then((x) => (x?.ok ? x.blob() : null)).catch(() => null)
    r.then((b) => b || reels.delete(id))
    reels.set(id, r)
  }
  return r
}
/** Puts pictures into one place, the newest wish wins. A clip always starts at its first frame because it gets an address of its own. */
class Screen {
  private source: HTMLSourceElement
  private img: HTMLImageElement
  private wish = 0
  private url = ''
  constructor(box: HTMLElement) {
    this.source = box.querySelector('source')!
    this.img = box.querySelector('img')!
  }
  /** Returns true when the clip runs, null when a newer wish came in between. */
  async roll(id: string): Promise<boolean | null> {
    const mine = ++this.wish
    const blob = await reel(id)
    if (mine !== this.wish) return null
    if (!blob) return false
    const url = URL.createObjectURL(blob)
    const probe = new Image()
    probe.src = url
    try {
      await probe.decode()
    } catch {
      URL.revokeObjectURL(url)
      return mine === this.wish ? false : null
    }
    if (mine !== this.wish) return URL.revokeObjectURL(url), null
    this.put(url)
    const old = this.url
    this.url = url
    if (old) setTimeout(() => URL.revokeObjectURL(old), 500)
    return true
  }
  still(name: string) {
    this.wish++
    this.source.srcset = `${base}miso/still/${name}.avif`
    this.img.srcset = this.img.src = `${base}miso/still/${name}.webp`
  }
  private put(url: string) {
    this.source.srcset = url
    this.img.srcset = this.img.src = url
  }
}

// ------------------------------------------------------------------ 1. he sits there and breathes
const him = new Screen($('#him'))
const stir = $<HTMLButtonElement>('#stir')
let back = 0
const breathe = () => void (quiet() || thrifty || him.roll('hero'))
const SAID = ['Stir him anyway', 'Really?', 'Once more', 'He is counting']
let times = 0
stir.addEventListener('click', async () => {
  clearTimeout(back)
  stir.textContent = SAID[Math.min(++times, SAID.length - 1)]
  const ran = quiet() || thrifty ? false : await him.roll('stir')
  if (ran) back = window.setTimeout(breathe, 2980)
  if (ran !== false) return
  // no clip, or none wanted: he is startled as a picture
  him.still('stirred')
  back = window.setTimeout(() => him.still('hero'), 1600)
})
stir.addEventListener('pointerenter', () => void (quiet() || thrifty || reel('stir')), { once: true })
if (document.readyState === 'complete') setTimeout(breathe, 300)
else addEventListener('load', () => setTimeout(breathe, 300))

const still = $<HTMLButtonElement>('#still')
still.addEventListener('click', () => {
  held = !held
  still.setAttribute('aria-pressed', String(held))
  if (held) {
    clearTimeout(back)
    him.still('hero')
    actor.still(`act-${doing}`)
    walker.still('walk')
  } else breathe()
})
calm.addEventListener('change', () => (calm.matches ? him.still('hero') : breathe()))

// ------------------------------------------------------------------ 3. what he does
const actor = new Screen($('#actor'))
const verbs = all<HTMLAnchorElement>('[data-act]')
const line = $<HTMLElement>('#line')
const picture = $<HTMLImageElement>('#actor img')
let doing = verbs.find((v) => v.hasAttribute('aria-current'))!.dataset.act!
async function act(id: string) {
  doing = id
  for (const v of verbs) v.dataset.act === id ? v.setAttribute('aria-current', 'true') : v.removeAttribute('aria-current')
  const v = verbs.find((x) => x.dataset.act === id)!
  line.textContent = v.dataset.line!
  picture.alt = `MISO ${v.textContent!.toLowerCase()}.`
  if (quiet() || (await actor.roll(id)) === false) actor.still(`act-${id}`)
}
for (const v of verbs) {
  v.setAttribute('role', 'button')
  v.addEventListener('click', (e) => {
    if (e.ctrlKey || e.metaKey || e.shiftKey) return
    e.preventDefault()
    void act(v.dataset.act!)
  })
  v.addEventListener('keydown', (e) => {
    if (e.key === ' ') {
      e.preventDefault()
      void act(v.dataset.act!)
    }
  })
  v.addEventListener('pointerenter', (e) => void (e.pointerType === 'mouse' && !quiet() && !thrifty && reel(v.dataset.act!)))
}

// ------------------------------------------------------------------ 2. he walks
const walker = new Screen($('#walker'))

// ------------------------------------------------------------------ 5. baths
const tint = tinted(all<HTMLElement>('.part'))
const baths = $<HTMLElement>('#baths')
const lid = $<HTMLElement>('#baths .ground')
let ground = getComputedStyle(baths).getPropertyValue('--bg').trim()
all<HTMLInputElement>('input[name=bath]').forEach((r) => {
  const wear = () => {
    const next = r.dataset.ground!
    lid.style.setProperty('--under', ground)
    lid.style.setProperty('--over', next)
    lid.classList.remove('falls')
    void lid.offsetWidth
    lid.classList.add('falls')
    ground = next
    baths.style.setProperty('--bg', next)
    baths.style.setProperty('--ink', r.dataset.type!)
    all<HTMLElement>('[data-tub]').forEach((p) => p.classList.toggle('on', p.dataset.tub === r.value))
    tint()
  }
  r.addEventListener('change', wear)
  if (r.checked && r.value !== all<HTMLInputElement>('input[name=bath]')[0].value) wear()
})

// ------------------------------------------------------------------ things that happen once
once('.plate, .diagram, #acts, #walker', (el) => {
  if (el.id === 'acts') void (quiet() || thrifty || act(doing))
  else if (el.id === 'walker') void (quiet() || thrifty || walker.roll('walk'))
  else el.classList.add(el.classList.contains('plate') ? 'open' : 'seen')
})
// the wordmark blinks now and then
const eye = $<HTMLElement>('.wordmark')
;(function blink() {
  setTimeout(() => {
    if (!quiet() && !document.hidden) {
      eye.style.setProperty('--lid', '1')
      setTimeout(() => eye.style.setProperty('--lid', '0.45'), 130)
    }
    blink()
  }, 3800 + Math.random() * 5200)
})()
