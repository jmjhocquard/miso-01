import {
  Color, DirectionalLight, DoubleSide, Group, HemisphereLight, Mesh, MeshBasicMaterial, PlaneGeometry, PMREMGenerator, Scene, ShadowMaterial, Vector3, Vector4,
  type Texture, type WebGLRenderer, type WebGLRenderTarget,
} from 'three'
import './shade'

type V3 = [number, number, number]
interface Card { at: V3; to: V3; size: [number, number]; power: number; tint: string }
interface Lamp { from: V3; power: number; tint: string }
interface Rig { key: Lamp; rim: Lamp; cards: Card[]; air: { power: number; tint: string }; /** Strength of the shadow. */ shadow: number; /** Softness of its edge. */ soft: number; /** Light through panes on the ground. */ panes: number; /** How much of its own colour the ground keeps. */ ground: number; exposure: number }
export type LightId = 'studio' | 'morning' | 'night' | 'paper'

// Lamps stand where they stand in the Blender studio, y up. They never move: the table turns under them.
const RIGS: Record<LightId, Rig> = {
  studio: {
    key: { from: [-1.75, 2.05, 1.75], power: 1.75, tint: '#fff0df' }, rim: { from: [1.55, 1.55, -1.75], power: 0.75, tint: '#eef5ff' },
    cards: [
      { at: [-1.75, 2.05, 1.75], to: [0, 0.42, 0], size: [1.55, 1.55], power: 6.5, tint: '#fff0df' },
      { at: [1.55, 1.55, -1.75], to: [0.05, 0.55, 0], size: [0.3, 1.5], power: 20, tint: '#eef5ff' },
      { at: [2.1, 0.55, 1.9], to: [0, 0.35, 0], size: [2.0, 2.0], power: 0.75, tint: '#ffe6cc' },
      { at: [-0.35, 0.12, 2.6], to: [0, 0.16, 0], size: [1.5, 0.1], power: 7, tint: '#fff4e4' },
    ],
    air: { power: 0.24, tint: '#f6eee0' }, shadow: 0.5, soft: 26, panes: 0, ground: 1, exposure: 1.13,
  },
  morning: {
    key: { from: [2.1, 2.45, 1.35], power: 3.1, tint: '#ffd9a8' }, rim: { from: [-1.9, 1.3, -1.6], power: 0.8, tint: '#c4d9ff' },
    cards: [
      { at: [2.7, 1.5, 0.9], to: [0, 0.45, 0], size: [0.8, 1.9], power: 13, tint: '#ffdcb0' },
      { at: [2.1, 1.5, 1.9], to: [0, 0.45, 0], size: [0.8, 1.9], power: 13, tint: '#ffdcb0' },
      { at: [-2.4, 0.9, 1.4], to: [0, 0.4, 0], size: [2.2, 1.8], power: 1.0, tint: '#cfdcf2' },
    ],
    air: { power: 0.4, tint: '#e6e8ec' }, shadow: 0.55, soft: 13, panes: 1, ground: 0.93, exposure: 1,
  },
  night: {
    key: { from: [-0.9, 1.7, 1.9], power: 1.7, tint: '#ffb066' }, rim: { from: [1.7, 1.2, -1.6], power: 2.3, tint: '#7fa2ff' },
    cards: [
      { at: [-0.8, 1.6, 1.9], to: [0, 0.4, 0], size: [0.7, 0.7], power: 27, tint: '#ffb56e' },
      { at: [1.7, 1.2, -1.6], to: [0, 0.55, 0], size: [0.5, 1.9], power: 18, tint: '#86a8ff' },
    ],
    air: { power: 0.13, tint: '#7c8cc0' }, shadow: 0.68, soft: 20, panes: 0, ground: 0.4, exposure: 1.14,
  },
  paper: {
    key: { from: [-1.1, 2.7, 1.5], power: 1.2, tint: '#fdfaf4' }, rim: { from: [1.7, 1.4, -1.5], power: 0.4, tint: '#ffffff' },
    cards: [
      { at: [-2.2, 1.5, 1.3], to: [0, 0.45, 0], size: [2.4, 2.2], power: 3.2, tint: '#f7f6f2' },
      { at: [0.2, 2.9, 0.4], to: [0, 0.4, 0], size: [2.6, 2.2], power: 1.7, tint: '#fbfaf6' },
      { at: [2.2, 0.8, 1.2], to: [0, 0.4, 0], size: [2.0, 1.8], power: 1.1, tint: '#fff6ec' },
    ],
    air: { power: 0.5, tint: '#f4f2ec' }, shadow: 0.34, soft: 34, panes: 0, ground: 1, exposure: 1.02,
  },
}
export const LAMPS = Object.keys(RIGS) as LightId[]
const CENTRE = new Vector3(0, 0.45, 0)
export const HEAPS = 4

/** Lamps, reflections, and what falls on the ground. The ground itself is the page: the picture is clear where he is not. */
export class Room {
  readonly group = new Group()
  /** Brightness of the page behind the picture, 0 to 1. */
  level = 1
  /** Balls that stand for the things on the table: place and radius, in the world. They make the dark close to a thing. */
  readonly heaps = Array.from({ length: HEAPS }, () => new Vector4(0, -9, 0, 0.01))
  readonly key = new DirectionalLight()
  private rim = new DirectionalLight()
  private sky = new HemisphereLight('#000000', '#8a7a60', 0.5)
  private skyTo = new Color('#8a7a60')
  private pmrem: PMREMGenerator
  private envs = new Map<LightId, WebGLRenderTarget>()
  private uniforms = { uHeap: { value: this.heaps }, uDark: { value: 0.5 }, uPane: { value: 0 }, uSun: { value: new Color('#ffe9c4') }, uAt: { value: new Vector3() } }
  private floor: ShadowMaterial
  private rig = RIGS.studio
  private name: LightId | '' = ''
  private next: LightId | null = null
  private dim = 1

  constructor(private gl: WebGLRenderer, private scene: Scene, private size: number) {
    this.pmrem = new PMREMGenerator(gl)
    const k = this.key
    k.castShadow = true
    k.shadow.mapSize.set(size, size)
    Object.assign(k.shadow.camera, { left: -1.0, right: 1.0, top: 1.0, bottom: -0.8, near: 0.6, far: 6 })
    k.shadow.bias = -0.0005
    k.shadow.normalBias = 0.014
    this.group.add(k, k.target, this.rim, this.rim.target, this.sky)
    const taps = size > 1024 ? 48 : 26
    const m = (this.floor = new ShadowMaterial({ transparent: true, depthWrite: false, toneMapped: false }))
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.uniforms)
      s.vertexShader = s.vertexShader.replace('void main() {', 'varying vec3 vW; void main() { vW = ( modelMatrix * vec4( position, 1.0 ) ).xyz;')
      s.fragmentShader = s.fragmentShader
        .replace('void main() {', /* glsl */ `
          varying vec3 vW; uniform vec4 uHeap[ ${HEAPS} ]; uniform float uDark, uPane; uniform vec3 uSun, uAt;
          float grain( vec2 p ) { return fract( sin( dot( p, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ); }
          /** Sharp where a thing stands on the table, softer the farther its shadow reaches. */
          float fall( float spread ) {
            vec4 c = vDirectionalShadowCoord[ 0 ]; c.xyz /= c.w; c.z += directionalLightShadows[ 0 ].shadowBias;
            float inside = step( 0.0, min( c.x, c.y ) ) * step( max( max( c.x, c.y ), c.z ), 1.0 ), phi = interleavedGradientNoise( gl_FragCoord.xy ) * PI2;
            vec2 r = directionalLightShadows[ 0 ].shadowRadius * spread / directionalLightShadows[ 0 ].shadowMapSize; float s = 0.0;
            for ( int i = 0; i < ${taps}; i ++ ) s += textureLod( directionalShadowMap[ 0 ], vec3( c.xy + vogelDiskSample( i, ${taps}, phi ) * r, c.z ), 0.0 );
            return mix( 1.0, s / ${taps}.0, inside );
          }
          void main() {`)
        .replace(/gl_FragColor = [^;]+;/, /* glsl */ `
          float reach = min( length( vW.xz - uHeap[ 0 ].xz ) - 0.17, length( vW.xz - uHeap[ 1 ].xz ) - 0.10 + step( uHeap[ 1 ].y, - 1.0 ) * 9.0 );
          float lit = fall( clamp( 0.45 + 2.6 * reach, 0.45, 3.0 ) ), open = 1.0;
          for ( int i = 0; i < ${HEAPS}; i ++ ) {
            vec3 d = uHeap[ i ].xyz - vW; float l = max( length( d ), uHeap[ i ].w * 1.02 ), h = uHeap[ i ].w / l;
            open *= 1.0 - 0.88 * h * h * smoothstep( - 0.35, 1.0, d.y / l );
          }
          float far = smoothstep( 2.9, 0.9, length( vW.xz - uAt.xz ) );
          float shade = ( 1.0 - mix( 1.0 - uDark, 1.0, lit ) * mix( 1.0, open, 0.8 ) ) * far;
          // two panes of a window, laid over the table
          vec2 w = vW.xz * mat2( 0.86, 0.51, - 0.51, 0.86 ) - vec2( 0.02, - 0.12 );
          w.x += w.y * 0.35;
          vec2 e = vec2( 0.03 + 0.05 * abs( w.y + 0.4 ) );
          float px = smoothstep( 0.62 + e.x, 0.62 - e.x, abs( abs( w.x ) - 0.66 ) );
          float py = smoothstep( 0.44 + e.x, 0.44 - e.x, abs( abs( w.y ) - 0.48 ) );
          float pane = px * py * uPane * far * lit;
          float a = shade + pane * 0.62 * ( 1.0 - shade );
          vec3 ink = mix( color, uSun, pane * 0.62 * ( 1.0 - shade ) / max( a, 1e-4 ) );
          gl_FragColor = vec4( ink, a * opacity + ( grain( gl_FragCoord.xy ) - 0.5 ) / 170.0 * step( 0.004, a ) );`)
    }
    const floor = new Mesh(new PlaneGeometry(8, 8), m)
    floor.rotation.x = -Math.PI / 2
    floor.receiveShadow = true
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
      const mats = r.cards.map((c) => {
        const mat = new MeshBasicMaterial({ color: new Color(c.tint).multiplyScalar(c.power), side: DoubleSide })
        const card = new Mesh(plane, mat)
        card.position.set(...c.at).sub(CENTRE)
        card.lookAt(new Vector3(...c.to).sub(CENTRE))
        card.scale.set(c.size[0], c.size[1], 1)
        s.add(card)
        return mat
      })
      t = this.pmrem.fromScene(s, 0.015, 0.05, 40)
      plane.dispose()
      mats.forEach((m) => m.dispose())
      this.envs.set(name, t)
    }
    return t.texture
  }
  /** The colour he stands on shines back at him from below and tints the shadow. */
  ground(hex: string, cut = false) {
    this.skyTo.setStyle(hex)
    if (cut) this.sky.groundColor.copy(this.skyTo)
  }
  light(name: LightId, cut = false) {
    if (name === (this.next ?? this.name)) return
    this.next = name
    if (cut) {
      this.swap()
      this.dim = 1
      this.apply()
    }
  }
  /** Lamps, shadow and floor go where he goes. */
  follow(x: number, z: number) {
    this.uniforms.uAt.value.set(x, 0, z)
    this.key.position.set(...this.rig.key.from).add(this.uniforms.uAt.value)
    this.key.target.position.set(x, 0.36, z)
    this.rim.position.set(...this.rig.rim.from).add(this.uniforms.uAt.value)
    this.rim.target.position.set(x, 0.5, z)
  }
  private swap() {
    this.name = this.next!
    this.next = null
    this.rig = RIGS[this.name]
    this.scene.environment = this.env(this.name)
    this.key.color.set(this.rig.key.tint)
    this.rim.color.set(this.rig.rim.tint)
    this.key.shadow.radius = (this.rig.soft * this.size) / 2048
    this.follow(this.uniforms.uAt.value.x, this.uniforms.uAt.value.z)
  }
  private apply() {
    const e = this.dim * this.dim * (3 - 2 * this.dim)
    const r = this.rig
    this.key.intensity = r.key.power * e
    this.rim.intensity = r.rim.power * e
    this.scene.environmentIntensity = 0.1 + 0.9 * e
    this.level = r.ground * (0.35 + 0.65 * e)
    this.sky.intensity = 0.62 * r.ground * e
    this.uniforms.uDark.value = r.shadow
    this.uniforms.uPane.value = r.panes * e
    this.gl.toneMappingExposure = r.exposure
  }
  /** Returns true while the lamps change. */
  update(dt: number): boolean {
    const c = this.sky.groundColor
    const drift = Math.abs(c.r - this.skyTo.r) + Math.abs(c.g - this.skyTo.g) + Math.abs(c.b - this.skyTo.b)
    if (drift > 1e-3) c.lerp(this.skyTo, 1 - Math.exp(-dt * 5))
    this.floor.color.copy(c).multiply(c).multiplyScalar(0.16)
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
