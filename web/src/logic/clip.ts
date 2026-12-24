import { AnimationClip, LinearInterpolant, QuaternionKeyframeTrack, QuaternionLinearInterpolant, type KeyframeTrack } from 'three'

/**
 * Cuts frames `from` to `to` out of a clip, both included, with a key on every frame.
 * three.js has AnimationUtils.subclip, but that one only keeps keys: a part that rests during the cut has none there and would lose its track.
 */
export function cutClip(clip: AnimationClip, name: string, from: number, to: number, fps: number): AnimationClip {
  const n = to - from + 1
  const times = Float32Array.from({ length: n }, (_, i) => i / fps)
  const tracks = clip.tracks.map((t) => {
    const size = t.getValueSize()
    const Read = t instanceof QuaternionKeyframeTrack ? QuaternionLinearInterpolant : LinearInterpolant
    const read = new Read(t.times, t.values, size, new Float32Array(size))
    const values = new Float32Array(n * size)
    for (let i = 0; i < n; i++) values.set(read.evaluate((from + i) / fps) as Float32Array, i * size)
    return new (t.constructor as new (name: string, times: Float32Array, values: Float32Array) => KeyframeTrack)(t.name, times, values)
  })
  return new AnimationClip(name, (n - 1) / fps, tracks)
}
