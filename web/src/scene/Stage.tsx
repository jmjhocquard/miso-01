import { useEffect, useMemo, useRef, useState, type RefObject } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Mesh, NeutralToneMapping, PerspectiveCamera, SkinnedMesh, Vector3, VSMShadowMap, type Material, type Object3D, type Texture } from 'three'
import { type Act, type Edition, type Part } from '../content'
import { fitDistance, Orbit, type View } from '../logic/orbit'
import type { Quality } from '../logic/quality'
import { Carton } from './carton'
import { loadCarton, loadToy } from './load'
import { Studio } from './studio'
import { Toy } from './toy'
import { makeShared } from './vinyl'

export interface StageProps {
  quality: Quality
  edition: Edition
  act: Act
  /** Changes when the same act is asked for again. */
  take: number
  face: string
  light: string
  part: Part | null
  view: View
  /** Share of the width (or height) kept free for controls: moves the toy out of their way. */
  inset: { left: number; right: number; bottom: number }
  /** Columns of controls that the floor shadow must leave readable: [share of the width, plus pixels]. */
  labels: { left: [number, number]; right: [number, number] }
  paused: boolean
  reduced: boolean
  box: boolean
  boxOpen: boolean
  orbit: Orbit
  /** Filled in by the stage: asks for a new picture, points the eyes. */
  wake: RefObject<() => void>
  look: RefObject<(x: number, y: number) => void>
  onProgress: (share: number) => void
  onReady: () => void
  onBeatEnd: () => void
  /** The graphics card dropped the picture; the stage must be mounted again. */
  onLost: () => void
  onError: (e: unknown) => void
}

const FOV = 20

export default function Stage(p: StageProps) {
  const mobile = p.quality === 'mobile'
  return (
    <Canvas
      frameloop="demand"
      dpr={mobile ? [1, 1.75] : [1, 2]}
      camera={{ fov: FOV, near: 0.05, far: 80 }}
      shadows={{ enabled: true, type: VSMShadowMap }}
      gl={{ antialias: true, alpha: false, powerPreference: 'high-performance', toneMapping: NeutralToneMapping }}
      onCreated={({ gl }) => gl.domElement.setAttribute('aria-hidden', 'true')}
    >
      <Show {...p} />
    </Canvas>
  )
}

function Show(p: StageProps) {
  const { gl, scene, camera, size, invalidate } = useThree()
  const upright = p.inset.bottom > 0
  const [toy, setToy] = useState<Toy | null>(null)
  const studio = useRef<Studio | null>(null)
  const shared = useMemo(makeShared, [])
  const latest = useRef(p)
  latest.current = p

  useEffect(() => {
    let gone = false
    loadToy(p.quality, p.onProgress).then(
      ({ gltf, prints }) => {
        if (gone) return
        const t = new Toy(gltf, prints, latest.current.edition, shared)
        gl.transmissionResolutionScale = p.quality === 'desktop' ? 1 : 0.7 // the scene behind the resin, drawn a second time
        const s = new Studio(gl, scene, t.colours, shared, p.quality === 'desktop' ? 1024 : 512)
        s.set(latest.current.light, true)
        studio.current = s
        t.onEnd = () => latest.current.onBeatEnd()
        t.play(latest.current.act, true)
        t.wear(latest.current.face, true)
        if (import.meta.env.DEV || new URLSearchParams(location.search).has('debug')) Object.assign(window, { miso: { toy: t, studio: s, gl, scene, camera } })
        setToy(t)
      },
      (e) => !gone && p.onError(e),
    )
    // a lost graphics context takes the baked light with it, so the stage is built again
    const canvas = gl.domElement
    const lost = () => latest.current.onLost()
    canvas.addEventListener('webglcontextlost', lost)
    return () => {
      gone = true
      canvas.removeEventListener('webglcontextlost', lost)
      studio.current?.dispose()
      free(scene)
    }
    // the stage is built once
    // eslint-disable-next-line
  }, [])

  useEffect(() => {
    if (!toy) return
    toy.play(p.act, p.reduced && p.act.kind === 'pose')
    invalidate()
  }, [toy, p.act, p.take, p.reduced, invalidate])
  useEffect(() => {
    toy?.wear(p.face, p.reduced)
    invalidate()
  }, [toy, p.face, p.reduced, invalidate])
  useEffect(() => {
    toy?.paint(p.edition, p.reduced)
    invalidate()
  }, [toy, p.edition, p.reduced, invalidate])
  useEffect(() => {
    studio.current?.set(p.light, p.reduced)
    invalidate()
  }, [toy, p.light, p.reduced, invalidate])
  useEffect(() => {
    toy?.pause(p.paused)
    invalidate()
  }, [toy, p.paused, p.act, p.take, invalidate])
  useEffect(() => {
    p.orbit.fly(p.view, p.reduced)
    invalidate()
  }, [p.orbit, p.view, p.reduced, invalidate])
  useEffect(() => invalidate(), [size, p.inset.left, p.inset.right, p.inset.bottom, p.labels, invalidate])
  useEffect(() => {
    p.wake.current = () => invalidate()
    p.look.current = (x, y) => {
      toy?.look(x, y)
      invalidate()
    }
  }, [toy, p.wake, p.look, invalidate])

  // the carton is fetched when somebody wants to see it
  const carton = useRef<Carton | null>(null)
  const asked = useRef(false)
  useEffect(() => {
    if (!toy) return
    if (p.box && !asked.current) {
      asked.current = true
      loadCarton().then((files) => {
        carton.current = new Carton(files, toy.colours, shared, studio.current!.box)
        scene.add(carton.current.group)
        invalidate()
      }, (e) => {
        asked.current = false
        console.error(e)
      })
    }
    invalidate()
  }, [toy, p.box, p.boxOpen, shared, scene, invalidate])

  // the framing shifts smoothly when the controls change size
  const inset = useRef({ ...p.inset })
  const follow = useMemo(() => new Vector3(), [])
  const target = useMemo(() => new Vector3(), [])
  const ready = useRef(false)

  useFrame((_, delta) => {
    if (!toy || !(camera instanceof PerspectiveCamera)) return
    const dt = Math.min(delta, 0.05)
    const now = latest.current
    let moving = toy.update(now.paused ? 0 : dt)
    const share = ([part, px]: [number, number]) => part + px / size.width
    studio.current!.clear(share(now.labels.left), share(now.labels.right), gl.domElement.width)
    if (now.paused && moving) moving = false
    moving = studio.current!.update(dt) || moving
    moving = now.orbit.step(dt) || moving
    const box = carton.current
    if (box) {
      box.goalShown = now.box ? 1 : 0
      box.goalLifted = now.boxOpen ? 1 : 0
      moving = box.update(dt, now.reduced) || moving
    }

    const k = now.reduced ? 1 : 1 - Math.exp(-dt * 6)
    for (const e of ['left', 'right', 'bottom'] as const) {
      const d = now.inset[e] - inset.current[e]
      inset.current[e] += d * k
      if (Math.abs(d) > 0.001) moving = true
    }
    if (now.part) toy.shift(now.part.bone, now.part.view.x, now.part.view.y, now.part.view.z, target)
    else target.set(0, 0, 0)
    if (follow.distanceTo(target) > 0.0005) {
      follow.lerp(target, k)
      moving = true
    }

    const { width, height } = size
    const free = (width * (1 - inset.current.left - inset.current.right)) / (height * (1 - inset.current.bottom))
    const o = now.orbit
    o.position(camera.position)
    const real = fitDistance(o.now.distance, free, now.box ? (upright && now.boxOpen ? 2.3 : 1.6) : now.part?.id === 'soles' ? 1.65 : 1) / (1 - inset.current.bottom * 0.75)
    tmp.set(o.now.x, o.now.y, o.now.z)
    camera.position.sub(tmp).multiplyScalar(real / o.now.distance).add(tmp).add(follow)
    camera.position.y = Math.max(camera.position.y, now.part?.id === 'soles' ? -9 : 0.02)
    camera.lookAt(tmp.add(follow))
    camera.setViewOffset(width, height, ((inset.current.right - inset.current.left) * width) / 2, (inset.current.bottom * height) / 2, width, height)
    if (!ready.current) {
      ready.current = true
      gl.compile(scene, camera)
      requestAnimationFrame(() => requestAnimationFrame(now.onReady))
      moving = true
    }
    if (moving) invalidate()
  })
  return toy ? <primitive object={toy.group} /> : null
}
const tmp = new Vector3()

/** Gives every geometry, material and texture under a node back to the graphics card. */
function free(root: Object3D) {
  root.traverse((o) => {
    if (!(o instanceof Mesh)) return
    o.geometry.dispose()
    if (o instanceof SkinnedMesh) o.skeleton.dispose()
    for (const m of [o.material].flat() as Material[]) {
      m.dispose()
      for (const t of (m.userData.maps ?? []) as Texture[]) t.dispose()
    }
  })
}
