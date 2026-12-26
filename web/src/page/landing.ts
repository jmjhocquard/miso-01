import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { SplitText } from 'gsap/SplitText'
import { between, type Frame } from '../toy/camera'
import type { Part, Stage } from '../toy/stage'
import { SERVED } from '../data/editions'
import { actOf, shotOf, type Act } from './acts'

const root = document.documentElement
const $ = <T extends HTMLElement>(q: string, from: ParentNode = document) => from.querySelector<T>(q)!
const all = <T extends HTMLElement>(q: string, from: ParentNode = document) => [...from.querySelectorAll<T>(q)]
const base = import.meta.env.BASE_URL.replace(/\/?$/, '/')
const calm = matchMedia('(prefers-reduced-motion: reduce)')
const hold = $<HTMLButtonElement>('#hold')
const room = $('#room')
const kept = sessionStorage.getItem('still')
let still = kept ? kept === '1' : calm.matches

interface Scene { id: string; el: HTMLElement; spot: HTMLElement; act: Act }
const scenes: Scene[] = all('[data-act]').map((el) => ({ id: el.dataset.act!, el, spot: $('[data-spot]', el), act: { ...actOf(el.dataset.act!) } }))
const solids = all('.solid').map((el) => ({ el, ink: getComputedStyle(el).color }))
let stage: Stage | null = null
let here: Scene | null = null

// ---------------------------------------------------------------- the camera follows the reading
const soft = (t: number) => { const u = Math.min(1, Math.max(0, t)); return u * u * (3 - 2 * u) }
/** He fills the free place that the layout keeps for him. */
function frameIn(s: Scene): Frame {
  const r = s.spot.getBoundingClientRect()
  const { x: w, y: h } = stage!.size
  const { turn, lift, tall, slim } = s.act.view
  const { at, size } = r.width < r.height * 0.95 && slim ? slim : r.width < r.height * 1.6 && tall ? tall : s.act.view
  const fill = Math.max(40, Math.min(r.height, r.width * 1.12))
  return { turn, lift, ax: at[0], ay: at[1], az: at[2], size: (size * fill) / h, x: (r.left + r.width / 2) / w - 0.5, y: 0.5 - (r.top + r.height / 2) / h }
}
/** On a wide page the words stand beside him: between two parts he waits inside the window, whole, and does not go out of it with the paper. */
function whole(f: Frame, after: boolean, before: boolean): Frame {
  if (innerWidth < 1024 || !(after || before)) return f
  const [c, s] = [Math.cos(f.lift * Math.PI / 180), Math.sin(f.lift * Math.PI / 180)]
  const [up, down] = [(0.9 - f.az) * c + 0.08 + 0.1 * s, (f.az + 0.02) * c + 0.26 * s]
  const size = Math.min(f.size, 0.94 / (up + down))
  const [top, foot] = [after ? 0.47 - up * size : Infinity, before ? down * size - 0.47 : -Infinity]
  return { ...f, size, y: Math.min(top, Math.max(foot, f.y)) }
}
let due = false
/** The next look at the page puts him where he belongs at once. */
let jump = false
const later = () => { if (!due) { due = true; requestAnimationFrame(read) } }
function read() {
  due = false
  const h = innerHeight
  const rects = scenes.map((s) => s.el.getBoundingClientRect())
  let k = 0
  let gap = Infinity
  rects.forEach((r, i) => { const d = Math.max(r.top - h / 2, h / 2 - r.bottom, 0); if (d < gap) [gap, k] = [d, i] })
  // the bar takes the colour of the writing on what lies under it
  const top = solids.find(({ el }) => { const r = el.getBoundingClientRect(); return r.top <= 40 && r.bottom > 40 })
  root.style.setProperty('--nav', top ? top.ink : live() ? 'var(--now)' : scenes[k].act.ink)
  const cut = still || jump || !here // the live picture has to lie exactly on the still one it replaces
  jump = false
  enter(scenes[k])
  if (!stage) return
  const seen = rects.some((r) => r.top < h && r.bottom > 0)
  stage.show(seen)
  if (!seen) return
  let f = frameIn(scenes[k])
  const joined = (a: number) => a >= 0 && a + 1 < rects.length && Math.abs(rects[a].bottom - rects[a + 1].top) < 3
  const a = rects[k].bottom < h && joined(k) ? k : rects[k].top > 0 && joined(k - 1) ? k - 1 : -1
  if (a >= 0 && !still) f = between(frameIn(scenes[a]), frameIn(scenes[a + 1]), soft((1 - rects[a].bottom / h - 0.12) / 0.76))
  if (!still) f = whole(f, joined(k) || a === k - 1, joined(k - 1) || a === k)
  stage.at(f, cut, 15)
}
const live = () => root.classList.contains('live')

// ---------------------------------------------------------------- what happens in each part
let wait = 0
let whim = 0
function paint(s: Scene) {
  room.style.setProperty('--room', s.act.ground)
  // also behind the page, where a phone shows it when one pulls past the end
  if (live()) root.style.background = s.act.ground
  root.style.setProperty('--now', s.act.ink)
  if (live()) document.querySelector<HTMLMetaElement>('meta[name=theme-color]')!.content = s.act.ground
}
function enter(s: Scene, now = false) {
  if (here === s && !now) return
  here = s
  words.forEach((w) => { w.ink = null })
  paint(s)
  clearTimeout(wait)
  // somebody who scrolls past quickly does not make him start five things
  if (stage) wait = window.setTimeout(() => void act(s), now ? 0 : 170)
}
async function act(s: Scene) {
  if (!stage || here !== s) return
  const { act: a } = s
  stage.follow(a.view.follow ?? 1)
  stage.light(a.light)
  if (a.broth) stage.broth(a.broth)
  if (a.bowl) void stage.bowl(a.bowl).catch(() => {})
  stage.floor(a.ground)
  clearTimeout(whim)
  if (still) {
    await stage.play(a.still[0], { who: 'page', loop: true })
    if (here === s) stage.seek(a.still[1] / 24)
    return
  }
  const rest = { bath: 'Soak', table: 'Stand', bed: 'Sleep' }[a.spot]
  const p = stage.toy!.player
  if (a.enter) await stage.play(a.enter, { who: 'page', loop: false, then: a.then })
  else if (p.now?.move.name !== rest) await stage.play(rest, { who: 'page', loop: true })
  mind()
}
/** Now and then he does something of his own accord. */
function mind() {
  clearTimeout(whim)
  whim = window.setTimeout(() => {
    const w = here?.act.whims
    const p = stage?.toy?.player
    if (w?.length && p?.resting && !p.mixing && !still && !document.hidden) void stage!.play(w[Math.floor(Math.random() * w.length)], { who: 'whim' })
    mind()
  }, 7000 + Math.random() * 6000)
}
/** Where he belongs in this part of the page. */
const place = () => (here?.act.spot === 'table' ? 'table' : 'bath')
let back = 0
/** After a trip on the table he goes back to his bath, where the words are about it. */
function homeward(resting: boolean) {
  clearTimeout(back)
  if (resting && place() === 'bath') back = window.setTimeout(() => { if (place() === 'bath' && stage?.toy?.player.now?.move.name === 'Stand') void stage.play('HopIn', { who: 'whim' }) }, 1500)
}
const ask = (name: string) => { void stage?.play(name, { who: 'visitor' }).catch(() => {}); if (!still) mind() }

// ---------------------------------------------------------------- moods
const said = $('#said')
const moods = all<HTMLButtonElement>('[data-mood]')
moods.forEach((b) => b.addEventListener('click', () => {
  ask(b.dataset.mood!)
  said.textContent = b.dataset.line!
  if (!stage) moods.forEach((x) => x.setAttribute('aria-pressed', String(x === b)))
}))

// ---------------------------------------------------------------- fingers
const ANSWER: Record<Part, { bath: string[]; table: string[] }> = {
  body: { bath: ['Laugh', 'Satisfied', 'Shy'], table: ['Hop', 'Trip'] }, eye: { bath: ['Peekaboo', 'Surprised'], table: ['Trip'] }, hand: { bath: ['Greet', 'Count'], table: ['Dance'] },
  ladle: { bath: ['Drizzle', 'Itch'], table: ['ChaseSpoon'] }, bean: { bath: ['TossBean', 'PickBean', 'CatchBean'], table: ['ChaseSpoon'] }, bowl: { bath: ['RockBowl', 'TipOver'], table: ['PeekIn'] }, broth: { bath: ['Splash'], table: ['PeekIn'] },
}
const times: Partial<Record<Part, number>> = {}
const finds = all<HTMLButtonElement>('[data-find]')
function touch(part: Part) {
  const n = (times[part] = (times[part] ?? -1) + 1)
  const list = ANSWER[part][place()]
  const found = finds.find((b) => b.dataset.find === (part === 'broth' ? 'soup' : part === 'body' ? 'belly' : part))
  if (here?.id === 'soup' && found && !found.classList.contains('found')) {
    found.classList.add('found')
    found.setAttribute('aria-label', `${found.getAttribute('aria-label')}, found`)
    if (finds.every((b) => b.classList.contains('found'))) {
      $('#soup .lead').textContent = 'All seven. He is telling everybody.'
      return ask('Celebrate')
    }
  }
  ask(list[n % list.length])
}
finds.forEach((b) => b.addEventListener('click', () => {
  const part = ({ soup: 'broth', belly: 'body' } as Record<string, Part>)[b.dataset.find!] ?? (b.dataset.find as Part)
  if (part === 'broth') stage?.stir(0.18, -0.2, 0.9)
  if (stage) touch(part)
}))
let drag: { x: number; y: number; far: number } | null = null
for (const { spot } of scenes) {
  spot.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY, far: 0 } })
  spot.addEventListener('pointermove', (e) => {
    if (!stage) return
    const f = stage.find(e.clientX, e.clientY)
    spot.style.cursor = f ? 'pointer' : ''
    if (f?.part !== 'broth' || still) return
    const speed = Math.hypot(e.movementX, e.movementY)
    if (speed > 1) stage.stir(f.x, f.y, Math.min(0.42, speed / 60))
  })
  spot.addEventListener('pointerup', (e) => {
    if (!drag || !stage || Math.hypot(e.clientX - drag.x, e.clientY - drag.y) > 12) return
    const f = stage.find(e.clientX, e.clientY)
    if (!f) return
    if (f.part === 'broth') stage.stir(f.x, f.y, 0.9)
    touch(f.part)
  })
}
addEventListener('pointermove', (e) => { if (stage && !still && e.pointerType === 'mouse') stage.look(e.clientX, e.clientY) }, { passive: true })

// ---------------------------------------------------------------- eight baths
const bowls = scenes.find((s) => s.id === 'bowls')!
const picks = all<HTMLButtonElement>('[data-bowl]')
const giant = $('#name')
/** A long name is written smaller, so that it fits between the sides. */
function fit(name = giant.lastElementChild as HTMLElement) {
  name.style.fontSize = ''
  const part = (giant.clientWidth * 0.94) / name.offsetWidth
  if (part < 1) name.style.fontSize = `${part.toFixed(3)}em`
}
function pick(b: HTMLButtonElement, focus = false) {
  if (b.getAttribute('aria-checked') === 'true') return
  picks.forEach((x) => {
    x.setAttribute('aria-checked', String(x === b))
    x.tabIndex = x === b ? 0 : -1
  })
  if (focus) b.focus({ preventScroll: true })
  const { bowl, ground, ink, line, make } = b.dataset
  const broth = SERVED[bowl!]
  Object.assign(bowls.act, { bowl, broth, ground, ink })
  // from here on he keeps it, in the Studio too
  for (const s of scenes) if (s.id === 'yours' || s.id === 'end') Object.assign(s.act, { bowl, broth })
  sessionStorage.setItem('bowl', bowl!)
  bowls.el.style.cssText = `--ground:${ground};--ink:${ink}`
  const name = $('span', b).textContent!
  $('#bowl-line').innerHTML = `<b>${name}.</b> ${line}`
  $('#bowl-make').textContent = make!
  const old = giant.lastElementChild as HTMLElement
  const next = document.createElement('span')
  next.textContent = name
  if (still) giant.replaceChildren(next)
  else {
    old.style.cssText = 'position:absolute;inset-inline:0'
    giant.append(next)
    gsap.to(old, { yPercent: -70, autoAlpha: 0, duration: 0.45, ease: 'power2.in', onComplete: () => old.remove() })
    gsap.from(next, { yPercent: 80, autoAlpha: 0, duration: 0.7, delay: 0.18, ease: 'back.out(1.5)' })
  }
  fit(next)
  if (here === bowls) paint(bowls)
  void stage?.bowl(bowl!).catch(() => {})
  stage?.broth(broth)
  stage?.floor(ground!)
}
picks.forEach((b, i) => {
  b.addEventListener('click', () => pick(b))
  b.addEventListener('pointerenter', () => void stage?.toy?.fetchBowl(b.dataset.bowl!).catch(() => {}))
  b.addEventListener('keydown', (e) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]
    const to = e.key === 'Home' ? 0 : e.key === 'End' ? picks.length - 1 : step ? (i + step + picks.length) % picks.length : -1
    if (to < 0) return
    e.preventDefault()
    pick(picks[to], true)
  })
})

// ---------------------------------------------------------------- lines from the words to him
const svg = document.querySelector<SVGSVGElement>('#leads')!
const who = scenes.find((s) => s.id === 'who')!
const leads = all('[data-lead]').map((el) => {
  const line = document.createElementNS('http://www.w3.org/2000/svg', 'path')
  const dot = document.createElementNS('http://www.w3.org/2000/svg', 'circle')
  dot.setAttribute('r', '4.5')
  dot.setAttribute('fill', 'currentColor')
  svg.append(line, dot)
  return { el, line, dot, bone: el.dataset.lead!, beside: el.dataset.beside!.split(',').map(Number) as [number, number, number] }
})
// ---------------------------------------------------------------- words step aside where he passes
const words = scenes.flatMap((s) => all('.front, .parts li, .moods h2, .words, .said, .tell h2, .tell p, .soup h2, .soup .lead, .finds, .intro .lead, .go, .about, .offer, .yours h2', s.el.parentElement!).filter((el) => el.closest('[data-act]') === s.el).map((el) => ({ s, el, veil: 1, ink: null as [number, number] | null })))
/** Rough shape of him and his bowl: a bone, how far above it, how wide and how high around it. */
const SHAPE: [string, number, number, number][] = [['bowl', 0.18, 0.42, 0.19], ['torso', 0, 0.27, 0.27], ['stalk_2', 0, 0.1, 0.1], ['stalk_4', 0, 0.08, 0.08], ['stalk_6', 0, 0.08, 0.08], ['stalk_8', 0, 0.08, 0.08], ['bean', 0, 0.12, 0.07]]
const blobs = SHAPE.map(() => ({ x: 0, y: 0, w: 1, h: 1 }))
/** The part of a block that has writing in it, from its left side. */
function inked(el: HTMLElement): [number, number] {
  const box = el.getBoundingClientRect()
  const range = document.createRange()
  let [a, b] = [Infinity, -Infinity]
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)
  while (walk.nextNode()) { range.selectNodeContents(walk.currentNode); for (const r of range.getClientRects()) if (r.width) [a, b] = [Math.min(a, r.left), Math.max(b, r.right)] }
  return a < b ? [a - box.left, b - box.left] : [0, box.width]
}
function clear() {
  const o = { x: 0, y: 0 }
  const q = { x: 0, y: 0 }
  stage!.place('bowl', o)
  let sum = 0
  for (const e of [[1, 0, 0], [0, 1, 0], [0, 0, 1]] as [number, number, number][]) { stage!.place('bowl', q, e); sum += (q.x - o.x) ** 2 + (q.y - o.y) ** 2 }
  const unit = Math.sqrt(sum / 2)
  const over = (stage!.lift * Math.PI) / 180
  SHAPE.forEach(([bone, up, w, h], i) => { stage!.place(bone, o); Object.assign(blobs[i], { x: o.x, y: o.y - up * unit * Math.cos(over), w: w * unit, h: Math.hypot(h * Math.cos(over), w * Math.sin(over)) * unit }) })
  const h = innerHeight
  for (const w of words) {
    const box = w.el.getBoundingClientRect()
    let v = 1
    if (box.bottom > 0 && box.top < h) {
      w.ink ??= inked(w.el)
      const [l, r] = [box.left + w.ink[0], box.left + w.ink[1]]
      for (const b of blobs) v = Math.min(v, soft(((Math.hypot(Math.max(l - b.x, 0, b.x - r) / b.w, Math.max(box.top - b.y, 0, b.y - box.bottom) / b.h) - 1) * Math.min(b.w, b.h) + 14) / 20))
    }
    if (v === w.veil) continue
    w.veil = v
    w.el.classList.toggle('veiled', v < 1)
    w.el.style.setProperty('--veil', v.toFixed(3))
  }
}
const wide = matchMedia('(width >= 64rem)')
let shown = 0
const at = { x: 0, y: 0 }
function draw() {
  clear()
  const p = stage!.toy!.player
  const top = who.el.getBoundingClientRect().top / innerHeight
  const on = here === who && Math.abs(top) < 0.3 && wide.matches && !!p.now && p.now.move.start === 'table' && p.now.move.end === 'table' && (p.time > 0.5 || p.resting)
  shown += ((on ? 1 : 0) - shown) * (still ? 1 : 0.12)
  if (shown < 0.01 && !on) {
    svg.style.opacity = '0'
    return
  }
  svg.style.opacity = '1'
  svg.style.color = who.act.ink
  for (const l of leads) {
    if (!stage!.place(l.bone, at, l.beside)) continue
    const r = l.el.getBoundingClientRect()
    const left = r.left + r.width / 2 < innerWidth / 2
    const x = left ? r.right + 10 : r.left - 12
    const y = r.top + 20
    const u = shown
    const ex = x + (at.x - x) * u
    const ey = y + (at.y - y) * u
    l.line.setAttribute('d', `M${x} ${y}Q${x + (ex - x) * 0.55} ${y} ${ex} ${ey}`)
    l.dot.setAttribute('cx', String(ex))
    l.dot.setAttribute('cy', String(ey))
  }
}

// ---------------------------------------------------------------- little films in the mosaic
const roll = (t: HTMLElement) => {
  const strip = t.querySelector<HTMLElement>('.strip')
  if (!strip || strip.classList.contains('ready') || strip.dataset.asked) return
  strip.dataset.asked = '1'
  const i = new Image()
  i.src = getComputedStyle(t).getPropertyValue('--strip').trim().slice(4, -1).replace(/["']/g, '')
  i.decode().then(() => strip.classList.add('ready'), () => delete strip.dataset.asked)
}
const tiles = all('.tile')
tiles.forEach((t) => { t.addEventListener('pointerenter', () => roll(t)); t.addEventListener('focus', () => roll(t)) })
if (matchMedia('(hover: none)').matches) {
  const eye = new IntersectionObserver((es) => es.forEach((e) => {
    e.target.classList.toggle('near', e.isIntersecting && !still)
    if (e.isIntersecting && !still) roll(e.target as HTMLElement)
  }), { rootMargin: '-30% 0px -30% 0px' })
  tiles.forEach((t) => eye.observe(t))
}

// ---------------------------------------------------------------- the page itself
gsap.registerPlugin(ScrollTrigger, SplitText)
const mm = gsap.matchMedia()
mm.add('(prefers-reduced-motion: no-preference)', () => {
  all('[data-split]').forEach((h) => SplitText.create(h, {
    type: 'lines', mask: 'lines', linesClass: 'split-line', autoSplit: true,
    onSplit: (s) => gsap.from(s.lines, { yPercent: 112, rotate: 2.5, transformOrigin: '0 100%', duration: 0.95, ease: 'power4.out', stagger: 0.09, scrollTrigger: { trigger: h, start: 'top 86%', once: true } }),
  }))
  // only the opacity: what cannot be seen yet can still be reached with the keyboard
  all('[data-rise]').forEach((x) => gsap.from(x, { y: 34, opacity: 0, duration: 0.8, ease: 'power3.out', scrollTrigger: { trigger: x, start: 'top 90%', once: true } }))
  all('.wave').forEach((w) => gsap.fromTo(w, { '--drift': '-2%' }, { '--drift': '9%', ease: 'none', scrollTrigger: { trigger: w, start: 'top bottom', end: 'bottom top', scrub: true } }))
  gsap.from('.bath .pic', { scale: 0.86, rotate: -5, ease: 'none', scrollTrigger: { trigger: '.bath', start: 'top bottom', end: 'center center', scrub: 0.6 } })
  // things on a table lean when it is pulled along
  const table = $('#table')
  const things = all('#table svg')
  const lean = things.map((t, i) => gsap.quickTo(t, 'rotation', { duration: 0.5 + (i % 3) * 0.12, ease: 'elastic.out(1, 0.4)' }))
  let last = table.scrollLeft
  let rest = 0
  const pull = () => {
    const by = Math.max(-9, Math.min(9, (last - table.scrollLeft) * 0.35))
    last = table.scrollLeft
    lean.forEach((f) => f(by))
    clearTimeout(rest)
    rest = window.setTimeout(() => lean.forEach((f) => f(0)), 70)
  }
  table.addEventListener('scroll', pull, { passive: true })
  return () => table.removeEventListener('scroll', pull)
})

hold.addEventListener('click', () => {
  still = !still
  sessionStorage.setItem('still', still ? '1' : '0')
  tell()
  stage?.setStill(still)
  if (here) enter(here, true)
  later()
})
const tell = () => {
  hold.setAttribute('aria-pressed', String(still))
  hold.title = still ? 'Move again' : 'Hold still'
}
calm.addEventListener('change', () => { if (still !== calm.matches && !sessionStorage.getItem('still')) hold.click() })

addEventListener('scroll', later, { passive: true })
addEventListener('resize', () => { fit(); words.forEach((w) => { w.ink = null }); later() })
read()

// ---------------------------------------------------------------- he comes once the page can be read
async function wake() {
  const test = document.createElement('canvas').getContext('webgl2')
  const thrifty = (navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData
  if (!test || thrifty) return
  test.getExtension('WEBGL_lose_context')?.loseContext()
  const { Stage } = await import('../toy/stage')
  const first = here ?? scenes[0]
  const small = Math.min(innerWidth, innerHeight) < 600
  const s = new Stage({ canvas: $<HTMLCanvasElement>('#stage'), base, bowl: first.act.bowl ?? 'ripple', broth: first.act.broth ?? 'shinshu', light: first.act.light, shot: shotOf(first.act), still, small })
  s.onLost = () => {
    root.classList.remove('live')
    hold.hidden = true
    stage = null
    s.dispose()
    read()
  }
  await s.open()
  stage = s
  s.onFrame = draw
  s.onSize = () => { jump = true; read() }
  s.toy!.player.onChange = (t) => {
    moods.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.mood === t.move.name)))
    homeward(t.move.name === 'Stand')
  }
  hold.hidden = false
  here = null
  read()
  s.draw()
  root.classList.add('live')
  if (here) paint(here)
  read()
  Object.assign(window, { miso: s })
}
tell()
const begin = () => ('requestIdleCallback' in window ? requestIdleCallback(() => void wake().catch(fail), { timeout: 1500 }) : setTimeout(() => void wake().catch(fail), 200))
const fail = (e: unknown) => console.warn('MISO stays a picture here.', e)
if (document.readyState === 'complete') begin()
else addEventListener('load', begin)
