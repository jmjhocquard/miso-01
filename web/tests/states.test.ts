import { describe, expect, test } from 'vitest'
import { CLIPS } from '../src/data/clips'
import table from '../src/data/soup.json'
import { Behaviour, FRIGHT, MODE_OF } from '../src/stage/states'

const rested = () => {
  const b = new Behaviour()
  b.ready()
  return b
}
describe('what he does next', () => {
  test('nothing starts before he is loaded', () => expect(new Behaviour().ask('hop', 'visitor', 0, false)).toEqual({ do: 'nothing' }))
  test('a wish starts at rest and he goes back to rest', () => {
    const b = rested()
    expect(b.ask('hop', 'visitor', 3, false)).toEqual({ do: 'play', clip: 'hop' })
    expect(b.mode).toBe('displacement')
    expect(b.free()).toEqual({ do: 'play', clip: 'soak' })
    expect(b.mode).toBe('rest')
  })
  test('away from his place he goes home first and keeps the wish', () => {
    const b = rested()
    b.ask('make-room', 'visitor', 0, false)
    expect(b.ask('serve', 'visitor', 2, true)).toEqual({ do: 'home' })
    expect(b.mode).toBe('return')
    expect(b.ask('greet', 'visitor', 0.1, true)).toEqual({ do: 'wait' })
    expect(b.free()).toEqual({ do: 'play', clip: 'greet' })
  })
  test('a fright is not interrupted, and not restarted', () => {
    const b = rested()
    b.ask('startle', 'visitor', 0, false)
    expect(b.ask('startle', 'visitor', FRIGHT / 2, false)).toEqual({ do: 'nothing' })
    expect(b.ask('serve', 'visitor', FRIGHT / 2, false)).toEqual({ do: 'wait' })
    expect(b.ask('serve', 'visitor', FRIGHT * 2, false)).toEqual({ do: 'play', clip: 'serve' })
  })
  test('the page waits for the end of a fright, a visitor does not', () => {
    const b = rested()
    b.ask('startle', 'visitor', 0, false)
    expect(b.ask('serve', 'story', FRIGHT * 2, false)).toEqual({ do: 'wait' })
    expect(b.free()).toEqual({ do: 'play', clip: 'serve' })
  })
  test('whims come only while he soaks', () => {
    const b = rested()
    expect(b.ask('rock', 'whim', 9, false)).toEqual({ do: 'play', clip: 'rock' })
    expect(b.ask('dip', 'whim', 9, false)).toEqual({ do: 'nothing' })
  })
  test('no clip starts on top of itself, but a visitor gets it once more', () => {
    for (const c of CLIPS.filter((x) => x.id !== 'soak')) {
      const b = rested()
      b.ask(c.id, 'visitor', 0, false)
      expect(b.ask(c.id, 'story', 1, false), c.id).toEqual({ do: 'nothing' })
      for (let i = 0; i < 5; i++) expect(b.ask(c.id, 'visitor', 1, true), c.id).toEqual({ do: 'wait' })
      expect(b.free()).toEqual({ do: 'play', clip: c.id })
      expect(b.free()).toEqual({ do: 'play', clip: 'soak' })
    }
    expect(rested().ask('soak', 'visitor', 5, false)).toEqual({ do: 'nothing' })
  })
  test('from every clip there is a way back to every other', () => {
    for (const a of CLIPS) for (const c of CLIPS) for (const away of [false, true]) {
      const b = rested()
      b.put(a.id)
      let r = b.ask(c.id, 'visitor', 5, away)
      for (let i = 0; i < 4 && (r.do === 'wait' || r.do === 'home'); i++) r = b.free()
      if (a.id === c.id && a.id === 'soak') continue
      expect(r).toEqual({ do: 'play', clip: c.id })
    }
  })
})
test('every clip has a mode and the length of the film', () => {
  const film = table as unknown as Record<string, { frames: number }>
  for (const c of CLIPS) {
    expect(MODE_OF[c.id]).toBeDefined()
    expect(film[c.clip].frames).toBe(c.frames)
  }
  expect(Object.keys(film)).toHaveLength(CLIPS.length)
})
