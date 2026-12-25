import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { expect, test } from 'vitest'
import { CLIPS, FPS } from '../src/data/clips'
import box from '../src/data/box.json'
import { EDITIONS } from '../src/data/editions'
import facts from '../src/data/facts.json'
import { LIGHTS } from '../src/stage/room'
import { FINISHES } from '../src/stage/coat'
import { typeOn } from '../src/data/studio'

/** The numbers on the pages come from the files that are delivered. */
const glb = readFileSync('public/miso/miso.glb')
const head = JSON.parse(glb.subarray(20, 20 + glb.readUInt32LE(12)).toString())
test('the pages tell the truth about the model', () => {
  expect(facts.files.model).toBe(glb.length)
  expect(facts.meshes).toBe(head.meshes.length)
  expect(facts.materials).toBe(head.materials.length)
  expect(facts.joints).toBe(Math.max(...head.skins.map((s: { joints: number[] }) => s.joints.length)))
  expect(facts.files.strings).toBe(statSync('public/miso/strings.json').size)
  const prims = head.meshes.flatMap((m: { primitives: { attributes: { POSITION: number }; indices: number }[] }) => m.primitives) as { attributes: { POSITION: number }; indices: number }[]
  expect(facts.triangles).toBe(prims.reduce((n, p) => n + head.accessors[p.indices].count / 3, 0))
  expect(facts.vertices).toBe(prims.reduce((n, p) => n + head.accessors[p.attributes.POSITION].count, 0))
  const size = (s: string) => ['mark', 'tone', 'props'].reduce((n, m) => n + statSync(`public/miso/${m}${s}.webp`).size, 0)
  expect([facts.files.maps, facts.files.small]).toEqual([size(''), size('_small')])
  const acts = readdirSync('public/miso/act').map((f) => statSync(`public/miso/act/${f}`).size)
  expect(facts.acts).toEqual([Math.min(...acts), Math.max(...acts)])
  expect(head.meshes.flatMap((m: { primitives: { targets?: unknown[] }[] }) => m.primitives.flatMap((p) => p.targets ?? []))).toEqual([])
})
test('every movement of the page is in the model, and none is missing', () => {
  expect(CLIPS.map((c) => c.clip).sort()).toEqual(head.animations.map((a: { name: string }) => a.name).sort())
  expect(CLIPS.reduce((a, c) => a + c.frames, 0) / FPS).toBeCloseTo(facts.seconds, 1)
})
test('every clip is as long in the model as on the page, and has its picture and its film', () => {
  for (const c of CLIPS) {
    const a = head.animations.find((x: { name: string }) => x.name === c.clip)
    expect(Math.max(...a.samplers.map((s: { input: number }) => head.accessors[s.input].max[0])), c.clip).toBeCloseTo(c.frames / FPS, 2)
    for (const f of [`act/${c.id}.avif`, `still/act-${c.id}.avif`, `still/act-${c.id}.webp`]) expect(existsSync(`public/miso/${f}`), f).toBe(true)
  }
})
test('every string of the pose lab pulls bones that are in the model', () => {
  const sheet = JSON.parse(readFileSync('public/miso/strings.json', 'utf8'))
  const names = new Set(head.nodes.map((n: { name: string }) => n.name))
  expect(sheet.strings.length).toBe(facts.strings)
  expect(sheet.bones.filter((b: string) => !names.has(b))).toEqual([])
})
test('he fits into his box on every side', () => {
  for (const k of ['left', 'above'] as const) expect(box[k]).toBeGreaterThan(0.5)
})
test('the choices have names of their own, and words can be read on every ground', () => {
  for (const list of [EDITIONS, FINISHES, LIGHTS] as { id: string; name: string }[][]) {
    expect(new Set(list.map((x) => x.id)).size).toBe(list.length)
    expect(new Set(list.map((x) => x.name)).size).toBe(list.length)
  }
  const bright = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)).reduce((a, c, i) => a + c * [0.2126, 0.7152, 0.0722][i], 0)
  for (const e of EDITIONS) {
    const [a, b] = [bright(e.ground), bright(e.type)].sort((x, y) => y - x)
    expect((a + 0.05) / (b + 0.05), e.id).toBeGreaterThan(4.5)
  }
  expect(typeOn('#ffffff')).toBe('#20140F')
  expect(typeOn('#000000')).toBe('#EFE6D2')
})
