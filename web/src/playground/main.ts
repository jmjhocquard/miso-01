import { clipOf, FPS, type ClipId } from '../data/clips'
import { editionOf, EDITIONS, type EditionId } from '../data/editions'
import { GROUNDS, LOOKS, PARTS, TOUCH, typeOn, VIEWS } from '../data/studio'
import { Ground } from '../page/ground'
import { frameOf, NO_INSET, type Inset, type ShotId } from '../stage/camera'
import type { Look } from '../stage/character'
import { FINISHES, type FinishId } from '../stage/coat'
import { LIGHTS, type LightId } from '../stage/room'
import { Stage } from '../stage/stage'
import sizes from '../data/facts.json'
import { PoseLab } from './poselab'

const $ = <T extends Element>(q: string) => document.querySelector<T>(q)!
const all = <T extends Element>(q: string) => [...document.querySelectorAll<T>(q)]
const root = document.documentElement
const ask = new URLSearchParams(location.search)
const base = import.meta.env.BASE_URL.replace(/\/?$/, '/')
const calm = matchMedia('(prefers-reduced-motion: reduce)')
const upright = matchMedia('(max-aspect-ratio: 1/1)')
/** A window so small that everything is one page to scroll: a phone's worth of space, or a page enlarged four times. */
const tiny = matchMedia('(max-width: 640px) and (max-height: 420px)')
const canvas = $<HTMLCanvasElement>('#miso')
const table = $<HTMLElement>('#table')
const desk = $<HTMLElement>('#desk')
const news = $<HTMLElement>('#news')
const ground = new Ground($('#ground'))
type Tab = 'acts' | 'pose' | 'dress' | 'inspect'
const TABS: Tab[] = ['acts', 'pose', 'dress', 'inspect']

let stage: Stage | null = null
let lab: PoseLab | null = null
let tab: Tab = 'acts'
let edition: EditionId = 'red-miso'
let under = 'own'
let shot: ShotId = 'studio'
let folded = false
let seen: Look = 'finished'

/** Says something for a moment, at the foot of the window and to screen readers. */
let hush = 0
function say(words: string) {
  news.textContent = words
  news.classList.add('on')
  clearTimeout(hush)
  hush = window.setTimeout(() => news.classList.remove('on'), 3200)
}
/** A computer without a graphics card, or a phone: fewer pixels, smaller maps, the same movements. */
function lightweight() {
  return ask.has('light') || matchMedia('(pointer: coarse)').matches || (navigator.hardwareConcurrency ?? 8) <= 4
}

// ------------------------------------------------------------------ arriving
async function begin() {
  root.classList.remove('no3d')
  $<HTMLElement>('#without').hidden = true
  const bar = $<HTMLElement>('#arrive')
  bar.hidden = false
  const small = lightweight()
  const total = sizes.files.model + (small ? sizes.files.small : sizes.files.maps)
  try {
    stage = new Stage({
      canvas, base: `${base}miso/`, edition, shot, still: calm.matches, light: small,
      onLoad: (bytes) => {
        const part = Math.min(1, bytes / total)
        bar.style.setProperty('--come', part.toFixed(3))
        bar.setAttribute('aria-valuenow', String(Math.round(part * 100)))
        $<HTMLElement>('.wordmark').style.setProperty('--lid', (1 - part * 0.55).toFixed(3))
      },
    })
  } catch {
    return without('This browser cannot draw in three dimensions, or was told not to.', false)
  }
  stage.keep(room(), true)
  stage.onLost = () => without('The live picture stopped. That happens when the computer needs its graphics card elsewhere.', true)
  if (ask.has('debug')) (window as unknown as { miso: unknown }).miso = { stage, lab: () => lab }
  try {
    await stage.open()
  } catch (e) {
    console.warn('MISO could not be loaded:', e)
    stage.dispose()
    stage = null
    return without(navigator.onLine === false ? 'There is no connection.' : 'His files did not arrive.', true)
  }
  if (stage.gl.getContext().isContextLost()) return
  let lid = -1
  stage.onFrame = () => {
    const him = stage?.him
    if (!him) return
    if (Math.abs(him.lid - lid) > 0.015) $<HTMLElement>('.wordmark').style.setProperty('--lid', (lid = him.lid).toFixed(3))
    ground.level(stage!.level)
    clock()
    lab?.follow()
  }
  lab = new PoseLab(stage, say)
  root.classList.add('ready')
  bar.hidden = true
  $('#main').setAttribute('data-ready', 'true')
  // a browser that comes back to this page puts its controls where they were left
  stage.him!.speed = +$<HTMLInputElement>('input[name=speed]:checked').value
  if (view.value !== shot) look(view.value as ShotId)
  react(alive.checked)
  facts()
  dress()
  const act = ask.get('act')
  show((TABS.find((t) => `#${t}` === location.hash) ?? 'acts') as Tab)
  if (act && clipOf(act).id === act) play(act as ClipId)
}
function without(why: string, again: boolean) {
  root.classList.remove('ready')
  root.classList.add('no3d')
  $<HTMLElement>('#arrive').hidden = true
  $('#why').textContent = why
  $<HTMLElement>('#without').hidden = false
  $<HTMLElement>('#retry').hidden = !again
  $('#main').setAttribute('data-ready', 'without')
}
$('#retry').addEventListener('click', () => location.reload())

// ------------------------------------------------------------------ the room he has beside the controls
function room(): Inset {
  if (tiny.matches) return { ...NO_INSET, top: 8, bottom: 8 }
  // in an upright window the table itself ends where the controls begin
  if (upright.matches && !folded) return { ...NO_INSET, top: 26, bottom: 32 }
  if (folded || root.classList.contains('no3d')) return { ...NO_INSET, top: 56, bottom: 52 }
  return { left: desk.offsetLeft + desk.offsetWidth, right: 0, top: 40, bottom: 40 }
}
function lay(cut = true) {
  stage?.keep(room(), cut)
  const p = $<HTMLElement>('#stand-in')
  const [w, h] = [table.clientWidth, table.clientHeight]
  const f = frameOf('studio', w, h, room())
  p.style.height = `${((f.size * h) / 0.6).toFixed(1)}px`
  p.style.left = `${((0.5 + f.x) * w).toFixed(1)}px`
  p.style.top = `${((0.5 - f.y) * h).toFixed(1)}px`
}
new ResizeObserver(() => lay()).observe(table)
/** What he does comes first beside a wide picture. Under an upright one it is what he is doing now, and the way to stop it. */
const order = () => (upright.matches && !tiny.matches ? $('#acts').before($('#player')) : $('#acts').after($('#player')))
order()
for (const q of [upright, tiny]) q.addEventListener('change', () => (order(), lay()))
function fold(on: boolean) {
  folded = on
  root.classList.toggle('folded', on)
  const b = $<HTMLElement>('#fold')
  b.setAttribute('aria-expanded', String(!on))
  b.firstChild!.textContent = on ? 'Show' : 'Hide'
  desk.toggleAttribute('inert', on)
  lay(false)
}
$('#fold').addEventListener('click', () => fold(!folded))
$('.skip').addEventListener('click', () => folded && fold(false))

// ------------------------------------------------------------------ tabs
function show(t: Tab, focus = false) {
  tab = t
  for (const x of TABS) {
    const b = $<HTMLElement>(`#tab-${x}`)
    b.setAttribute('aria-selected', String(x === t))
    b.tabIndex = x === t ? 0 : -1
    $<HTMLElement>(`#panel-${x}`).hidden = x !== t
  }
  if (focus) $<HTMLElement>(`#tab-${t}`).focus()
  history.replaceState(null, '', t === 'acts' ? location.pathname + location.search : `#${t}`)
  if (!stage?.him) return
  if (t === 'pose') void lab!.open()
  else lab!.rest()
  // whichever way he comes back to his clips, the strings let go of him
  if (t === 'acts' && lab!.close()) stage.play('soak', true)
  if (t === 'acts') {
    shown = -1
    clock()
  }
  label()
  working()
}
TABS.forEach((t, i) => {
  const b = $<HTMLElement>(`#tab-${t}`)
  b.addEventListener('click', () => show(t))
  b.addEventListener('keydown', (e) => {
    const to = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: TABS.length - 1 }[e.key]
    if (to === undefined) return
    e.preventDefault()
    show(TABS[(to + TABS.length) % TABS.length], true)
  })
})
addEventListener('hashchange', () => {
  const t = TABS.find((x) => `#${x}` === location.hash)
  if (t && t !== tab) show(t)
})

// ------------------------------------------------------------------ acts
const hold = $<HTMLButtonElement>('#hold')
const scrub = $<HTMLInputElement>('#scrub')
const alive = $<HTMLInputElement>('#alive')
let marked: ClipId | '' = ''
function told(id: ClipId) {
  if (marked === id) return
  marked = id
  all<HTMLElement>('[data-act]').forEach((b) => (b.dataset.act === id ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current')))
  $('#remark-acts').textContent = clipOf(id).line
  scrub.max = String(clipOf(id).frames)
  $('#long').textContent = (clipOf(id).frames / FPS).toFixed(1)
}
function play(id: ClipId) {
  if (!stage?.him) return
  if (tab === 'pose') show('acts')
  stage.play(id)
  label()
  $('#told').textContent = `${clipOf(id).name}. ${clipOf(id).line}`
}
function label() {
  hold.textContent = stage?.isPaused ? 'Go on' : 'Hold'
}
let shown = -1
/** The slider and the clock tell what is really playing, also when he goes back to his bath by himself. */
function clock() {
  const him = stage!.him!
  if (tab !== 'acts' || him.posing) return
  told(him.playing)
  const f = Math.round(him.time * FPS)
  if (f === shown) return
  shown = f
  if (document.activeElement !== scrub || !stage!.isPaused) scrub.value = String(f)
  $('#now').textContent = him.time.toFixed(1)
  scrub.setAttribute('aria-valuetext', `${him.time.toFixed(1)} seconds`)
}
all<HTMLElement>('[data-act]').forEach((b) => b.addEventListener('click', () => play(b.dataset.act as ClipId)))
hold.addEventListener('click', () => {
  stage?.pause(!stage.isPaused)
  label()
})
$('#again').addEventListener('click', () => {
  if (!stage?.him) return
  stage.play(stage.him.playing, true)
  label()
})
$('#loop').addEventListener('click', (e) => {
  if (!stage?.him) return
  stage.him.loop = !stage.him.loop
  ;(e.currentTarget as HTMLElement).setAttribute('aria-pressed', String(stage.him.loop))
  say(stage.him.loop ? 'He repeats himself until you say otherwise.' : 'Once is enough.')
})
$('#neutral').addEventListener('click', () => {
  if (!stage?.him) return
  stage.play('soak', true)
  stage.seek(0)
  label()
})
scrub.addEventListener('input', () => {
  stage?.seek(+scrub.value / FPS)
  label()
})
all<HTMLInputElement>('input[name=speed]').forEach((r) => r.addEventListener('change', () => stage?.him && (stage.him.speed = +r.value)))

// ------------------------------------------------------------------ reactions
function react(on: boolean) {
  if (!stage?.him) return
  stage.him.whims = on && !calm.matches
  if (!on || calm.matches) stage.him.look(0, 0)
  $<HTMLElement>('#lively').hidden = calm.matches
  $<HTMLElement>('#quiet').hidden = !calm.matches
}
alive.addEventListener('change', () => react(alive.checked))
if (matchMedia('(hover: hover) and (pointer: fine)').matches) {
  let late = 0
  addEventListener('pointermove', (e) => {
    if (!alive.checked || calm.matches || !stage?.him) return
    clearTimeout(late)
    const r = canvas.getBoundingClientRect()
    const f = stage.rig.now
    const x = (e.clientX - r.left) / r.width - 0.5 - f.x
    const y = 0.5 - (e.clientY - r.top) / r.height - f.y
    stage.him.look(Math.max(-1, Math.min(1, x * 2.6)), Math.max(-1, Math.min(1, y * 2.2)))
    late = window.setTimeout(() => stage?.him?.look(0, 0), 3600)
  }, { passive: true })
}
/** A tap on the soup stirs it, a tap on him gets an answer that fits the place. */
function poke(x: number, y: number) {
  if (!stage?.him || stage.isPaused || !alive.checked || tab === 'pose' || stage.him.posing) return
  if (stage.stir(x, y)) return
  const s = stage.spot(x, y)
  if (s) {
    stage.play(TOUCH[s])
    label()
  }
}

// ------------------------------------------------------------------ the camera
const fingers = new Map<number, { x: number; y: number }>()
let tap: { x: number; y: number } | null = null
table.addEventListener('pointerdown', (e) => {
  if ((e.target as Element).closest('button')) return
  table.setPointerCapture(e.pointerId)
  fingers.set(e.pointerId, { x: e.clientX, y: e.clientY })
  tap = fingers.size === 1 && e.button === 0 ? { x: e.clientX, y: e.clientY } : null
  root.classList.add('turning')
})
table.addEventListener('pointermove', (e) => {
  const p = fingers.get(e.pointerId)
  if (!p || !stage) return
  if (tap && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) > 6) tap = null
  const [dx, dy] = [e.clientX - p.x, e.clientY - p.y]
  const other = [...fingers].find(([id]) => id !== e.pointerId)?.[1]
  if (other) {
    const was = Math.hypot(p.x - other.x, p.y - other.y)
    if (was > 0) stage.zoom(Math.hypot(e.clientX - other.x, e.clientY - other.y) / was)
    stage.pan(dx / 2, dy / 2)
  } else if (e.shiftKey || e.buttons & 6) stage.pan(dx, dy)
  else if (!tap) stage.orbit(-dx * 0.34, dy * 0.2)
  p.x = e.clientX
  p.y = e.clientY
})
const up = (e: PointerEvent) => {
  fingers.delete(e.pointerId)
  if (!fingers.size) root.classList.remove('turning')
}
table.addEventListener('pointerup', (e) => {
  up(e)
  if (tap) poke(e.clientX, e.clientY)
  tap = null
})
table.addEventListener('pointercancel', up)
table.addEventListener('contextmenu', (e) => e.preventDefault())
table.addEventListener('wheel', (e) => {
  e.preventDefault()
  stage?.zoom(Math.exp(-Math.max(-120, Math.min(120, e.deltaY)) * 0.0016))
}, { passive: false })
const view = $<HTMLSelectElement>('#view')
function look(id: ShotId) {
  shot = id
  view.value = id
  stage?.frame(id)
}
view.addEventListener('change', () => look(view.value as ShotId))
$('#reset').addEventListener('click', () => {
  look('studio')
  say('Back to where you came in.')
})
$('#closer').addEventListener('click', () => stage?.zoom(1.3))
$('#farther').addEventListener('click', () => stage?.zoom(1 / 1.3))
table.addEventListener('keydown', (e) => {
  if (!stage || e.ctrlKey || e.metaKey || e.altKey || (e.target as Element).closest('button')) return
  const k = e.key
  const move = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[k]
  const v = VIEWS.find((x) => x.key === k)
  if (move && e.shiftKey) stage.pan(move[0] * 40, -move[1] * 40)
  else if (move) stage.orbit(move[0] * 12, move[1] * 6)
  else if (k === '+' || k === '=') stage.zoom(1.15)
  else if (k === '-') stage.zoom(1 / 1.15)
  else if (k === '0') look('studio')
  else if (v) look(v.id)
  else if (k === ' ') hold.click()
  else return
  e.preventDefault()
})
const full = $<HTMLButtonElement>('#full')
if (document.fullscreenEnabled) {
  full.hidden = false
  full.addEventListener('click', () => void (document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen()).catch(() => say('This browser keeps its frame.')))
  document.addEventListener('fullscreenchange', () => {
    full.setAttribute('aria-pressed', String(!!document.fullscreenElement))
    full.textContent = document.fullscreenElement ? 'Leave full screen' : 'Full screen'
  })
}
$('#snap').addEventListener('click', async () => {
  if (!stage?.him) return
  const clear = $<HTMLInputElement>('#clear').checked
  const eye = $('#blink')
  eye.classList.remove('shut')
  void (eye as HTMLElement).offsetWidth
  eye.classList.add('shut')
  try {
    const url = URL.createObjectURL(await stage.snap(3000, clear ? null : ground.colour))
    const a = Object.assign(document.createElement('a'), { href: url, download: `miso-01-${edition}${clear ? '-clear' : ''}.png` })
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 20000)
    say('Taken. He did not blink.')
  } catch {
    say('The picture did not come out. Try again.')
  }
})

// ------------------------------------------------------------------ dress
function press(group: string, id: string) {
  all<HTMLElement>(`[data-${group}]`).forEach((b) => b.setAttribute('aria-pressed', String(b.dataset[group] === id)))
}
/** Clay and wire have no colours. Who dresses him wants to see it. */
function uncover() {
  if (seen === 'finished' || seen === 'part' || seen === 'trails') return ''
  inspect('finished')
  return ' Shown finished again, so that you can see it.'
}
/** Brings ground, words and lamps in line with what is chosen. */
function dress(cut = false) {
  const e = editionOf(edition)
  const own = under === 'own'
  const hex = own ? e.ground : GROUNDS.find((g) => g.id === under)!.colour
  ground.to(hex, own ? e.type : typeOn(hex), cut || calm.matches)
  stage?.edition(e)
  stage?.floor(hex)
}
all<HTMLElement>('[data-bath]').forEach((b) => b.addEventListener('click', () => {
  edition = b.dataset.bath as EditionId
  press('bath', edition)
  $('#remark-dress').textContent = editionOf(edition).note + uncover()
  dress()
}))
all<HTMLElement>('[data-finish]').forEach((b) => b.addEventListener('click', () => {
  const id = b.dataset.finish as FinishId
  press('finish', id)
  stage?.finish(id)
  $('#remark-dress').textContent = FINISHES.find((f) => f.id === id)!.remark + uncover()
}))
all<HTMLElement>('[data-light]').forEach((b) => b.addEventListener('click', () => {
  const id = b.dataset.light as LightId
  press('light', id)
  stage?.light(id)
  $('#remark-dress').textContent = LIGHTS.find((l) => l.id === id)!.remark
}))
all<HTMLElement>('[data-ground]').forEach((b) => b.addEventListener('click', () => {
  under = b.dataset.ground!
  press('ground', under)
  dress()
}))

// ------------------------------------------------------------------ inspect
function inspect(id: Look) {
  seen = id
  press('look', seen)
  $('#remark-inspect').textContent = LOOKS.find((l) => l.id === seen)!.remark
  $<HTMLElement>('#parts').hidden = seen !== 'part'
  stage?.wear(seen)
  if (seen === 'part') $<HTMLInputElement>('#parts input:checked').dispatchEvent(new Event('change', { bubbles: true }))
}
all<HTMLElement>('[data-look]').forEach((b) => b.addEventListener('click', () => inspect(b.dataset.look as Look)))
const number = (n: number) => Math.round(n).toLocaleString('en-GB')
const rows = (list: [string, string][]) => list.map(([k, v]) => {
  const d = document.createElement('div')
  d.append(Object.assign(document.createElement('dt'), { textContent: k }), Object.assign(document.createElement('dd'), { textContent: v }))
  return d
})
function facts() {
  const f = stage!.facts!
  $('#facts').replaceChildren(...rows([
    ['Model', `${(f.bytes / 1e6).toFixed(2)} MB`], ['Meshes', number(f.meshes)], ['Vertices', number(f.vertices)], ['Triangles', number(f.triangles)], ['Materials', number(f.materials)],
    ['Joints', number(f.joints)], ['Animations', number(f.clips)], ['Morph targets', number(f.morphs)], ...f.maps.map((m) => [`Map: ${m.name}`, `${m.width} × ${m.height}`] as [string, string]),
  ]))
  const box = $('#parts')
  box.replaceChildren(...Object.keys(PARTS).filter((m) => stage!.him!.materials.includes(m)).map((m, i) => {
    const l = document.createElement('label')
    const r = Object.assign(document.createElement('input'), { type: 'radio', name: 'part', value: m, checked: i === 0 })
    r.addEventListener('change', () => stage?.only(m))
    l.append(r, Object.assign(document.createElement('span'), { textContent: PARTS[m] }))
    return l
  }))
}
/** Four times a second, while somebody reads it, and only when there is something new. */
let reading = 0
let last = ''
function working() {
  clearTimeout(reading)
  if (tab !== 'inspect' || !stage?.him) return
  reading = window.setTimeout(working, 250)
  if (document.hidden) return
  const w = stage.work
  const him = stage.him
  const list: [string, string][] = [
    ['Draw calls', number(w.calls)], ['Triangles, shadows included', number(w.triangles)], ['Pictures a second', w.asleep ? 'none, nothing moves' : number(1 / w.pace)],
    ['Clip', him.posing ? 'none, held by strings' : him.mix.map(([k, v]) => `${clipOf(k).clip} ${Math.round(v * 100)} %`).join(', ')], ['Frame', him.posing ? '0' : `${Math.round(him.time * FPS)} of ${clipOf(him.playing).frames}`],
  ]
  if (String(list) === last) return
  last = String(list)
  $('#work').replaceChildren(...rows(list))
}

calm.addEventListener('change', () => {
  stage?.setStill(calm.matches)
  react(alive.checked)
})
const first = ask.get('bath')
if (first && EDITIONS.some((e) => e.id === first)) {
  edition = first as EditionId
  press('bath', edition)
  $('#remark-dress').textContent = editionOf(edition).note
}
dress(true)
lay()
// the page comes first: he is fetched when it has been painted
requestAnimationFrame(() => setTimeout(() => void begin(), 0))
