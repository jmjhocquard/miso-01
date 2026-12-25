import { NoColorSpace, Texture, type WebGLRenderer } from 'three'
import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import type { Maps } from './coat'

/** Tries again twice, waiting longer each time. A file that does not exist is not asked for again. */
export async function fetchAgain(url: string, signal?: AbortSignal, waits = [600, 2000]): Promise<Response> {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch(url, { signal })
      if (r.ok) return r
      if (r.status < 500 && r.status !== 429) throw new Error(`${r.status} for ${url}`, { cause: 'gone' })
      if (i >= waits.length) throw new Error(`${r.status} for ${url}`, { cause: 'gone' })
    } catch (e) {
      if (signal?.aborted || (e as Error).cause === 'gone' || i >= waits.length) throw e
    }
    await new Promise((done) => setTimeout(done, waits[i]))
  }
}

/** Reads a file and says how much of it has come. */
async function read(url: string, signal?: AbortSignal, more?: (bytes: number) => void): Promise<Uint8Array<ArrayBuffer>> {
  const r = await fetchAgain(url, signal)
  if (!r.body || !more) return new Uint8Array(await r.arrayBuffer())
  const parts: Uint8Array[] = []
  let size = 0
  for (const from = r.body.getReader(); ; ) {
    const { done, value } = await from.read()
    if (done) break
    parts.push(value)
    more(value.length)
    size += value.length
  }
  const all = new Uint8Array(size)
  let at = 0
  for (const p of parts) {
    all.set(p, at)
    at += p.length
  }
  return all
}

async function picture(url: string, gl: WebGLRenderer, signal?: AbortSignal, more?: (bytes: number) => void): Promise<Texture> {
  const blob = new Blob([await read(url, signal, more)], { type: 'image/webp' })
  // shares and distances, not colours: nothing may convert them on the way
  const image = await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' })
  const t = new Texture(image)
  t.flipY = false
  t.colorSpace = NoColorSpace
  t.anisotropy = Math.min(8, gl.capabilities.getMaxAnisotropy())
  t.needsUpdate = true
  return t
}

export interface Parcel { gltf: GLTF; maps: Maps; bytes: number }
/** Everything he is made of. more: bytes that have come so far. */
export async function load(base: string, gl: WebGLRenderer, small: boolean, signal?: AbortSignal, more?: (bytes: number) => void): Promise<Parcel> {
  let come = 0
  const count = (n: number) => more?.((come += n))
  let bytes = 0
  const s = small ? '_small' : ''
  const model = async () => {
    const data = (await read(`${base}miso.glb`, signal, count)).buffer
    bytes = data.byteLength
    const loader = new GLTFLoader()
    loader.setMeshoptDecoder(MeshoptDecoder)
    return loader.parseAsync(data, base)
  }
  const [gltf, mark, tone, props] = await Promise.all([model(), ...['mark', 'tone', 'props'].map((n) => picture(`${base}${n}${s}.webp`, gl, signal, count))] as const)
  return { gltf, bytes, maps: { mark, tone, props } as Maps }
}
