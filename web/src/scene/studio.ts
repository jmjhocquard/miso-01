import {
  BackSide, Color, DirectionalLight, DoubleSide, Group, Mesh, MeshBasicMaterial, PlaneGeometry, PMREMGenerator, Scene, ShaderMaterial, SphereGeometry, Vector3, Vector4,
  type Texture, type WebGLRenderer, type WebGLRenderTarget,
} from 'three'
import { ROOM } from '../logic/room'
import { OCCLUDERS, type Shared, type Tone } from './vinyl'

type V3 = [number, number, number]
interface Card {
  at: V3
  to: V3
  size: [number, number]
  power: number
  tint: string
}
interface Rig {
  key: { from: V3; power: number; tint: string }
  cards: Card[]
  /** Light from everywhere else. */
  air: { power: number; tint: string }
  /** Multiplies the wall and floor colours. */
  room: V3
  glow: number
  /** Angular radius of the key lamp seen from the floor: how soft the shadow is. */
  wide: number
  shadow: number
  exposure: number
}

// Positions follow the lamps in the Blender studio (y up here, toy one unit tall).
const RIGS: Record<string, Rig> = {
  studio: {
    key: { from: [-2.1, 2.7, 2.4], power: 1.95, tint: '#fff9f0' },
    cards: [
      { at: [-2.0, 2.33, 2.05], to: [0, 0.5, 0], size: [1.25, 1.25], power: 24, tint: '#fffaf2' },
      { at: [2.45, 0.85, 2.0], to: [0, 0.45, 0], size: [2.2, 2.2], power: 1.5, tint: '#eef4ff' },
      { at: [1.6, 1.3, -1.3], to: [0.1, 0.55, 0], size: [0.36, 1.9], power: 46, tint: '#ffeeda' },
      { at: [-1.7, 1.45, -1.55], to: [-0.1, 0.6, 0], size: [0.36, 1.6], power: 26, tint: '#edf6ff' },
    ],
    air: { power: 0.84, tint: '#dbe5ec' }, room: ROOM.studio, glow: 0.5, wide: 0.34, shadow: 0.5, exposure: 1,
  },
  window: {
    key: { from: [3.1, 1.75, 1.5], power: 3.1, tint: '#ffd9a8' },
    cards: [
      { at: [2.7, 1.3, 1.1], to: [0, 0.5, 0], size: [0.8, 1.7], power: 15, tint: '#ffdcae' },
      { at: [2.2, 1.3, 1.95], to: [0, 0.5, 0], size: [0.8, 1.7], power: 13, tint: '#ffdcae' },
      { at: [-2.6, 1.2, 1.4], to: [0, 0.5, 0], size: [2.4, 2.0], power: 0.7, tint: '#c4d6f2' },
    ],
    air: { power: 0.55, tint: '#cfd9ea' }, room: ROOM.window, glow: 0.35, wide: 0.16, shadow: 0.62, exposure: 1.02,
  },
  night: {
    key: { from: [-2.9, 2.5, 0.25], power: 1.25, tint: '#8fb2ff' },
    cards: [
      { at: [-2.2, 1.9, -1.4], to: [0, 0.6, 0], size: [0.7, 2.0], power: 15, tint: '#7fa6ff' },
      { at: [2.3, 0.5, 1.5], to: [0.1, 0.45, 0], size: [0.7, 0.7], power: 19, tint: '#ffb060' },
      { at: [-1.6, 1.0, 2.4], to: [0, 0.5, 0], size: [1.6, 1.6], power: 0.8, tint: '#8ea6d8' },
    ],
    air: { power: 0.2, tint: '#5f74a8' }, room: ROOM.night, glow: 0.25, wide: 0.24, shadow: 0.6, exposure: 1.4,
  },
}

export class Studio {
  /** Footprint, turn, height and presence of the carton, for its shadow. */
  readonly box = { value: [new Vector4(), new Vector4(1, 0, 0, 0)] }
  readonly group = new Group()
  private pmrem: PMREMGenerator
  private envs = new Map<string, WebGLRenderTarget>()
  private key = new DirectionalLight()
  private backdrop: ShaderMaterial
  private floor: ShaderMaterial
  private rig: Rig
  private name = ''
  private room = new Vector3(1, 1, 1)
  private dim = 1
  private next: string | null = null

  constructor(private gl: WebGLRenderer, private scene: Scene, colours: Record<Tone, { value: Color }>, shared: Shared, shadowSize: number) {
    this.pmrem = new PMREMGenerator(gl)
    this.rig = RIGS.studio
    const k = this.key
    k.castShadow = true
    // a softbox: wide filter on a small map. The depth range is kept tight, because empty space far behind an edge would make it hard.
    k.shadow.mapSize.set(shadowSize, shadowSize)
    Object.assign(k.shadow.camera, { left: -0.95, right: 0.95, top: 1.0, bottom: -1.0, near: 2.2, far: 5.2 })
    k.shadow.bias = -0.0004
    k.shadow.normalBias = 0.014
    k.shadow.radius = shadowSize / 40
    k.shadow.blurSamples = 25
    k.target.position.set(0.03, 0.42, 0)
    this.group.add(k, k.target)

    this.backdrop = new ShaderMaterial({
      side: BackSide, depthWrite: false, toneMapped: false,
      uniforms: { uWall: colours.wall, uFloor: colours.floor, uRoom: { value: this.room }, uGlow: { value: 0.5 } },
      vertexShader: 'varying vec3 vDir; void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }',
      fragmentShader: /* glsl */ `
        varying vec3 vDir; uniform vec3 uWall, uFloor, uRoom; uniform float uGlow;
        void main() {
          vec3 d = normalize( vDir );
          float up = smoothstep( -0.42, 0.12, d.y );
          vec3 c = mix( uFloor, uWall, up );
          c = mix( c, vec3( 1.0 ), uGlow * 0.42 * smoothstep( 0.62, 0.0, length( vec2( d.x * 0.0, d.y - 0.02 ) ) ) * up );
          c *= mix( 1.0, 0.86, smoothstep( 0.25, 1.0, d.y ) );
          gl_FragColor = vec4( c * uRoom, 1.0 );
          #include <colorspace_fragment>
          gl_FragColor.rgb += ( fract( sin( dot( gl_FragCoord.xy, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ) - 0.5 ) / 170.0;   // hides 8-bit steps
        }`,
    })
    const sky = new Mesh(new SphereGeometry(30, 48, 32), this.backdrop)
    sky.renderOrder = -2
    sky.frustumCulled = false

    this.floor = new ShaderMaterial({
      transparent: true, depthWrite: false, toneMapped: false,
      uniforms: { uOcc: shared.uOcc, uFloor: colours.floor, uRoom: { value: this.room }, uShadow: { value: 0.46 }, uDim: { value: 1 }, uLamp: { value: this.key.position }, uWide: { value: 0.3 }, uBox: this.box, uClear: { value: new Vector3(0, 0, 1) } },
      vertexShader: 'varying vec3 vW; void main() { vec4 w = modelMatrix * vec4( position, 1.0 ); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: /* glsl */ `
        #include <common>
        uniform vec4 uOcc[ ${OCCLUDERS} ]; uniform vec3 uFloor, uRoom, uLamp; uniform float uShadow, uDim, uWide; uniform vec4 uBox[ 2 ]; uniform vec3 uClear; varying vec3 vW;
        // distance from a floor point to the footprint of the carton: uBox[0] = x, z, half width, half depth; uBox[1] = cos, sin, height, amount
        float footprint( vec2 p ) {
          p -= uBox[ 0 ].xy; p = vec2( uBox[ 1 ].x * p.x - uBox[ 1 ].y * p.y, uBox[ 1 ].y * p.x + uBox[ 1 ].x * p.y );
          vec2 q = abs( p ) - uBox[ 0 ].zw; return length( max( q, 0.0 ) ) + min( max( q.x, q.y ), 0.0 );
        }
        void main() {
          float open = 1.0, lamp = 1.0;
          vec3 toLamp = normalize( uLamp - vW );
          for ( int i = 0; i < ${OCCLUDERS}; i ++ ) {
            vec3 d = uOcc[ i ].xyz - vW; float l = max( length( d ), uOcc[ i ].w * 1.02 ); float h = uOcc[ i ].w / l; d /= l;
            open *= 1.0 - 0.9 * h * h * smoothstep( - 0.35, 1.0, d.y );
            // share of a round lamp of angular radius uWide that this ball covers
            float a = asin( h ), off = acos( clamp( dot( d, toLamp ), - 1.0, 1.0 ) );
            lamp *= 1.0 - min( 1.0, a * a / ( uWide * uWide ) ) * smoothstep( a + uWide, abs( a - uWide ), off );
          }
          if ( uBox[ 1 ].w > 0.0 ) {
            float near = footprint( vW.xz ), hidden = 0.0;
            open *= 1.0 - uBox[ 1 ].w * 0.62 * exp( - max( near, 0.0 ) * 7.0 );
            float jitter = fract( sin( dot( gl_FragCoord.xy, vec2( 39.3468, 11.135 ) ) ) * 24634.6345 );
            for ( int i = 0; i < 24; i ++ ) {
              float t = uBox[ 1 ].z * ( float( i ) + jitter ) / 24.0, s = 0.02 + t * uWide;
              hidden = max( hidden, 1.0 - smoothstep( - s, s, footprint( vW.xz + toLamp.xz / toLamp.y * t ) ) );
            }
            lamp *= 1.0 - hidden * uBox[ 1 ].w;
          }
          float lit = mix( 1.0 - uShadow * uDim, 1.0, lamp );
          float edge = smoothstep( 2.9, 1.3, length( vW.xz ) );
          float dark = 1.0 - mix( 1.0, lit * mix( 1.0, open, 0.8 ), edge );
          // controls stand on the floor at both sides: the shadow ends before it reaches them
          float across = gl_FragCoord.x / uClear.z;
          if ( uClear.x > 0.0 ) dark *= smoothstep( uClear.x, uClear.x + 0.13, across );
          if ( uClear.y > 0.0 ) dark *= smoothstep( uClear.y, uClear.y + 0.13, 1.0 - across );
          gl_FragColor = vec4( uFloor * uRoom * uFloor * 0.28, dark );
          #include <colorspace_fragment>
          gl_FragColor.a += ( fract( sin( dot( gl_FragCoord.xy, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ) - 0.5 ) / 120.0 * step( 0.004, dark );
        }`,
    })
    const ground = new Mesh(new PlaneGeometry(6, 6), this.floor)
    ground.rotation.x = -Math.PI / 2
    ground.renderOrder = -1
    ground.castShadow = true // it is behind every shadow near the feet
    this.group.add(sky, ground)
    scene.add(this.group)
    this.set('studio', true)
  }

  private env(name: string): Texture {
    let t = this.envs.get(name)
    if (!t) {
      const r = RIGS[name]
      const s = new Scene()
      s.background = new Color(r.air.tint).multiplyScalar(r.air.power)
      const mats: MeshBasicMaterial[] = []
      const g = new PlaneGeometry(1, 1)
      for (const c of r.cards) {
        const mat = new MeshBasicMaterial({ color: new Color(c.tint).multiplyScalar(c.power), side: DoubleSide })
        mats.push(mat)
        const card = new Mesh(g, mat)
        card.position.set(...c.at).sub(CENTRE)
        card.lookAt(new Vector3(...c.to).sub(CENTRE))
        card.scale.set(c.size[0], c.size[1], 1)
        s.add(card)
      }
      // light coming back up from the floor
      const up = new MeshBasicMaterial({ color: new Color(r.air.tint).multiplyScalar(r.air.power * 0.8), side: DoubleSide })
      mats.push(up)
      const floor = new Mesh(g, up)
      floor.position.set(0, -0.55, 0)
      floor.rotation.x = Math.PI / 2
      floor.scale.setScalar(9)
      s.add(floor)
      t = this.pmrem.fromScene(s, 0.02, 0.05, 40)
      g.dispose()
      mats.forEach((x) => x.dispose())
      this.envs.set(name, t)
    }
    return t.texture
  }

  /** Shares of the picture at the left and right that the floor shadow leaves free, and the width of the picture in device pixels. */
  clear(left: number, right: number, width: number) {
    this.floor.uniforms.uClear.value.set(left, right, width)
  }

  /** Switches the lamps: down, over, up. `cut` does it at once. */
  set(name: string, cut = false) {
    if (name === this.name && !this.next) return
    this.next = name
    if (cut) {
      this.swap()
      this.dim = 1
      this.room.set(...this.rig.room)
      this.level()
    }
  }

  private swap() {
    this.name = this.next!
    this.next = null
    this.rig = RIGS[this.name]
    const { key } = this.rig
    this.scene.environment = this.env(this.name)
    this.key.color.set(key.tint)
    this.key.position.set(...key.from)
  }

  private level() {
    this.key.intensity = this.rig.key.power * this.dim
    this.scene.environmentIntensity = this.dim
    this.gl.toneMappingExposure = this.rig.exposure
    this.backdrop.uniforms.uGlow.value = this.rig.glow
    this.floor.uniforms.uShadow.value = this.rig.shadow
    this.floor.uniforms.uDim.value = this.dim
    this.floor.uniforms.uWide.value = this.rig.wide
  }

  update(dt: number): boolean {
    const target = this.next ? RIGS[this.next].room : this.rig.room
    let moving = false
    const k = 1 - Math.exp(-dt * 8)
    tmp.set(...target)
    if (this.room.distanceTo(tmp) > 0.002) {
      this.room.lerp(tmp, k)
      moving = true
    } else this.room.copy(tmp)
    if (this.next) {
      this.dim = Math.max(0, this.dim - dt * 6)
      if (this.dim === 0) this.swap()
      moving = true
    } else if (this.dim < 1) {
      this.dim = Math.min(1, this.dim + dt * 3.5)
      moving = true
    }
    if (moving) this.level()
    return moving
  }

  dispose() {
    this.envs.forEach((e) => e.dispose())
    this.pmrem.dispose()
    this.key.dispose()
  }
}
const CENTRE = new Vector3(0, 0.55, 0)
const tmp = new Vector3()
