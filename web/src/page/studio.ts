import { bowlOf, BOWLS, ROOM, SERVED } from '../data/editions'
import { frameOf, NO_INSET } from '../toy/camera'
import type { LightId } from '../toy/room'
import type { Stage } from '../toy/stage'
import { FPS, moveOf } from '../toy/moves'
import { fit, TOPPINGS, VIEWS } from './view'

const root = document.documentElement
const $ = <T extends Element = HTMLElement>(q: string, from: ParentNode = document) => from.querySelector<T>(q)!
const all = <T extends Element = HTMLElement>(q: string, from: ParentNode = document) => [...from.querySelectorAll<T>(q)]
const base = import.meta.env.BASE_URL.replace(/\/?$/, '/')
const still = matchMedia('(prefers-reduced-motion: reduce)').matches
root.classList.toggle('calm', still)
const main = $('#main')
const tell = (text: string) => { $('#tell').textContent = text }
let stage: Stage | null = null

// ---------------------------------------------------------------- what is chosen
const SPEEDS = [[1, '1×', 'normal'], [0.5, '½×', 'half'], [0.25, '¼×', 'a quarter'], [1.5, '1½×', 'one and a half'], [2, '2×', 'double']] as const
const REST = 'Soak'
/** on: he does the chosen move. way: he is on his way to where it begins. held: it stands still. rest: he has finished and rests. */
type Phase = 'on' | 'way' | 'held' | 'rest'
const now = { move: REST, loop: true, speed: 0, phase: 'rest' as Phase, bowl: 'ripple', broth: 'shinshu', broths: false, light: 'studio' as LightId, floor: 'auto', topping: 'all', view: 'front' }
/** The bowl somebody chose on his page comes along. */
const brought = BOWLS.find((b) => { try { return b.id === sessionStorage.getItem('bowl') } catch { return false } })
if (brought) Object.assign(now, { bowl: brought.id, broth: SERVED[brought.id] })
const tiles = new Map<string, HTMLButtonElement[]>()
const gather = () => { tiles.clear(); all<HTMLButtonElement>('[data-move]').forEach((b) => tiles.set(b.dataset.move!, [...(tiles.get(b.dataset.move!) ?? []), b])) }
gather()
const known = (n: string) => tiles.has(n)
const spoken = (n: string) => $('.name', tiles.get(n)![0]).textContent!

// ---------------------------------------------------------------- playing
const play = $<HTMLButtonElement>('#play')
const scrub = $<HTMLInputElement>('#scrub')
const clock = $('#clock')
const loop = $('#loop')
const length = () => moveOf(now.move).n / FPS
let dragging = false
function choose(name: string, start = true) {
  const m = moveOf(name)
  now.move = name
  now.loop = m.loop
  $('#name').textContent = spoken(name)
  $('#line').textContent = m.line
  loop.setAttribute('aria-pressed', String(now.loop))
  tiles.forEach((list, n) => list.forEach((b) => { b.setAttribute('aria-pressed', String(n === name)); if (n === name) roll(b) }))
  $('#keep').setAttribute('aria-pressed', String(kept.includes(name)))
  history.replaceState(null, '', name === REST ? location.pathname : `#${name}`)
  if (start) begin()
  show()
}
function begin() {
  if (!stage) return
  void stage.play(now.move, { who: 'visitor', loop: now.loop }).catch(() => tell('This move could not be fetched. Please try again.'))
}
const phase = (): Phase => {
  const p = stage?.toy?.player
  if (!p?.now) return 'rest'
  if (p.now.who !== 'visitor') return 'rest'
  if (p.now.move.name !== now.move) return 'way'
  return p.paused ? 'held' : 'on'
}
function toggle() {
  if (!stage) return
  const p = stage.toy!.player
  const f = phase()
  if (f === 'rest' || (f === 'held' && p.time >= length() - 0.01)) begin()
  else stage.pause(!p.paused)
  show()
}
/** Back into his bath, from wherever he is. Asked for less movement, he is simply there. */
function home() {
  choose(REST, !still)
  if (still) seek(0)
}
function seek(t: number) {
  if (!stage) return
  void stage.hold(now.move, Math.min(length(), Math.max(0, t)), now.loop).then(show)
}
const moment = () => (['on', 'held'].includes(phase()) ? stage!.toy!.player.time : 0)
function show() {
  const f = phase()
  const paused = !!stage?.toy?.player.paused
  const running = (f === 'on' || f === 'way') && !paused
  if (play.classList.contains('held') === running) {
    play.classList.toggle('held', !running)
    play.setAttribute('aria-label', running ? 'Pause' : 'Play')
    play.title = `${running ? 'Pause' : 'Play'} (Space)`
  }
  if (f !== now.phase) {
    now.phase = f
    main.dataset.phase = f
  }
  const t = moment()
  if (!dragging) scrub.value = String(Math.round((t / length()) * 1000))
  const part = Number(scrub.value) / 10
  scrub.style.setProperty('--at', `${part}%`)
  const text = `${t.toFixed(1)} / ${length().toFixed(1)} s`
  if (clock.textContent !== text) {
    clock.textContent = text
    scrub.setAttribute('aria-valuetext', `${t.toFixed(1)} of ${length().toFixed(1)} seconds`)
  }
  if (stage) main.style.setProperty('--dim', String(Math.round((1 - stage.room.level) * 1000) / 1000))
}
play.addEventListener('click', toggle)
$('#again').addEventListener('click', () => begin())
$('#rest').addEventListener('click', home)
function again(on: boolean) {
  now.loop = on
  loop.setAttribute('aria-pressed', String(on))
  const p = stage?.toy?.player
  if (p?.now?.move.name === now.move && p.now.who === 'visitor') p.now.loop = on
}
loop.addEventListener('click', () => again(!now.loop))
function speed(i: number) {
  now.speed = i
  const [rate, sign, word] = SPEEDS[i]
  const b = $('#speed')
  $('b', b).textContent = sign
  b.setAttribute('aria-label', `${sign} Speed, ${word}`)
  b.classList.toggle('off', i !== 0)
  if (stage?.toy) stage.toy.player.rate = rate
}
$('#speed').addEventListener('click', () => speed((now.speed + 1) % SPEEDS.length))
scrub.addEventListener('pointerdown', () => { dragging = true })
addEventListener('pointerup', () => { dragging = false })
addEventListener('pointercancel', () => { dragging = false })
scrub.addEventListener('input', () => seek((Number(scrub.value) / 1000) * length()))

// ---------------------------------------------------------------- the library
const roll = (b: HTMLElement) => {
  const i = $<HTMLElement>('i', b)
  if (still || i.dataset.asked) return
  i.dataset.asked = '1'
  const src = `${base}moves/${b.dataset.move}_s.webp`
  const img = new Image()
  img.src = src
  img.decode().then(() => { i.style.backgroundImage = `url(${src})`; i.classList.add('ready') }, () => delete i.dataset.asked)
}
const library = $('#library')
library.addEventListener('click', (e) => {
  const b = (e.target as Element).closest<HTMLElement>('[data-move]')
  if (b) choose(b.dataset.move!)
})
for (const kind of ['pointerover', 'focusin']) library.addEventListener(kind, (e) => { const b = (e.target as Element).closest<HTMLElement>('[data-move]'); if (b) roll(b) })
const shelves = $('#shelves')
const groups = all('[data-group]', shelves)
const cats = all<HTMLAnchorElement>('[data-cat]')
$('#cats').addEventListener('click', (e) => {
  const a = (e.target as Element).closest<HTMLAnchorElement>('[data-cat]')
  if (!a) return
  e.preventDefault()
  search.value = ''
  sift()
  const g = groups.find((x) => x.dataset.group === a.dataset.cat)!
  aimed = a.dataset.cat!
  mark()
  shelves.scrollTo({ top: g.offsetTop - shelves.offsetTop, behavior: still ? 'auto' : 'smooth' })
})
/** The shelf that was asked for. The last ones are too short to reach the top, so the place alone does not tell. */
let aimed = ''
for (const kind of ['wheel', 'pointerdown', 'touchmove', 'keydown']) shelves.addEventListener(kind, () => { aimed = '' }, { passive: true })
function mark() {
  // a shelf counts as soon as it fills most of what one sees, the last one at the very end
  const { scrollTop, clientHeight, scrollHeight } = shelves
  const y = scrollTop + (scrollTop + clientHeight > scrollHeight - 4 ? clientHeight : Math.max(40, clientHeight * 0.35))
  const g = groups.find((x) => !x.hidden && x.dataset.group === aimed) ?? groups.filter((x) => !x.hidden && x.offsetTop - shelves.offsetTop <= y).at(-1)
  cats.forEach((a) => {
    const on = a.dataset.cat === g?.dataset.group
    if (on && !a.classList.contains('on')) { const c = $('#cats'); c.scrollTo({ left: a.offsetLeft - c.clientWidth / 2 + a.offsetWidth / 2, behavior: still ? 'auto' : 'smooth' }) }
    a.classList.toggle('on', on)
    if (on) a.setAttribute('aria-current', 'true')
    else a.removeAttribute('aria-current')
  })
}
shelves.addEventListener('scroll', mark, { passive: true })
const search = $<HTMLInputElement>('#search')
const order = groups.filter((g) => !['kept', 'found'].includes(g.dataset.group!)).map((g) => ({ ul: $('ul', g), list: all('li', g) }))
/** 0: his name for it is that word. Then names that begin with it, names that have it, and the rest. */
const rank = (li: HTMLElement, word: string) => { const n = $('.name', li).textContent!.toLowerCase(); return n === word ? 0 : n.startsWith(word) ? 1 : n.includes(word) ? 2 : 3 }
/** What is found stands on a shelf of its own, the best first. Without a word everything goes back to its place. */
function sift() {
  const word = search.value.toLowerCase().trim().replace(/\s+/g, ' ')
  const hits = word ? order.flatMap((o) => o.list).filter((li) => word.split(' ').every((w) => li.dataset.find!.includes(w))).sort((a, b) => rank(a, word) - rank(b, word)) : []
  for (const o of order) { o.ul.append(...o.list); for (const li of o.list) li.hidden = !!word && !hits.includes(li) }
  $('#found').replaceChildren(...hits)
  for (const g of groups) g.hidden = !!word || (g.dataset.group === 'kept' && !kept.length)
  $('#g-found').hidden = !hits.length
  $('#none').hidden = !word || hits.length > 0
  if (word) { shelves.scrollTop = 0; tell(`${hits.length} ${hits.length === 1 ? 'move' : 'moves'} found`) }
  mark()
}
search.addEventListener('input', () => { aimed = ''; sift() })
search.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && search.value) { search.value = ''; sift() }
  if (e.key === 'Enter') { const b = $<HTMLElement>('#found [data-move]'); if (b) choose(b.dataset.move!) }
})
$('#any').addEventListener('click', () => {
  const list = [...tiles.keys()].filter((n) => n !== now.move)
  const n = list[Math.floor(Math.random() * list.length)]
  choose(n)
  aimed = ''
  if (search.value) { search.value = ''; sift() }
  tiles.get(n)!.at(-1)!.scrollIntoView({ block: 'center', behavior: still ? 'auto' : 'smooth' })
  tell(spoken(n))
})
// moves somebody wants to find again, on this device only
const recall = (): string[] => { try { return (JSON.parse(localStorage.getItem('miso-kept') ?? '[]') as string[]).filter(known) } catch { return [] } }
let kept = recall()
function shelve() {
  const ul = $('#kept')
  ul.replaceChildren(...kept.map((n) => { const li = tiles.get(n)!.at(-1)!.closest('li')!.cloneNode(true) as HTMLElement; const i = $<HTMLElement>('i', li); i.className = ''; delete i.dataset.asked; i.style.backgroundImage = ''; li.hidden = false; return li }))
  $('#g-kept').hidden = !kept.length || !!search.value.trim()
  $<HTMLElement>('[data-cat="kept"]').hidden = !kept.length
  gather()
}
$('#keep').addEventListener('click', () => {
  const on = !kept.includes(now.move)
  kept = on ? [now.move, ...kept] : kept.filter((n) => n !== now.move)
  try { localStorage.setItem('miso-kept', JSON.stringify(kept)) } catch { /* private window: kept until it is closed */ }
  $('#keep').setAttribute('aria-pressed', String(on))
  const top = shelves.scrollHeight
  shelve()
  if (shelves.scrollTop > 0) shelves.scrollTop += shelves.scrollHeight - top
  mark()
  tell(on ? `${spoken(now.move)} is kept` : `${spoken(now.move)} is no longer kept`)
})

// ---------------------------------------------------------------- the table and the room
const light = (hex: string) => { const [r, g, b] = [1, 3, 5].map((i) => { const c = parseInt(hex.slice(i, i + 2), 16) / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4 }); return 0.2126 * r + 0.7152 * g + 0.0722 * b }
const LEVEL: Record<LightId, number> = { studio: 1, morning: 0.93, night: 0.4, paper: 1 }
const hexOf = () => (now.floor === 'auto' ? ROOM[now.bowl].ground : now.floor)
function floor(cut = false) {
  const hex = hexOf()
  const ink = light(hex) * LEVEL[now.light] ** 2 > 0.19 ? '#2a1710' : '#fbf5e6'
  $('#room').style.setProperty('--room', hex)
  main.style.setProperty('--ink', ink)
  main.style.setProperty('--ground-now', hex)
  root.style.setProperty('--nav', matchMedia('(width >= 64rem)').matches ? '#2a1710' : ink)
  $<HTMLMetaElement>('meta[name=theme-color]').content = hex
  stage?.floor(hex, cut)
}
const pick = (name: string, value: string) => { const i = $<HTMLInputElement>(`input[name="${name}"][value="${value}"]`); if (i) i.checked = true }
async function bowl(id: string) {
  now.bowl = id
  const b = bowlOf(id)
  // every bowl comes with its own broth until somebody has chosen one
  if (!now.broths) { now.broth = SERVED[id]; pick('broth', now.broth); stage?.broth(now.broth) }
  floor()
  tell(`${b.name}. ${b.line}`)
  try { await stage?.bowl(id) } catch { tell('This bowl could not be fetched. Please try again.') }
  stage?.floor(hexOf())
}
$('#side').addEventListener('change', (e) => {
  const { name, value } = e.target as HTMLInputElement
  if (name === 'bowl') void bowl(value)
  if (name === 'broth') { now.broth = value; now.broths = true; stage?.broth(value) }
  if (name === 'topping') { now.topping = value; stage?.topping([...TOPPINGS.find((t) => t.id === value)!.shows]) }
  if (name === 'light') { now.light = value as LightId; stage?.light(now.light); floor() }
  if (name === 'floor') { now.floor = value; floor() }
})
$('#side').addEventListener('pointerover', (e) => { const i = (e.target as Element).closest('label')?.querySelector<HTMLInputElement>('input[name=bowl]'); if (i) void stage?.toy?.fetchBowl(i.value).catch(() => {}) })
const views = all<HTMLButtonElement>('[data-view]')
/** Two steps closer than the view itself and no more: he has to stay in one piece. */
const STEP = 1.22
const CLOSEST = STEP ** 2
const FARTHEST = 0.75
let near = 1
let from = VIEWS[0]
let inset = NO_INSET
/** Points the camera at him: on his own in the close views, with his bowl in the others. */
function aim(cut = false, pace = 0) {
  const p = stage?.toy?.player
  if (!stage || !p?.now) return
  const { camera, size } = stage
  const own = frameOf(from.shot, size.x, size.y, inset)
  const { turn, lift } = now.view ? own : camera.goal
  // a little less than there is: what comes towards the camera grows
  const unit = (own.size * size.y) / 0.94
  const to = from.shot.follow
    ? { ax: own.ax, ay: own.ay, az: own.az, size: own.size * near }
    : fit({ ...own, turn, lift }, Math.max(80, size.x - inset.left - inset.right - 32) / unit, Math.max(80, size.y - inset.top - inset.bottom) / unit, near, p.now.frames, p.time)
  const g = camera.goal
  if (!cut && Math.abs(to.ax - g.ax) + Math.abs(to.ay - g.ay) + Math.abs(to.az - g.az) + Math.abs(to.size / g.size - 1) < 0.002) return
  // back in good time before he jumps, and closer again without haste
  if (!fingers.size) camera.pace = pace || (to.size < camera.now.size * 0.97 ? 7 : 3.6)
  camera.to(to, cut || still)
  stage.touch()
}
function step() {
  for (const [id, end] of [['#nearer', near >= CLOSEST - 1e-6], ['#farther', near <= FARTHEST + 1e-6]] as const) $(id).setAttribute('aria-disabled', String(end))
}
const press = () => views.forEach((b) => { const on = b.dataset.view === now.view; b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)) })
function look(id: string, cut = false) {
  now.view = id
  main.dataset.seen = id
  from = VIEWS.find((v) => v.id === id)!
  near = 1
  press()
  step()
  stage?.frame(from.shot, cut)
  aim(cut)
}
views.forEach((b) => b.addEventListener('click', () => look(b.dataset.view!)))
/** From here on somebody holds the camera. */
const moved = () => { if (now.view) { now.view = ''; press() } }
function zoom(by: number) {
  const to = Math.min(CLOSEST, Math.max(FARTHEST, near * by))
  if (!stage || Math.abs(to / near - 1) < 1e-6) return
  near = to
  stage.orbit(0, 0)
  moved()
  step()
  aim(false, 14)
}
$('#nearer').addEventListener('click', () => { if (near >= CLOSEST - 1e-6) tell('Any closer and he would blush'); else zoom(STEP) })
$('#farther').addEventListener('click', () => { if (near <= FARTHEST + 1e-6) tell('Any farther and he would feel lonely'); else zoom(1 / STEP) })
const full = $<HTMLButtonElement>('#full')
full.hidden = !document.fullscreenEnabled
const whole = () => { if (document.fullscreenElement) void document.exitFullscreen(); else void root.requestFullscreen?.().catch(() => {}) }
full.addEventListener('click', whole)
document.addEventListener('fullscreenchange', () => full.setAttribute('aria-label', document.fullscreenElement ? 'Leave the whole screen' : 'Whole screen'))
async function photo() {
  if (!stage) return
  const b = await stage.snap(1800, 1800, hexOf())
  const a = document.createElement('a')
  a.href = URL.createObjectURL(b)
  a.download = `miso-${now.move.toLowerCase()}-${now.bowl}.png`
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 4000)
  tell('The picture is saved')
}
$('#photo').addEventListener('click', () => void photo())
$('#reset').addEventListener('click', () => {
  Object.assign(now, { bowl: 'ripple', broth: 'shinshu', broths: false, light: 'studio', floor: 'auto', topping: 'all' })
  for (const [k, v] of [['bowl', 'ripple'], ['broth', 'shinshu'], ['light', 'studio'], ['floor', 'auto'], ['topping', 'all']]) pick(k, v)
  stage?.light('studio')
  stage?.topping([...TOPPINGS[0].shows])
  void bowl('ripple')
  speed(0)
  look('front')
  home()
  tell('Everything is as it was')
})

// ---------------------------------------------------------------- hands on him
const canvas = $<HTMLCanvasElement>('#stage')
const fingers = new Map<number, { x: number; y: number }>()
canvas.addEventListener('pointerdown', (e) => {
  canvas.setPointerCapture(e.pointerId)
  fingers.set(e.pointerId, { x: e.clientX, y: e.clientY })
})
canvas.addEventListener('pointermove', (e) => {
  const f = fingers.get(e.pointerId)
  if (!f || !stage) return
  const dx = e.clientX - f.x
  const dy = e.clientY - f.y
  if (!dx && !dy) return
  moved()
  if (fingers.size === 1) {
    if (e.shiftKey || e.buttons === 2 || e.buttons === 4) stage.pan(dx, dy)
    else stage.orbit(-dx * 0.38, dy * 0.28)
  } else {
    const [a, b] = [...fingers.values()]
    const before = Math.hypot(a.x - b.x, a.y - b.y)
    Object.assign(f, { x: e.clientX, y: e.clientY })
    zoom(Math.hypot(a.x - b.x, a.y - b.y) / Math.max(1, before))
    stage.pan(dx / 2, dy / 2)
  }
  Object.assign(f, { x: e.clientX, y: e.clientY })
})
for (const k of ['pointerup', 'pointercancel']) canvas.addEventListener(k, (e) => fingers.delete((e as PointerEvent).pointerId))
canvas.addEventListener('contextmenu', (e) => e.preventDefault())
canvas.addEventListener('dblclick', () => look('front'))
canvas.addEventListener('wheel', (e) => { e.preventDefault(); zoom(Math.exp(-Math.max(-60, Math.min(60, e.deltaY)) * 0.0035)) }, { passive: false })
canvas.addEventListener('keydown', (e) => {
  const by = { ArrowLeft: [-9, 0], ArrowRight: [9, 0], ArrowUp: [0, 6], ArrowDown: [0, -6] }[e.key]
  if (!by) return
  e.preventDefault()
  e.stopPropagation()
  moved()
  stage?.orbit(by[0], by[1])
})
addEventListener('keydown', (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey || root.style.overflow === 'hidden') return
  const t = e.target as HTMLElement
  if (t instanceof HTMLInputElement && t.type === 'search') return
  const button = t.closest('button, a, input, [role=radio]')
  if ((e.key === ' ' || e.key === 'Enter') && button) return
  if (e.key.startsWith('Arrow') && t instanceof HTMLInputElement) return
  const act: Record<string, () => void> = {
    ' ': toggle, ArrowLeft: () => seek(moment() - 1 / FPS), ArrowRight: () => seek(moment() + 1 / FPS), r: begin, l: () => again(!now.loop), s: () => speed((now.speed + 1) % SPEEDS.length),
    Home: home, f: whole, p: () => void photo(), '+': () => zoom(STEP), '=': () => zoom(STEP), '-': () => zoom(1 / STEP), '0': () => look('front'), '/': () => { panel('moves'); search.focus() },
  }
  const f = act[e.key] ?? act[e.key.toLowerCase()]
  if (!f) return
  e.preventDefault()
  f()
})

// ---------------------------------------------------------------- the drawer on small screens
const small = matchMedia('(width < 64rem)')
const tabs = all<HTMLButtonElement>('[data-tab]')
const grip = $('#grip')
function panel(id: string) {
  main.dataset.panel = id
  tabs.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.tab === id)))
}
tabs.forEach((b) => b.addEventListener('click', () => panel(b.dataset.tab!)))
function tall(on: boolean) {
  main.classList.toggle('tall', on)
  grip.setAttribute('aria-expanded', String(on))
  grip.setAttribute('aria-label', on ? 'Make the panel smaller' : 'Make the panel taller')
}
grip.addEventListener('click', () => tall(!main.classList.contains('tall')))
let pull = 0
$('#tabs').addEventListener('pointerdown', (e) => { pull = (e as PointerEvent).clientY })
$('#tabs').addEventListener('pointerup', (e) => { const d = (e as PointerEvent).clientY - pull; if (Math.abs(d) > 24) tall(d < 0) })
/** Keeps him in the part of the picture that nothing covers. */
function room(cut = false) {
  if (!stage) return
  const s = $('#scene').getBoundingClientRect()
  const side = $('#side').getBoundingClientRect()
  const lib = library.getBoundingClientRect()
  const bar = $('#bar').getBoundingClientRect()
  const low = s.bottom - bar.top
  if (!small.matches) inset = { left: lib.width, top: 24, right: side.width, bottom: low + 30 }
  // held sideways he stands beside his name; with the tall drawer between his name and the menu
  else if (matchMedia('(orientation: landscape)').matches) inset = { left: 44, top: 8, right: s.right - bar.right, bottom: low + 14 }
  else inset = { left: 0, top: main.classList.contains('tall') ? 8 : 58, right: 0, bottom: low + 14 }
  main.style.setProperty('--low', `${low}px`)
  main.style.setProperty('--beside', `${inset.right}px`)
  stage.keep(inset, cut)
  aim(cut)
}
// the drawer grows without a change of the bar or the page: its own size tells
for (const q of ['#bar', '#library', '#side']) new ResizeObserver(() => room()).observe($(q))
new ResizeObserver(() => { room(); floor() }).observe(main)

// ---------------------------------------------------------------- he comes
async function wake() {
  const { Stage } = await import('../toy/stage')
  const s = new Stage({ canvas, base, bowl: now.bowl, broth: now.broth, light: now.light, shot: VIEWS[0].shot, still, small: Math.min(innerWidth, innerHeight) < 600 })
  s.onLost = () => {
    stage = null
    s.dispose()
    fail()
  }
  await s.open()
  stage = s
  s.onFrame = () => { show(); aim() }
  s.toy!.player.onChange = () => { show(); aim() }
  s.onSize = () => room(true)
  Object.assign(window, { miso: s })
  room(true)
  floor(true)
  look('front', true)
  scrub.disabled = false
  root.classList.add('live')
  if (now.move !== REST) begin()
  else if (!still) void s.play(REST, { who: 'visitor', loop: true })
  show()
}
function fail() {
  root.classList.remove('live')
  $('#wait').innerHTML = 'He cannot come to life in this browser. The little films still play.'
  const img = $<HTMLImageElement>('#stand')
  library.addEventListener('click', () => { img.src = `${base}moves/${now.move}.webp` })
}
pick('bowl', now.bowl)
pick('broth', now.broth)
shelve()
const wish = decodeURIComponent(location.hash.slice(1))
choose(known(wish) ? wish : REST, false)
if (known(wish)) tiles.get(wish)!.at(-1)!.scrollIntoView({ block: 'center' })
addEventListener('hashchange', () => { const w = decodeURIComponent(location.hash.slice(1)); if (known(w)) choose(w) })
floor()
mark()
wake().catch((e) => { console.warn('MISO stays a picture here.', e); fail() })
