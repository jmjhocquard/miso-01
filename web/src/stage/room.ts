import {
  Color, DirectionalLight, DoubleSide, Group, HemisphereLight, Mesh, MeshBasicMaterial, PlaneGeometry, PMREMGenerator, Scene, ShaderMaterial, Vector3,
  type Texture, type WebGLRenderer, type WebGLRenderTarget,
} from 'three'
import { BALLS, type Shared } from './coat'
import './shade'

type V3 = [number, number, number]
interface Card { at: V3; to: V3; size: [number, number]; power: number; tint: string }
interface Rig {
  key: { from: V3; power: number; tint: string }
  rim: { from: V3; power: number; tint: string }
  cards: Card[]
  air: { power: number; tint: string }
  /** How much of its own colour the ground keeps, and how dark the shadow is. */
  ground: number
  shadow: number
  /** Angular radius of the key lamp: how soft the shadow is. */
  wide: number
  exposure: number
}
export type LightId = 'studio' | 'daylight' | 'window' | 'lantern' | 'backlight' | 'print'
export const LIGHTS: { id: LightId; name: string; remark: string }[] = [
  { id: 'studio', name: 'Studio', remark: 'One large lamp from the left, a narrow one behind him. The light of every plate.' },
  { id: 'daylight', name: 'Daylight', remark: 'A north window on an overcast day. Hides nothing, flatters nobody.' },
  { id: 'window', name: 'Late sun', remark: 'Low, warm, through a window with two panes.' },
  { id: 'lantern', name: 'Lantern', remark: 'Dinner. The blue is from outside.' },
  { id: 'backlight', name: 'Backlight', remark: 'Two lamps behind him and very little in front. Mostly outline.' },
  { id: 'print', name: 'Two inks', remark: 'Pink from one side, green from the other, like a cheap poster.' },
]

// Lamps stand where they stand in the Blender studio (y up, he is one unit tall). They never move: he turns, as on a turntable.
const RIGS: Record<LightId, Rig> = {
  studio: {
    key: { from: [-1.75, 2.05, 1.75], power: 1.55, tint: '#fff0df' }, rim: { from: [1.55, 1.55, -1.75], power: 0.7, tint: '#eef5ff' },
    cards: [
      { at: [-1.75, 2.05, 1.75], to: [0, 0.42, 0], size: [1.55, 1.55], power: 6.5, tint: '#fff0df' },
      { at: [1.55, 1.55, -1.75], to: [0.05, 0.55, 0], size: [0.3, 1.5], power: 20, tint: '#eef5ff' },
      { at: [2.1, 0.55, 1.9], to: [0, 0.35, 0], size: [2.0, 2.0], power: 0.5, tint: '#ffdfc0' },
      { at: [-0.35, 0.12, 2.6], to: [0, 0.16, 0], size: [1.5, 0.1], power: 7, tint: '#fff4e4' },
    ],
    air: { power: 0.13, tint: '#f2ede4' }, ground: 1, shadow: 0.62, wide: 0.3, exposure: 1,
  },
  window: {
    key: { from: [2.7, 1.5, 1.5], power: 3.1, tint: '#ffd3a0' }, rim: { from: [-1.9, 1.3, -1.6], power: 0.9, tint: '#bcd4ff' },
    cards: [
      { at: [2.7, 1.5, 0.9], to: [0, 0.45, 0], size: [0.8, 1.9], power: 14, tint: '#ffd9ab' },
      { at: [2.1, 1.5, 1.9], to: [0, 0.45, 0], size: [0.8, 1.9], power: 14, tint: '#ffd9ab' },
      { at: [-2.4, 0.9, 1.4], to: [0, 0.4, 0], size: [2.2, 1.8], power: 0.7, tint: '#c8d8f0' },
    ],
    air: { power: 0.34, tint: '#dfe6ee' }, ground: 0.96, shadow: 0.66, wide: 0.16, exposure: 1,
  },
  lantern: {
    key: { from: [-0.7, 1.9, 2.1], power: 1.5, tint: '#ffb066' }, rim: { from: [1.7, 1.2, -1.6], power: 2.1, tint: '#7fa2ff' },
    cards: [
      { at: [-0.6, 1.7, 2.0], to: [0, 0.4, 0], size: [0.7, 0.7], power: 26, tint: '#ffb56e' },
      { at: [1.7, 1.2, -1.6], to: [0, 0.55, 0], size: [0.5, 1.9], power: 18, tint: '#86a8ff' },
    ],
    air: { power: 0.12, tint: '#7c8cc0' }, ground: 0.42, shadow: 0.7, wide: 0.22, exposure: 1.12,
  },
  daylight: {
    key: { from: [-1.2, 2.6, 1.5], power: 1.05, tint: '#eef4ff' }, rim: { from: [1.7, 1.4, -1.5], power: 0.35, tint: '#ffffff' },
    cards: [
      { at: [-2.2, 1.5, 1.3], to: [0, 0.45, 0], size: [2.4, 2.2], power: 3.6, tint: '#e9f1ff' },
      { at: [0.2, 2.9, 0.4], to: [0, 0.4, 0], size: [2.6, 2.2], power: 1.5, tint: '#f4f7ff' },
      { at: [2.2, 0.8, 1.2], to: [0, 0.4, 0], size: [2.0, 1.8], power: 0.6, tint: '#fff3e6' },
    ],
    air: { power: 0.42, tint: '#eef1f4' }, ground: 1, shadow: 0.46, wide: 0.42, exposure: 1.02,
  },
  backlight: {
    key: { from: [-1.7, 1.7, -1.9], power: 2.6, tint: '#ffe2bd' }, rim: { from: [1.9, 1.3, -1.6], power: 2.4, tint: '#ffd9c0' },
    cards: [
      { at: [-1.7, 1.4, -1.9], to: [0, 0.5, 0], size: [0.5, 2.2], power: 26, tint: '#ffe2bd' },
      { at: [1.9, 1.2, -1.6], to: [0, 0.5, 0], size: [0.4, 2.2], power: 22, tint: '#ffd2b4' },
      { at: [-1.2, 0.6, 2.4], to: [0, 0.4, 0], size: [1.6, 1.2], power: 0.85, tint: '#cfd8ff' },
    ],
    air: { power: 0.1, tint: '#8f94b8' }, ground: 0.4, shadow: 0.62, wide: 0.24, exposure: 1.08,
  },
  print: {
    key: { from: [-2.0, 1.5, 1.6], power: 1.7, tint: '#ff6f8f' }, rim: { from: [2.0, 1.3, 0.3], power: 1.7, tint: '#3fd6b4' },
    cards: [
      { at: [-2.0, 1.4, 1.5], to: [0, 0.45, 0], size: [1.2, 1.8], power: 8, tint: '#ff7a94' },
      { at: [2.1, 1.2, 0.3], to: [0, 0.45, 0], size: [1.0, 1.9], power: 9, tint: '#3fd6b4' },
      { at: [0.2, 0.7, 2.6], to: [0, 0.4, 0], size: [1.4, 0.8], power: 1.5, tint: '#ffeedd' },
    ],
    air: { power: 0.24, tint: '#efe2ea' }, ground: 0.92, shadow: 0.6, wide: 0.28, exposure: 1.04,
  },
}
const CENTRE = new Vector3(0, 0.45, 0)
const N = BALLS.length

const DITHER = 'float dither() { return ( fract( sin( dot( gl_FragCoord.xy, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ) - 0.5 ) / 160.0; }'

/** Lamps, reflections and the shadow under him. The ground itself is the page: the canvas is clear where he is not. */
export class Room {
  readonly group = new Group()
  /** Brightness of the page ground, 0..1, for the element behind the canvas. */
  level = 1
  private shade = { value: new Color('#0a1c1a') }
  private bounce = new HemisphereLight('#000000', '#2e3d3a', 0.5)
  private bounceTo = new Color('#2e3d3a')
  private pmrem: PMREMGenerator
  private envs = new Map<LightId, WebGLRenderTarget>()
  private key = new DirectionalLight()
  private rim = new DirectionalLight()
  private floor: ShaderMaterial
  private now: Rig = RIGS.studio
  private name: LightId | '' = ''
  private next: LightId | null = null
  /** 0..1 while the lamps go down and up again. */
  private dim = 1

  constructor(private gl: WebGLRenderer, private scene: Scene, shared: Shared, shadowSize: number) {
    this.pmrem = new PMREMGenerator(gl)
    const k = this.key
    k.castShadow = true
    k.shadow.mapSize.set(shadowSize, shadowSize)
    Object.assign(k.shadow.camera, { left: -0.75, right: 0.75, top: 0.85, bottom: -0.75, near: 1.6, far: 4.6 })
    k.shadow.bias = -0.0004
    k.shadow.normalBias = 0.012
    k.shadow.radius = shadowSize / 60
    k.shadow.blurSamples = 16
    k.target.position.set(0.04, 0.42, 0)
    this.rim.target.position.set(0.04, 0.5, 0)
    this.group.add(k, k.target, this.rim, this.rim.target, this.bounce)
    this.floor = new ShaderMaterial({
      transparent: true, depthWrite: false, toneMapped: false,
      uniforms: { uShade: this.shade, uBall: shared.uBall, uLamp: { value: k.position }, uWide: { value: 0.3 }, uShadow: { value: 0.6 }, uFlat: shared.uFlat },
      vertexShader: 'varying vec3 vW; void main() { vec4 w = modelMatrix * vec4( position, 1.0 ); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: /* glsl */ `
        #include <common>
        ${DITHER}
        uniform vec3 uShade; uniform vec4 uBall[ ${N} ]; uniform vec3 uLamp; uniform float uWide, uShadow, uFlat; varying vec3 vW;
        void main() {
          float open = 1.0, lamp = 1.0;
          vec3 toLamp = normalize( uLamp - vW );
          for ( int i = 0; i < ${N}; i ++ ) {
            vec3 d = uBall[ i ].xyz - vW; float l = max( length( d ), uBall[ i ].w * 1.02 ), h = uBall[ i ].w / l; d /= l;
            open *= 1.0 - 0.9 * h * h * smoothstep( - 0.35, 1.0, d.y );
            float a = asin( h ), off = acos( clamp( dot( d, toLamp ), - 1.0, 1.0 ) );
            lamp *= 1.0 - min( 1.0, a * a / ( uWide * uWide ) ) * smoothstep( a + uWide, abs( a - uWide ), off );
          }
          float far = smoothstep( 2.8, 0.7, length( vW.xz ) );       // the shadow thins out long before the floor ends: no edge
          float dark = ( 1.0 - mix( 1.0 - uShadow, 1.0, lamp ) * mix( 1.0, open, 0.85 ) ) * far * ( 1.0 - 0.55 * uFlat );
          gl_FragColor = vec4( uShade, dark );
          #include <colorspace_fragment>
          gl_FragColor.a += dither() * step( 0.004, dark );
        }`,
    })
    const floor = new Mesh(new PlaneGeometry(7, 7), this.floor)
    floor.rotation.x = -Math.PI / 2
    floor.renderOrder = -1
    this.group.add(floor)
    scene.add(this.group)
    this.light('studio', true)
  }

  private env(name: LightId): Texture {
    let t = this.envs.get(name)
    if (!t) {
      const r = RIGS[name]
      const s = new Scene()
      s.background = new Color(r.air.tint).multiplyScalar(r.air.power)
      const plane = new PlaneGeometry(1, 1)
      const mats: MeshBasicMaterial[] = []
      for (const c of r.cards) {
        const mat = new MeshBasicMaterial({ color: new Color(c.tint).multiplyScalar(c.power), side: DoubleSide })
        mats.push(mat)
        const card = new Mesh(plane, mat)
        card.position.set(...c.at).sub(CENTRE)
        card.lookAt(new Vector3(...c.to).sub(CENTRE))
        card.scale.set(c.size[0], c.size[1], 1)
        s.add(card)
      }
      t = this.pmrem.fromScene(s, 0.015, 0.05, 40)
      plane.dispose()
      mats.forEach((m) => m.dispose())
      this.envs.set(name, t)
    }
    return t.texture
  }

  /** The colour he stands on shines back at him from below and tints the shadow. */
  ground(hex: string, cut = false) {
    this.bounceTo.setStyle(hex)
    if (cut) this.bounce.groundColor.copy(this.bounceTo)
  }
  light(name: LightId, cut = false) {
    if (name === this.name && !this.next) return
    this.next = name
    if (cut) {
      this.swap()
      this.dim = 1
      this.apply()
    }
  }
  private swap() {
    this.name = this.next!
    this.next = null
    this.now = RIGS[this.name]
    this.scene.environment = this.env(this.name)
    this.key.color.set(this.now.key.tint)
    this.key.position.set(...this.now.key.from)
    this.rim.color.set(this.now.rim.tint)
    this.rim.position.set(...this.now.rim.from)
  }
  private apply() {
    const e = this.dim * this.dim * (3 - 2 * this.dim)
    this.key.intensity = this.now.key.power * e
    this.rim.intensity = this.now.rim.power * e
    this.scene.environmentIntensity = 0.1 + 0.9 * e
    this.level = this.now.ground * (0.35 + 0.65 * e)
    this.bounce.intensity = 0.55 * this.now.ground * e
    this.floor.uniforms.uShadow.value = this.now.shadow
    this.floor.uniforms.uWide.value = this.now.wide
    this.gl.toneMappingExposure = this.now.exposure
  }
  /** Returns true while the lamps change. */
  update(dt: number): boolean {
    const c = this.bounce.groundColor
    const drift = Math.abs(c.r - this.bounceTo.r) + Math.abs(c.g - this.bounceTo.g) + Math.abs(c.b - this.bounceTo.b)
    if (drift > 1e-3) c.lerp(this.bounceTo, 1 - Math.exp(-dt * 5))
    this.shade.value.copy(c).multiplyScalar(0.07)
    if (this.next) {
      this.dim = Math.max(0, this.dim - dt * 5)
      if (this.dim === 0) this.swap()
    } else if (this.dim < 1) this.dim = Math.min(1, this.dim + dt * 2.4)
    else return drift > 1e-3
    this.apply()
    return true
  }
  dispose() {
    this.envs.forEach((e) => e.dispose())
    this.pmrem.dispose()
    this.key.dispose()
    this.rim.dispose()
  }
}
