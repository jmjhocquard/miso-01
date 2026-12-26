import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { expect, test } from 'vitest'
import { BOWLS } from '../src/data/editions'
import { TAKE } from '../src/data/take'
import { MOVES } from '../src/toy/moves'
import { file } from './disk'

const here = (p: string) => new URL(`../${p}`, import.meta.url)
const header = (path: string) => { const b = file(path); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()) as { meshes: { primitives: { indices: number }[] }[]; accessors: { count: number }[]; skins?: { joints: number[] }[] } }
const triangles = (g: ReturnType<typeof header>) => g.meshes.flatMap((m) => m.primitives).reduce((n, p) => n + g.accessors[p.indices].count / 3, 0)
const library = MOVES.filter((m) => m.cat !== 'link')

test('the numbers in the texts are the numbers of the files', () => {
  const miso = header('public/toy/miso.glb')
  const bowl = header('public/toy/bowls/ripple.glb')
  const said = TAKE[0].inside.join(' ')
  expect(said).toContain(`${triangles(miso).toLocaleString('en')} triangles for him, ${triangles(bowl).toLocaleString('en')} for the bowl`)
  expect(said).toContain(`${miso.skins![0].joints.length} joints, ${MOVES.length} animations`)
  expect(library.length).toBe(68)
  expect(readFileSync(here('src/pages/index.astro'), 'utf8')).toContain('Sixty-eight things')
  expect(BOWLS.length).toBe(8)
})
test('every move has its file, its picture, its strip, and a line of its own', () => {
  for (const m of MOVES) expect(existsSync(here(`public/toy/moves/${m.name}.bin`)), m.name).toBe(true)
  for (const m of library) for (const s of ['', '_s']) expect(existsSync(here(`public/moves/${m.name}${s}.webp`)), m.name + s).toBe(true)
  expect(new Set(library.map((m) => m.line)).size).toBe(library.length)
  expect(readdirSync(here('public/toy/moves')).length).toBe(MOVES.length)
})
test('every bowl has its model, two sizes of pictures and a photograph', () => {
  for (const { id } of BOWLS) {
    expect(existsSync(here(`public/toy/bowls/${id}.glb`)), id).toBe(true)
    expect(existsSync(here(`public/cups/${id}.webp`)), id).toBe(true)
    for (const k of ['base', 'orm', 'nrm']) for (const s of ['', '_s']) expect(existsSync(here(`public/toy/bowls/${id}_${k}${s}.webp`)), id + k + s).toBe(true)
  }
})
test('sizes and checksums of the downloads are the ones of the files', ({ skip }) => {
  for (const t of TAKE) { expect(t.sha256, t.id).toMatch(/^[0-9a-f]{64}$/); expect(t.size).toMatch(/^[\d.]+ [MK]B$/) }
  const out = here('../scripts/release/out/')
  if (!existsSync(out)) skip()
  for (const t of TAKE) expect(createHash('sha256').update(readFileSync(new URL(t.id, out))).digest('hex'), t.id).toBe(t.sha256)
})
