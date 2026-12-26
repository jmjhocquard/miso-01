import {
  BoxGeometry, CircleGeometry, Color, CylinderGeometry, DoubleSide, Group, Mesh, InstancedBufferAttribute, InstancedMesh, Matrix4, MeshPhysicalMaterial, MeshStandardMaterial, PlaneGeometry, Quaternion, ShaderMaterial, SphereGeometry, Vector3, DynamicDrawUsage,
  type Object3D,
} from 'three'
import { EDGE, LEVEL, type Pool } from './pool'
import type { Happening } from './moves'

/** Same pull as in the moves: 12 units per second, per second. All places here are in Blender axes, z up. */
const G = 12
const DROPS = 96
const BITS = 130
const MIST = 56
const BUBBLES = 26
const WET = 22
const SHEETS = 5
const up = new Vector3(0, 0, 1)
const m4 = new Matrix4()
const q = new Quaternion()
const s = new Vector3()
const zero = new Matrix4().makeScale(0, 0, 0)

interface Speck { p: Vector3; v: Vector3; size: number; t: number; life: number; on: boolean; spin: number; axis: Vector3; kind: number; tone: number }
const speck = (): Speck => ({ p: new Vector3(), v: new Vector3(), size: 0, t: 0, life: 0, on: false, spin: 0, axis: new Vector3(0, 0, 1), kind: 0, tone: 1 })
/** Same numbers every time, so that a moment looks the same whenever it is shown. */
class Dice {
  private a = 7
  roll(from = 0, to = 1) {
    this.a = (this.a * 1664525 + 1013904223) >>> 0
    return from + (this.a / 4294967296) * (to - from)
  }
}
class Kind {
  readonly all: Speck[]
  private at = 0
  constructor(readonly mesh: InstancedMesh, n: number) {
    this.all = Array.from({ length: n }, speck)
    mesh.frustumCulled = false
    mesh.instanceMatrix.setUsage(DynamicDrawUsage)
    for (let i = 0; i < n; i++) mesh.setMatrixAt(i, zero)
    mesh.visible = false
  }
  new(): Speck {
    const x = this.all[this.at++ % this.all.length]
    Object.assign(x, { on: true, t: 0, kind: 0, spin: 0, tone: 1 })
    return x
  }
  clear() {
    this.all.forEach((x) => (x.on = false))
    this.mesh.visible = false
  }
}
export interface Sources { ladle: Object3D; mouth: Object3D; hand_R: Object3D; eye_L: Object3D; eye_R: Object3D; miso: Object3D; bowl: Object3D; bean: Object3D }
const PAPERS = ['#d8442a', '#e7a53a', '#1d3767', '#7fa650', '#fbf3e2']

/** Everything that flies: drops, crumbs, steam, bubbles. */
export class Effects {
  /** Turned so that z is up, as in Blender. */
  readonly group = new Group()
  /** Steam that rises all the time, 0 to 1. */
  warmth = 0.5
  private dice = new Dice()
  private drops: Kind
  private bits: Kind
  private mist: Kind
  private bubbles: Kind
  private wet: Kind
  private sheets: { mesh: Mesh; t: number; life: number; u: Record<string, { value: number }> }[] = []
  private haze = 0
  private look: Float32Array
  private broth = new MeshPhysicalMaterial({ color: '#c98c3a', roughness: 0.08, clearcoat: 0.6, clearcoatRoughness: 0.04, ior: 1.34 })
  private wetness = new MeshPhysicalMaterial({ color: '#c98c3a', roughness: 0.1, transparent: true, opacity: 0.55, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 })
  private fog: ShaderMaterial
  private film: ShaderMaterial

  constructor(private pool: Pool, private from: Sources) {
    this.group.rotation.x = -Math.PI / 2
    this.drops = new Kind(new InstancedMesh(new SphereGeometry(1, 14, 10), this.broth, DROPS), DROPS)
    this.drops.mesh.castShadow = true
    this.bits = new Kind(new InstancedMesh(new BoxGeometry(1, 1, 1), new MeshStandardMaterial({ roughness: 0.7 }), BITS), BITS)
    this.wet = new Kind(new InstancedMesh(new CircleGeometry(1, 20), this.wetness, WET), WET)
    const quad = new PlaneGeometry(1, 1)
    this.look = new Float32Array(MIST * 4)
    quad.setAttribute('aLook', new InstancedBufferAttribute(this.look, 4).setUsage(DynamicDrawUsage))
    this.fog = new ShaderMaterial({
      transparent: true, depthWrite: false, toneMapped: false, uniforms: { uTint: { value: new Color('#fffaf0') }, uTime: { value: 0 } },
      vertexShader: /* glsl */ `attribute vec4 aLook; varying vec2 vUv; varying vec4 vLook;
        void main() { vUv = uv; vLook = aLook;
          vec4 c = modelViewMatrix * vec4( instanceMatrix[ 3 ].xyz, 1.0 ); float w = length( instanceMatrix[ 0 ].xyz ), a = aLook.y;
          vec2 k = mat2( cos( a ), sin( a ), - sin( a ), cos( a ) ) * position.xy * vec2( w, w * aLook.w );
          gl_Position = projectionMatrix * ( c + vec4( k, 0.0, 0.0 ) ); }`,
      fragmentShader: /* glsl */ `uniform vec3 uTint; uniform float uTime; varying vec2 vUv; varying vec4 vLook;
        float hash( vec2 p ) { p = fract( p * vec2( 123.34, 456.21 ) ); p += dot( p, p + 45.32 ); return fract( p.x * p.y ); }
        float field( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
          return mix( mix( hash( i ), hash( i + vec2( 1, 0 ) ), f.x ), mix( hash( i + vec2( 0, 1 ) ), hash( i + vec2( 1, 1 ) ), f.x ), f.y ); }
        void main() { vec2 d = vUv - 0.5; float r = length( d ) * 2.0;
          float n = field( vUv * 3.0 + vec2( vLook.z * 13.0, - uTime * 0.35 ) ) * 0.65 + field( vUv * 7.0 + vLook.z * 5.0 ) * 0.35;
          float a = smoothstep( 1.0, 0.15, r + ( n - 0.5 ) * 0.75 ) * vLook.x;
          gl_FragColor = vec4( uTint, a );
          #include <colorspace_fragment>
        }`,
    })
    this.mist = new Kind(new InstancedMesh(quad, this.fog, MIST), MIST)
    this.film = new ShaderMaterial({
      transparent: true, depthWrite: false, toneMapped: false,
      vertexShader: 'varying vec3 vN; varying vec3 vV; void main() { vec4 p = modelViewMatrix * instanceMatrix * vec4( position, 1.0 ); vV = normalize( - p.xyz ); vN = normalize( normalMatrix * normal ); gl_Position = projectionMatrix * p; }',
      fragmentShader: /* glsl */ `varying vec3 vN; varying vec3 vV; void main() { float e = 1.0 - abs( dot( vN, vV ) );
          vec3 band = 0.5 + 0.5 * cos( 6.283 * ( vec3( 0.0, 0.33, 0.67 ) + e * 1.7 + vN.y * 0.6 ) );
          vec2 h = vN.xy - vec2( - 0.42, 0.48 ), l = vN.xy - vec2( 0.45, - 0.5 );
          float spark = smoothstep( 0.17, 0.10, length( h ) ) + 0.5 * smoothstep( 0.10, 0.05, length( l ) );
          gl_FragColor = vec4( mix( band, vec3( 1.0 ), 0.45 + spark ), clamp( 0.07 + 0.62 * pow( e, 2.6 ) + spark, 0.0, 1.0 ) );
          #include <colorspace_fragment>
        }`,
    })
    this.bubbles = new Kind(new InstancedMesh(new SphereGeometry(1, 20, 14), this.film, BUBBLES), BUBBLES)
    const wall = new CylinderGeometry(1, 1, 1, 168, 10, true).rotateX(Math.PI / 2).translate(0, 0, 0.5)
    for (let i = 0; i < SHEETS; i++) {
      const u = { uAge: { value: 0 }, uWide: { value: 0.1 }, uHigh: { value: 0.1 }, uSeed: { value: 0 }, uX: { value: 0 }, uY: { value: 0 } }
      const m = new MeshPhysicalMaterial({ color: this.broth.color, roughness: 0.08, clearcoat: 0.6, clearcoatRoughness: 0.04, transparent: true, opacity: 0.94, side: DoubleSide })
      m.color = this.broth.color // one colour for all of it
      m.emissive = this.broth.color // light shines through so thin a wall
      m.emissiveIntensity = 0.32
      m.onBeforeCompile = (s) => {
        Object.assign(s.uniforms, u)
        s.vertexShader = s.vertexShader.replace('void main() {', /* glsl */ `uniform float uAge, uWide, uHigh, uSeed, uX, uY; varying float vUp;
          vec3 sheet( float a, float h ) {
            float finger = 0.55 + 0.27 * sin( a * 13.0 + uSeed + 1.1 * sin( a * 3.0 + uSeed ) ) + 0.18 * sin( a * 5.0 - uSeed * 2.0 );
            float rise = sin( min( 1.0, uAge * 1.05 ) * 3.1416 ) * uHigh * ( 0.30 + 0.95 * finger );
            float r = uWide * ( 0.8 + 0.5 * uAge ) + h * h * rise * 0.55;
            vec3 p = vec3( uX + cos( a ) * r, uY + sin( a ) * r, h * rise ); float l = length( p.xy );
            p.xy *= min( 1.0, ( ${(EDGE - 0.006).toFixed(3)} + max( 0.0, p.z - 0.10 ) * 1.4 ) / l );   // up along the wall, over the lip only above it
            return p + vec3( 0.0, 0.0, ${(LEVEL - 0.003).toFixed(3)} );
          }
          void main() {`)
          .replace('#include <beginnormal_vertex>', /* glsl */ `float a0 = atan( position.y, position.x ), h0 = position.z;
            vec3 here = sheet( a0, h0 ), objectNormal = normalize( cross( sheet( a0 + 0.03, h0 ) - here, sheet( a0, h0 + 0.06 ) - here ) + vec3( 1e-6 ) );`)
          .replace('#include <begin_vertex>', 'vec3 transformed = here; vUp = h0;')
        s.fragmentShader = s.fragmentShader.replace('void main() {', 'uniform float uAge; varying float vUp; void main() {')
          .replace('#include <opaque_fragment>', 'diffuseColor.a *= smoothstep( 1.0, 0.72, uAge ) * mix( 1.0, 0.72, vUp );\n #include <opaque_fragment>')
      }
      m.customProgramCacheKey = () => 'sheet'
      const mesh = new Mesh(wall, m)
      mesh.visible = false
      mesh.frustumCulled = false
      this.sheets.push({ mesh, t: 1, life: 1, u })
    }
    this.group.add(this.wet.mesh, this.drops.mesh, this.bits.mesh, this.mist.mesh, this.bubbles.mesh)
    this.mist.mesh.renderOrder = 4
    this.bubbles.mesh.renderOrder = 3
  }
  colour(c: Color) {
    this.broth.color.copy(c)
    this.wetness.color.copy(c)
  }
  /** Nothing flies any more: after a jump in time, or when a new move takes over from a held one. */
  clear() {
    for (const k of [this.drops, this.bits, this.mist, this.bubbles, this.wet]) k.clear()
    for (const w of this.sheets) {
      w.mesh.visible = false
      w.t = w.life
    }
  }
  get busy() {
    return [this.drops, this.bits, this.mist, this.bubbles, this.wet].some((k) => k.mesh.visible)
  }
  private spot(o: Object3D) {
    return this.group.worldToLocal(o.getWorldPosition(new Vector3()))
  }
  private inBowl(x: number, y: number, z = LEVEL) {
    return this.group.worldToLocal(this.from.bowl.localToWorld(new Vector3(x, y, z)))
  }
  private drop(p: Vector3, v: Vector3, size: number, kind = 0) {
    const d = this.drops.new()
    d.p.copy(p)
    d.v.copy(v)
    d.size = size
    d.life = 3
    d.kind = kind
  }
  private cloud(p: Vector3, v: Vector3, size: number, life: number, tone: number) {
    const d = this.mist.new()
    d.p.copy(p)
    d.v.copy(v)
    Object.assign(d, { size, life, tone, spin: this.dice.roll(0, 6.28), kind: this.dice.roll() })
  }
  /** A crown of drops round the place where something broke the surface. */
  private crown(x: number, y: number, power: number, wide: number) {
    const r = this.dice
    this.sheet(x, y, power, wide)
    const n = Math.round(9 + 30 * power)
    for (let i = 0; i < n; i++) {
      const a = r.roll(0, 6.283)
      const out = r.roll(0.2, 1.1)
      const rise = Math.sqrt(2 * G * r.roll(0.03, 0.17) * Math.min(1.5, power + 0.25))
      const px = x + Math.cos(a) * wide
      const py = y + Math.sin(a) * wide
      const l = Math.hypot(px, py)
      const k = l > EDGE - 0.02 ? (EDGE - 0.02) / l : 1
      this.drop(this.inBowl(px * k, py * k, LEVEL + 0.006), new Vector3(Math.cos(a) * out * 0.62 * Math.sqrt(power), Math.sin(a) * out * 0.62 * Math.sqrt(power), rise), (0.0026 + 0.0085 * r.roll() ** 3) * Math.min(1.35, 0.85 + power * 0.3))
    }
  }
  /** The thin wall of broth that rises for a moment before it breaks into drops. */
  private sheet(x: number, y: number, power: number, wide: number) {
    const one = this.sheets.reduce((a, b) => (b.t / b.life > a.t / a.life ? b : a))
    one.t = 0
    one.life = 0.26 + 0.12 * Math.min(1.5, power)
    this.from.bowl.add(one.mesh)
    one.u.uX.value = x
    one.u.uY.value = y
    one.u.uWide.value = wide
    one.u.uHigh.value = 0.045 + 0.055 * Math.min(1.6, power)
    one.u.uSeed.value = this.dice.roll(0, 6)
    one.mesh.visible = true
  }
  happen(e: Happening) {
    const r = this.dice
    const p = e.power ?? 0.5
    const [x, y] = e.at ?? [0, -0.2]
    switch (e.kind) {
      case 'ripple': return this.pool.drop(x, y, 0.35 + p * 0.5, 0.05)
      case 'plop':
        this.pool.drop(x, y, 0.5 + p, 0.045)
        return this.crown(x, y, p * 0.7, 0.03)
      case 'splash':
      case 'slap':
        this.pool.drop(x, y, 0.7 + p, e.kind === 'slap' ? 0.06 : 0.09)
        return this.crown(x, y, p, e.kind === 'slap' ? 0.06 : 0.12)
      case 'dive':
        this.pool.drop(x, y, 1.6, 0.16)
        this.crown(x, y, p, 0.26)
        return this.crown(x, y, p * 0.6, 0.18)
      case 'slosh': return this.pool.tilt(x * p * 1.6, y * p * 1.6)
      case 'swirl':
        this.swirl += p * 0.9
        return this.pool.drop(x, y, 0.25 + p * 0.4, 0.05)
      case 'drip':
        for (let i = 0; i < 1 + Math.round(p * 2); i++) this.drop(this.inBowl(x + r.roll(-0.01, 0.01), y + r.roll(-0.01, 0.01), LEVEL + (e.high ?? 0.2) + i * 0.03), new Vector3(0, 0, -0.1), r.roll(0.005, 0.008))
        return
      case 'tear': {
        const at = this.spot(e.side === 'R' ? this.from.eye_R : this.from.eye_L)
        return this.drop(at.add(new Vector3(0, -0.02, -0.055)), new Vector3(0, -0.12, 0.05), 0.0085, 1)
      }
      case 'steam': {
        const at = e.src === 'ladle' ? this.spot(this.from.ladle) : this.inBowl(x, y, LEVEL + 0.02)
        for (let i = 0; i < 3 + Math.round(p * 3); i++) this.cloud(at.clone().add(new Vector3(r.roll(-0.04, 0.04), r.roll(-0.03, 0.03), 0.01)), new Vector3(r.roll(-0.02, 0.02), 0, r.roll(0.10, 0.17)), r.roll(0.07, 0.12), r.roll(1.5, 2.4), 0.26)
        return
      }
      case 'puff': {
        const at = this.spot(this.from.mouth)
        for (let i = 0; i < 2 + Math.round(p * 2); i++) this.cloud(at.clone().add(new Vector3(0, -0.02, 0)), new Vector3(r.roll(-0.05, 0.05), -r.roll(0.12, 0.24), r.roll(0.02, 0.07)), r.roll(0.045, 0.075), r.roll(0.7, 1.1), 0.32)
        return
      }
      case 'blow': {
        const at = this.spot(this.from.mouth)
        const to = this.spot(this.from.ladle).sub(at).normalize()
        for (let i = 0; i < 6; i++) this.cloud(at.clone().addScaledVector(to, 0.02 + i * 0.012), to.clone().multiplyScalar(r.roll(0.32, 0.5)), r.roll(0.03, 0.05), r.roll(0.6, 0.9), 0.5)
        return
      }
      case 'sneeze': {
        const at = this.spot(this.from.mouth)
        for (let i = 0; i < 9; i++) this.cloud(at.clone(), new Vector3(r.roll(-0.3, 0.3), -r.roll(0.5, 1.2), r.roll(-0.1, 0.25)), r.roll(0.05, 0.1), r.roll(0.45, 0.8), 0.6)
        for (let i = 0; i < 12; i++) this.drop(at.clone(), new Vector3(r.roll(-0.5, 0.5), -r.roll(0.7, 1.6), r.roll(0.1, 0.9)), r.roll(0.003, 0.006), 1)
        return
      }
      case 'slurp': return this.cloud(this.spot(this.from.ladle), new Vector3(0, 0, 0.12), 0.06, 0.8, 0.4)
      case 'land':
      case 'dust':
      case 'knock':
      case 'slide': {
        const at = this.spot(e.kind === 'knock' || e.kind === 'slide' ? this.from.bowl : this.from.miso)
        if (at.z > 0.05) return this.pool.drop(at.x, at.y, 0.5 * p + 0.3, 0.2) // he came down in his bath
        const n = Math.round(4 + p * 6)
        const ring = e.kind === 'land' || e.kind === 'dust' ? 0.13 : 0.2
        for (let i = 0; i < n; i++) {
          const a = (i / n) * 6.283 + r.roll(0, 0.5)
          this.cloud(at.clone().add(new Vector3(Math.cos(a) * ring, Math.sin(a) * ring, 0.018)), new Vector3(Math.cos(a) * 0.3 * p, Math.sin(a) * 0.3 * p, 0.04), r.roll(0.05, 0.09) * (0.6 + p * 0.5), r.roll(0.45, 0.8), 0.34)
        }
        return
      }
      case 'salt': {
        const at = this.spot(this.from.hand_R)
        for (let i = 0; i < 9; i++) { // a pinch of red pepper, sesame and seaweed, from the tips of his fingers
          const b = this.bits.new()
          b.p.copy(at).add(new Vector3(r.roll(0, 0.03), r.roll(-0.03, 0.005), r.roll(-0.095, -0.08)))
          b.v.set(r.roll(-0.05, 0.08), r.roll(-0.08, 0.06), r.roll(-0.15, 0.05))
          Object.assign(b, { size: r.roll(0.0045, 0.0075), life: 1.6, kind: 1 })
          b.axis.set(r.roll(-1, 1), r.roll(-1, 1), r.roll(-1, 1)).normalize()
          this.tint(b, ['#c9361a', '#e08a2c', '#f0d9a0', '#3f5a2c'][i % 4])
        }
        return
      }
      case 'confetti': {
        const at = this.spot(this.from.miso)
        for (let i = 0; i < 52; i++) {
          const b = this.bits.new()
          const a = r.roll(0, 6.283)
          const o = r.roll(0.05, 0.3)
          b.p.set(at.x + Math.cos(a) * o, at.y + Math.sin(a) * o, at.z + r.roll(0.7, 0.95))
          b.v.set(Math.cos(a) * r.roll(0.2, 1), Math.sin(a) * r.roll(0.2, 1), r.roll(1.1, 2.3))
          b.axis.set(r.roll(-1, 1), r.roll(-1, 1), r.roll(-1, 1)).normalize()
          Object.assign(b, { size: r.roll(0.022, 0.038), life: r.roll(2.6, 3.8), spin: r.roll(4, 11), kind: 2 })
          this.tint(b, PAPERS[Math.floor(r.roll(0, PAPERS.length - 0.001))])
        }
        return
      }
      case 'bubble':
        for (let i = 0; i < 1 + Math.round(p * 3); i++) {
          const b = this.bubbles.new()
          b.p.copy(this.inBowl(x + r.roll(-0.05, 0.05), y + r.roll(-0.02, 0.02), LEVEL + 0.02))
          b.v.set(r.roll(-0.06, 0.06), r.roll(-0.1, 0.02), r.roll(0.13, 0.24))
          Object.assign(b, { size: r.roll(0.014, 0.036), life: r.roll(1.6, 3.4), kind: r.roll(0, 6) })
        }
        return this.pool.drop(x, y, 0.3, 0.035)
    }
  }
  /** Turn of the clouds in the broth that a stirring ladle leaves behind. */
  swirl = 0
  private tint(b: Speck, hex: string) {
    this.bits.mesh.setColorAt(this.bits.all.indexOf(b), new Color(hex))
    this.bits.mesh.instanceColor!.needsUpdate = true
  }
  /** Goes on for dt seconds. `steam`: whether the broth may steam now. */
  step(dt: number, time: number, steam: boolean) {
    const r = this.dice
    this.fog.uniforms.uTime.value = time
    if (steam && this.warmth > 0) {
      this.haze += dt * 3.4 * this.warmth
      while (this.haze > 1) {
        this.haze--
        const a = r.roll(0, 6.283)
        const l = r.roll(0.24, 0.33)
        this.cloud(this.inBowl(Math.cos(a) * l, Math.sin(a) * l, LEVEL + 0.02), new Vector3(r.roll(-0.015, 0.015), r.roll(-0.01, 0.01), r.roll(0.09, 0.15)), r.roll(0.09, 0.15), r.roll(2.2, 3.6), 0.2)
      }
    }
    for (const w of this.sheets) {
      if (!w.mesh.visible) continue
      w.t += dt
      w.u.uAge.value = Math.min(1, w.t / w.life)
      w.mesh.visible = w.t < w.life
    }
    this.move(this.drops, dt, (d, h) => {
      d.v.z -= G * h
      d.p.addScaledVector(d.v, h)
      const b = this.group.localToWorld(d.p.clone())
      this.from.bowl.worldToLocal(b)
      const l = Math.hypot(b.x, b.y)
      if (d.v.z < 0 && b.z < LEVEL && b.z > 0.02 && l < EDGE) {
        if (d.kind === 0 || l > 0) this.pool.drop(b.x, b.y, 0.10 + d.size * 9, 0.028)
        d.on = false
      } else if (b.z < 0.335 && l > EDGE && l < 0.40 && b.z > 0.2) d.on = false // on the clay
      else if (d.p.z < 0.002) {
        d.on = false
        if (d.kind === 1) return
        const w = this.wet.new()
        w.p.set(d.p.x, d.p.y, 0.0016)
        Object.assign(w, { size: d.size * r.roll(1.5, 2.3), life: 6 })
      }
    }, (d) => {
      const v = d.v.length()
      const k = Math.min(1.7, 1 + v * 0.22)
      return m4.compose(d.p, q.setFromUnitVectors(up, s.copy(d.v).multiplyScalar(1 / Math.max(v, 1e-6))), s.set(d.size / Math.sqrt(k), d.size / Math.sqrt(k), d.size * k))
    })
    this.move(this.wet, dt, () => {}, (d) => {
      const k = Math.min(1, d.t * 14) * (1 - Math.max(0, d.t - d.life * 0.55) / (d.life * 0.45))
      return m4.compose(d.p, q.identity(), s.set(d.size * k, d.size * k * 0.86, 1))
    })
    this.move(this.bits, dt, (d, h) => {
      const paper = d.kind === 2
      d.v.z -= 2.4 * h
      if (!paper) d.v.multiplyScalar(Math.exp(-4 * h)) // flakes, not stones
      if (paper) {
        d.v.multiplyScalar(Math.exp(-1.7 * h))
        d.v.x += Math.sin(d.t * 5 + d.spin) * 0.5 * h
        if (d.p.z < 0.004) { d.v.set(0, 0, 0); d.p.z = 0.003; d.spin = 0 }
      }
      d.p.addScaledVector(d.v, h)
      const b = this.from.bowl.worldToLocal(this.group.localToWorld(d.p.clone()))
      if (b.z < LEVEL && b.z > 0.1 && Math.hypot(b.x, b.y) < EDGE) {
        if (!paper) this.pool.drop(b.x, b.y, 0.05, 0.022)
        d.on = false
      }
    }, (d) => {
      const k = Math.min(1, (d.life - d.t) * 3)
      const flat = d.kind === 2 && d.p.z <= 0.0031
      if (flat) q.setFromAxisAngle(up, d.axis.x * 3)
      else q.setFromAxisAngle(d.axis, d.t * d.spin + d.axis.y * 3)
      return m4.compose(d.p, q, d.kind === 2 ? s.set(d.size * k, d.size * 0.62 * k, 0.0012) : s.setScalar(d.size * k))
    })
    this.move(this.mist, dt, (d, h) => {
      d.v.multiplyScalar(Math.exp(-1.1 * h))
      d.v.z += 0.035 * h
      d.p.addScaledVector(d.v, h)
    }, (d, i) => {
      const u = d.t / d.life
      this.look.set([d.tone * Math.min(1, u * 5) * (1 - u) ** 1.4, d.spin + d.t * 0.25, d.kind, 1 + u * 0.7], i * 4)
      return m4.compose(d.p, q.identity(), s.setScalar(d.size * (0.7 + u * 1.7)))
    })
    if (this.mist.mesh.visible) this.mist.mesh.geometry.attributes.aLook.needsUpdate = true
    this.move(this.bubbles, dt, (d, h) => {
      d.v.x += Math.sin(d.t * 2.2 + d.kind) * 0.12 * h
      d.p.addScaledVector(d.v, h)
      if (d.t + h >= d.life) for (let i = 0; i < 3; i++) this.cloud(d.p, new Vector3(r.roll(-0.1, 0.1), r.roll(-0.1, 0.1), r.roll(-0.05, 0.1)), d.size * 0.8, 0.25, 0.4)
    }, (d) => {
      const k = Math.min(1, d.t * 5) * (1 + 0.05 * Math.sin(d.t * 9 + d.kind))
      return m4.compose(d.p, q.identity(), s.set(d.size * k, d.size * k, d.size * (2 * Math.min(1, d.t * 5) - k)))
    })
  }
  private move(k: Kind, dt: number, go: (d: Speck, h: number) => void, form: (d: Speck, i: number) => Matrix4) {
    let some = false
    const n = Math.max(1, Math.ceil(dt / 0.012))
    k.all.forEach((d, i) => {
      if (d.on) {
        for (let j = 0; j < n && d.on; j++) {
          go(d, dt / n)
          d.t += dt / n
          if (d.t >= d.life) d.on = false
        }
        some ||= d.on
        k.mesh.setMatrixAt(i, d.on ? form(d, i) : zero)
        if (!d.on && k === this.mist) this.look[i * 4] = 0
      } else k.mesh.setMatrixAt(i, zero)
    })
    if (some || k.mesh.visible) k.mesh.instanceMatrix.needsUpdate = true
    k.mesh.visible = some
  }
}
