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

async function picture(url: string, gl: WebGLRenderer, signal?: AbortSignal): Promise<Texture> {
  const blob = await (await fetchAgain(url, signal)).blob()
  // shares and distances, not colours: nothing may convert them on the way
  const image = await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' })
  const t = new Texture(image)
  t.flipY = false
  t.colorSpace = NoColorSpace
  t.anisotropy = Math.min(8, gl.capabilities.getMaxAnisotropy())
  t.needsUpdate = true
  return t
}

export interface Parcel { gltf: GLTF; maps: Maps }
export async function load(base: string, gl: WebGLRenderer, small: boolean, signal?: AbortSignal): Promise<Parcel> {
  const s = small ? '_small' : ''
  const model = async () => {
    const data = await (await fetchAgain(`${base}miso.glb`, signal)).arrayBuffer()
    const loader = new GLTFLoader()
    loader.setMeshoptDecoder(MeshoptDecoder)
    return loader.parseAsync(data, base)
  }
  const [gltf, mark, tone, props] = await Promise.all([model(), ...['mark', 'tone', 'props'].map((n) => picture(`${base}${n}${s}.webp`, gl, signal))] as const)
  return { gltf, maps: { mark, tone, props } as Maps }
}
