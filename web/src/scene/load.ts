import { LinearFilter, LinearMipmapLinearFilter, LoadingManager, NoColorSpace, TextureLoader, type Texture } from 'three'
import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import type { Quality } from '../logic/quality'
import type { Prints } from './toy'

const base = import.meta.env.BASE_URL
const PRINTS = ['head', 'body', 'heel', 'eye', 'lash', 'bean', 'pod'] as const

export function distanceMap(loader: TextureLoader, name: string): Promise<Texture> {
  return loader.loadAsync(`${base}prints/${name}.webp`).then((t) => {
    t.flipY = false // glTF texture coordinates start at the top
    t.colorSpace = NoColorSpace
    t.minFilter = LinearMipmapLinearFilter
    t.magFilter = LinearFilter
    t.anisotropy = 8
    return t
  })
}

export async function loadCarton(): Promise<{ gltf: GLTF; a: Texture; b: Texture; lid: Texture }> {
  const textures = new TextureLoader()
  const [gltf, a, b, lid] = await Promise.all([
    new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(`${base}models/carton.glb`), ...['sleevea', 'sleeveb', 'lid'].map((n) => distanceMap(textures, n)),
  ] as [Promise<GLTF>, Promise<Texture>, Promise<Texture>, Promise<Texture>])
  return { gltf, a, b, lid }
}

export async function loadToy(quality: Quality, onProgress: (share: number) => void): Promise<{ gltf: GLTF; prints: Prints }> {
  const manager = new LoadingManager()
  manager.onProgress = (_, done, total) => onProgress(done / Math.max(total, PRINTS.length + 1))
  const textures = new TextureLoader(manager)
  const models = new GLTFLoader(manager).setMeshoptDecoder(MeshoptDecoder)
  const [gltf, ...maps] = await Promise.all([models.loadAsync(`${base}models/miso-${quality}.glb`), ...PRINTS.map((p) => distanceMap(textures, `${quality}/${p}`))])
  return { gltf, prints: Object.fromEntries(PRINTS.map((p, i) => [p, maps[i]])) as Prints }
}
