import { JOINTS, POSES } from '../data/studio'
import type { Stage } from '../stage/stage'
import type { JointId, StringData, Values } from '../stage/strings'

const $ = <T extends Element>(q: string) => document.querySelector<T>(q)!
const CM = 18.1
const SHELF = 'miso.poses'
/** Where the dot of a joint sits on him: a bone, and a place beside it in the space of the figure. */
const DOT: Record<JointId, string> = { body: 'DEF_bulb', stalk: 'DEF_stalk_5', ladle: 'DEF_ladle', hand_L: 'DEF_hand_L', hand_R: 'DEF_hand_R', eyes: 'DEF_eye_L', mouth: 'DEF_lip_lo', bowl: 'DEF_bowl' }

/** Beside the bone, where it does not cover what it moves: under the mouth, on the forehead, on the wall of the bowl. */
const BESIDE: Partial<Record<JointId, [number, number, number]>> = { bowl: [0, 0.13, 0.27], body: [-0.05, 0.4, 0.12], mouth: [0, -0.045, 0.02] }

interface Row { data: StringData; input: HTMLInputElement; out: HTMLOutputElement; back: HTMLButtonElement }

/** Poses him by the strings of his rig, with sliders, with dots on him, and with poses that were kept. */
export class PoseLab {
  private sheet: StringData[] = []
  private rows = new Map<string, Row>()
  private joint: JointId = 'body'
  private dots: { id: JointId; el: HTMLButtonElement }[]
  private at = { x: 0, y: 0 }
  private kept: { name: string; values: Values }[] = read()

  constructor(private stage: Stage, private say: (words: string) => void) {
    this.dots = [...document.querySelectorAll<HTMLButtonElement>('[data-handle]')].map((el) => ({ el, id: el.dataset.handle as JointId }))
    for (const d of this.dots) this.grip(d.id, d.el)
    document.querySelectorAll<HTMLInputElement>('input[name=joint]').forEach((r) => r.addEventListener('change', () => this.choose(r.value as JointId)))
    document.querySelectorAll<HTMLElement>('[data-pose]').forEach((b) => b.addEventListener('click', () => {
      this.strike(POSES.find((p) => p.id === b.dataset.pose)!.values)
      this.mark(b)
    }))
    $('#loosen').addEventListener('click', () => {
      this.strike({})
      this.mark($('[data-pose=ease]'))
      this.say('Every string is loose.')
    })
    $('#keep').addEventListener('click', () => this.keep())
    $('#late button').addEventListener('click', () => void this.open())
    this.shelf()
  }
  /** Is the lab in front? The strings may still be on their way then. */
  private wanted = false
  async open() {
    this.wanted = true
    const late = $<HTMLElement>('#late')
    if (!this.held) {
      late.hidden = true
      try {
        this.sheet = (await this.stage.strings()).strings
        if (!this.wanted) return
        await this.stage.hold()
      } catch {
        late.hidden = !this.wanted
        return
      }
      this.mark($('[data-pose=ease]'))
    }
    if (!this.wanted) return
    $('#strung').removeAttribute('inert')
    $<HTMLElement>('#handles').hidden = false
    document.documentElement.classList.add('posing')
    this.choose(this.joint)
  }
  /** Another tab is in front. He keeps the pose. */
  rest() {
    this.wanted = false
    $<HTMLElement>('#handles').hidden = true
    document.documentElement.classList.remove('posing')
  }
  /** Lets go of him. Returns true if he was held. */
  close() {
    const was = this.held
    this.rest()
    $('#strung').setAttribute('inert', '')
    return was
  }
  private get held() {
    return !!this.stage.him?.posing
  }
  private get values(): Values {
    return this.stage.him!.puppet!.goal
  }
  private choose(id: JointId) {
    this.joint = id
    $<HTMLInputElement>(`input[name=joint][value=${id}]`).checked = true
    $('#remark-pose').textContent = JOINTS.find((j) => j.id === id)!.note
    for (const d of this.dots) d.el.setAttribute('aria-pressed', String(d.id === id))
    if (!this.stage.him?.puppet) return
    this.rows.clear()
    $('#strings').replaceChildren(...this.sheet.filter((q) => q.joint === id).map((q) => this.row(q)))
    this.read()
  }
  private row(data: StringData) {
    const box = document.createElement('div')
    box.className = 'string'
    const input = Object.assign(document.createElement('input'), { type: 'range', id: `string-${data.id}`, min: String(data.lo), max: String(data.hi), step: String((data.hi - data.lo) / 200) })
    const name = Object.assign(document.createElement('label'), { textContent: data.name, htmlFor: input.id })
    const out = document.createElement('output')
    out.setAttribute('aria-live', 'off') // the slider says its value itself
    out.htmlFor.add(input.id)
    const back = Object.assign(document.createElement('button'), { type: 'button', textContent: '↺' })
    back.setAttribute('aria-label', `${data.name}: back to rest`)
    input.addEventListener('input', () => this.pull(data.id, +input.value))
    back.addEventListener('click', () => {
      this.pull(data.id, data.home)
      input.focus()
    })
    input.style.setProperty('--home', String((data.home - data.lo) / (data.hi - data.lo)))
    box.append(name, out, input, back)
    this.rows.set(data.id, { data, input, out, back })
    return box
  }
  private pull(id: string, value: number) {
    this.stage.pull(id, value)
    this.mark(null)
    this.read()
  }
  private strike(values: Values) {
    this.stage.strike(values)
    this.read()
  }
  /** The sliders tell where the strings really are, also those that had to give way. */
  private read() {
    const now = this.values
    for (const [id, r] of this.rows) {
      const { data: q } = r
      const v = now[id]
      r.input.value = String(v)
      // a hand waves only when it is up
      const low = id.startsWith('wave') && now[`lift_${id.slice(-1)}`] < 0.5
      const part = q.lo < 0 && q.home === 0 ? (v < 0 ? -v / q.lo : v / q.hi) : v
      const words = low ? 'hand up first' : q.unit === 'deg' ? `${Math.round(v)}°` : q.unit === 'cm' ? `${(v * CM).toFixed(1)} cm` : `${Math.round((q.id.startsWith('look') ? v / q.hi : part) * 100)} %`
      if (r.out.textContent !== words) {
        r.out.textContent = words
        r.input.setAttribute('aria-valuetext', words)
      }
      r.back.disabled = Math.abs(v - q.home) < 1e-4
      r.input.disabled = low
    }
  }
  private mark(b: HTMLElement | null) {
    document.querySelectorAll('#panel-pose .words button').forEach((x) => (x === b ? x.setAttribute('aria-current', 'true') : x.removeAttribute('aria-current')))
  }

  /** Dots on him: a tap chooses the joint, a drag pulls its two main strings. */
  private grip(id: JointId, el: HTMLButtonElement) {
    const j = JOINTS.find((x) => x.id === id)!
    let from: { x: number; y: number } | null = null
    const strings = (dx: number, dy: number) => {
      const behind = Math.cos((this.stage.rig.now.turn * Math.PI) / 180) < 0 ? -1 : 1
      for (const [s, d] of [[j.across, dx * behind], [j.up, dy]] as const) {
        const q = s && this.sheet.find((x) => x.id === s[0])
        if (q && d) this.stage.pull(q.id, this.values[q.id] + d * s[1] * (q.hi - q.lo))
      }
      this.mark(null)
      this.read()
    }
    el.addEventListener('pointerdown', (e) => {
      el.setPointerCapture(e.pointerId)
      from = { x: e.clientX, y: e.clientY }
      this.choose(id)
    })
    el.addEventListener('pointermove', (e) => {
      if (!from) return
      strings((e.clientX - from.x) / 260, (from.y - e.clientY) / 220)
      from = { x: e.clientX, y: e.clientY }
    })
    for (const t of ['pointerup', 'pointercancel'] as const) el.addEventListener(t, () => (from = null))
    el.addEventListener('click', () => this.choose(id))
    el.addEventListener('keydown', (e) => {
      const m = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key]
      if (!m) return
      e.preventDefault()
      e.stopPropagation()
      this.choose(id)
      strings(m[0] * 0.05, m[1] * 0.05)
    })
  }
  /** After every picture: the dots stay on him. */
  follow() {
    if (!document.documentElement.classList.contains('posing')) return
    for (const d of this.dots) {
      if (!this.stage.place(DOT[d.id], this.at, BESIDE[d.id])) continue
      d.el.style.transform = `translate(${this.at.x.toFixed(1)}px, ${this.at.y.toFixed(1)}px)`
    }
  }

  private keep() {
    const now = Object.fromEntries(Object.entries(this.values).filter(([k, v]) => Math.abs(v - this.stage.him!.puppet!.by.get(k)!.home) > 1e-4).map(([k, v]) => [k, +v.toFixed(4)]))
    const free = (n: number): number => (this.kept.some((p) => p.name === `Pose ${n}`) ? free(n + 1) : n)
    this.kept.push({ name: `Pose ${free(1)}`, values: now })
    if (this.kept.length > 12) this.kept.shift()
    if (!write(this.kept)) this.say('This browser does not keep things. The pose lasts until you leave.')
    else this.say(`Kept as ${this.kept.at(-1)!.name}.`)
    this.shelf()
  }
  private shelf() {
    $<HTMLElement>('#kept').hidden = !this.kept.length
    $('#kept-list').replaceChildren(...this.kept.map((p) => {
      const li = document.createElement('li')
      const b = Object.assign(document.createElement('button'), { type: 'button', textContent: p.name })
      b.addEventListener('click', () => {
        this.strike(p.values)
        this.mark(b)
      })
      const x = Object.assign(document.createElement('button'), { type: 'button', textContent: '×', className: 'drop' })
      x.setAttribute('aria-label', `Forget ${p.name}`)
      x.addEventListener('click', () => {
        this.kept = this.kept.filter((q) => q !== p)
        write(this.kept)
        this.shelf()
        $<HTMLElement>('#keep').focus()
      })
      li.append(b, x)
      return li
    }))
  }
}
function read(): { name: string; values: Values }[] {
  try {
    const all: unknown = JSON.parse(localStorage.getItem(SHELF) ?? '[]')
    if (!Array.isArray(all)) return []
    return all.filter((p) => typeof p?.name === 'string' && p.values && Object.values(p.values).every((v) => Number.isFinite(v))).slice(0, 12)
  } catch {
    return []
  }
}
function write(all: unknown) {
  try {
    localStorage.setItem(SHELF, JSON.stringify(all))
    return true
  } catch {
    return false
  }
}
