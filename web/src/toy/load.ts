import { NoColorSpace, SRGBColorSpace, Texture, RepeatWrapping, type Mesh, type WebGLRenderer } from 'three'
import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'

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
export async function read(url: string, signal?: AbortSignal, more?: (bytes: number) => void): Promise<Uint8Array<ArrayBuffer>> {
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
export interface Coat { base: Texture; orm: Texture; nrm: Texture }
async function picture(url: string, colour: boolean, gl: WebGLRenderer, signal?: AbortSignal, more?: (n: number) => void) {
  const blob = new Blob([await read(url, signal, more)], { type: 'image/webp' })
  const t = new Texture(await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }))
  t.flipY = false
  t.colorSpace = colour ? SRGBColorSpace : NoColorSpace
  t.wrapS = RepeatWrapping
  t.anisotropy = Math.min(8, gl.capabilities.getMaxAnisotropy())
  t.needsUpdate = true
  return t
}
export async function coat(stem: string, small: boolean, gl: WebGLRenderer, signal?: AbortSignal, more?: (n: number) => void): Promise<Coat> {
  const [base, orm, nrm] = await Promise.all(['base', 'orm', 'nrm'].map((k) => picture(`${stem}_${k}${small ? '_s' : ''}.webp`, k === 'base', gl, signal, more)))
  return { base, orm, nrm }
}
export async function model(url: string, signal?: AbortSignal, more?: (n: number) => void): Promise<GLTF> {
  const loader = new GLTFLoader()
  loader.setMeshoptDecoder(MeshoptDecoder)
  return loader.parseAsync((await read(url, signal, more)).buffer, '')
}
export interface Ware { mesh: Mesh; coat: Coat }
/** One bowl: its shape, with the relief pressed into it, and its glaze. */
export async function bowl(base: string, id: string, small: boolean, gl: WebGLRenderer, signal?: AbortSignal, more?: (n: number) => void): Promise<Ware> {
  const [gltf, c] = await Promise.all([model(`${base}bowls/${id}.glb`, signal, more), coat(`${base}bowls/${id}`, small, gl, signal, more)])
  let mesh: Mesh | undefined
  gltf.scene.updateMatrixWorld(true)
  gltf.scene.traverse((o) => { if ((o as Mesh).isMesh) mesh = o as Mesh })
  if (!mesh) throw new Error(`No bowl in ${id}`)
  return { mesh, coat: c }
}
