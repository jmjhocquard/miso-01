import {
  Color, DoubleSide, Matrix4, MeshPhysicalMaterial, MeshStandardMaterial, ShaderChunk, Vector3, Vector4, type Material, type Texture, type WebGLProgramParametersWithUniforms,
} from 'three'
import type { Coat } from './load'

/** Values every material can read: where the bowl is, the surface of the broth, and how far a new glaze has run down. */
export const makeShared = () => ({
  uBowl: { value: new Matrix4() },
  uBroth: { value: new Color('#b9772b') },
  /** 1 when he stands in the bowl. */
  uBath: { value: 1 },
  uTime: { value: 0 },
  uPour: { value: 2 },
  uPool: { value: null as Texture | null },
  uBody: { value: new Vector4(0, 0, 0.25, 1) },
  uSwirl: { value: 0 },
  uDeep: { value: new Color('#b9772b') },
  uCloud: { value: new Color('#e0ac55') },
})
export type Shared = ReturnType<typeof makeShared>

const LIT = ShaderChunk.lights_fragment_begin
const PHYSICAL = ShaderChunk.lights_physical_pars_fragment
/** Light goes a little way into flesh and comes out warmer: past the edge of the lit side and at the edge of a shadow. */
function flesh(s: WebGLProgramParametersWithUniforms, depth: string) {
  s.fragmentShader = s.fragmentShader
    .replace('#include <lights_physical_pars_fragment>', PHYSICAL.replace(
      /reflectedLight\.directDiffuse \+= irradiance \* diffuseBRDF \* \( 1\.0 - F \);/,
      `vec3 thin = ${depth};
	vec3 wrapped = saturate( ( vec3( dot( geometryNormal, directLight.direction ) ) + thin ) / ( ( 1.0 + thin ) * ( 1.0 + thin * 0.6 ) ) );
	reflectedLight.directDiffuse += wrapped * directLight.color * diffuseBRDF * ( 1.0 - F * step( 0.0, dot( geometryNormal, directLight.direction ) ) );`))
    .replace('#include <lights_fragment_begin>', LIT.replace(
      /directLight\.color \*= (\( directLight\.visible && receiveShadow \) \? getShadow\( directionalShadowMap\[ i \][^;]+);/,
      'directLight.color *= pow( vec3( $1 ), vec3( 0.55, 0.85, 1.0 ) );'))
}
/** The wall of the bowl hides the sky from what sits in it, and the broth shines back. */
function sunk(s: WebGLProgramParametersWithUniforms, shared: Shared) {
  Object.assign(s.uniforms, { uBowl: shared.uBowl, uBroth: shared.uBroth })
  s.vertexShader = s.vertexShader.replace('void main() {', 'varying vec3 vBowl; uniform mat4 uBowl; void main() {')
    .replace('#include <project_vertex>', '#include <project_vertex>\n vBowl = ( uBowl * modelMatrix * vec4( transformed, 1.0 ) ).xyz;')
  s.fragmentShader = s.fragmentShader.replace('void main() {', 'varying vec3 vBowl; uniform vec3 uBroth; void main() {')
    .replace('#include <aomap_fragment>', /* glsl */ `#include <aomap_fragment>
      float inBowl = smoothstep( 0.42, 0.34, length( vBowl.xy ) ) * step( - 0.05, vBowl.z );
      float sky = mix( 1.0, smoothstep( 0.20, 0.52, vBowl.z ), inBowl );
      vec3 shut = pow( vec3( mix( 0.42, 1.0, sky ) ), vec3( 0.8, 0.95, 1.05 ) );
      reflectedLight.indirectDiffuse *= shut;
      reflectedLight.indirectSpecular *= mix( 0.35, 1.0, sky );
      reflectedLight.indirectDiffuse += material.diffuseContribution * uBroth * ( 1.0 - sky ) * 0.16;`)
}
type Patch = (s: WebGLProgramParametersWithUniforms) => void
function patched<M extends Material>(m: M, key: string, ...p: Patch[]): M {
  m.onBeforeCompile = (s) => p.forEach((f) => f(s))
  m.customProgramCacheKey = () => key
  return m
}
export function skin(c: Coat, shared: Shared) {
  const m = new MeshPhysicalMaterial({ map: c.base, normalMap: c.nrm, roughnessMap: c.orm, aoMap: c.orm, clearcoatMap: c.orm, clearcoat: 0.5, clearcoatRoughness: 0.14, roughness: 1, metalness: 0 })
  return patched(m, 'skin', (s) => {
    // the third channel says where he is lacquer, not where he is metal
    s.fragmentShader = s.fragmentShader.replace('#include <lights_physical_fragment>', ShaderChunk.lights_physical_fragment.replace('texture2D( clearcoatMap, vClearcoatMapUv ).x', 'texture2D( clearcoatMap, vClearcoatMapUv ).z'))
    flesh(s, 'vec3( 0.42, 0.20, 0.11 ) * ( 1.0 - 0.5 * material.clearcoat )')
  }, (s) => {
    sunk(s, shared)
    // the lamp behind him throws no shadow: nothing may gleam where his own body stands in its way
    s.fragmentShader = s.fragmentShader.replace('float inBowl =', 'reflectedLight.directSpecular *= smoothstep( 0.45, 1.0, ambientOcclusion );\n      float inBowl =')
  })
}
/** Joints of the lids (upper left, lower left, upper right, lower right) and of the face, as numbers in the skeleton. `uHeart`: the middle of the ball that his face follows round the left eye, in rest. */
export const makeLids = () => ({ uLid: { value: new Vector4(-9, -9, -9, -9) }, uFace: { value: 0 }, uHeart: { value: new Vector3() } })
/** A lid turns on the ball of the eye, but it is part of the face: it takes the light like the skin round it, wherever it stands. */
function lids(s: WebGLProgramParametersWithUniforms, joints: ReturnType<typeof makeLids>) {
  Object.assign(s.uniforms, joints)
  s.vertexShader = s.vertexShader.replace('void main() {', 'uniform vec4 uLid; uniform float uFace; uniform vec3 uHeart; void main() {')
    .replace('#include <skinnormal_vertex>', /* glsl */ `#include <skinnormal_vertex>
      #ifdef USE_SKINNING
        vec4 lid = 1.0 - step( 0.5, abs( skinIndex.x - uLid ) );
        vec3 heart = uHeart * vec3( dot( lid, vec4( 1.0, 1.0, -1.0, -1.0 ) ), 1.0, 1.0 );
        vec3 round = ( boneMatX * bindMatrix * vec4( position, 1.0 ) ).xyz - ( getBoneMatrix( uFace ) * vec4( heart, 1.0 ) ).xyz;
        objectNormal = mix( objectNormal, normalize( mat3( bindMatrixInverse ) * round ) * length( objectNormal ), 0.8 * dot( lid, vec4( 1.0 ) ) );
      #endif`)
}
/** Parts whose colour is painted on their points. */
export function plain(shared: Shared, o: { rough: number; coat?: number; coatRough?: number; thin?: string; lids?: ReturnType<typeof makeLids> }) {
  const m = new MeshPhysicalMaterial({ vertexColors: true, roughness: o.rough, metalness: 0, clearcoat: o.coat ?? 0, clearcoatRoughness: o.coatRough ?? 0.1 })
  return patched(m, `plain${o.thin ?? ''}${o.lids ? 'lids' : ''}`, (s) => { if (o.thin) flesh(s, o.thin); if (o.lids) lids(s, o.lids) }, (s) => sunk(s, shared))
}
export const glint = () => new MeshStandardMaterial({ color: '#fffaf0', emissive: '#fffaf0', emissiveIntensity: 0.85, roughness: 0.4 })

/** The glaze. While a new bowl comes, its glaze runs down over the old one: `side` 1 keeps what is above the edge, -1 what is below. */
export function glaze(c: Coat, coat: number, shared: Shared, side: { value: number }) {
  const m = new MeshPhysicalMaterial({ map: c.base, normalMap: c.nrm, roughnessMap: c.orm, metalnessMap: c.orm, aoMap: c.orm, roughness: 1, metalness: 1, clearcoat: coat * 0.6, clearcoatRoughness: 0.08, ior: 1.52, side: DoubleSide, shadowSide: DoubleSide })
  return patched(m, 'glaze', (s) => {
    Object.assign(s.uniforms, { uPour: shared.uPour, uSide: side, uBowl: shared.uBowl })
    s.vertexShader = s.vertexShader.replace('void main() {', 'varying vec3 vBowl; uniform mat4 uBowl; void main() {')
      .replace('#include <project_vertex>', '#include <project_vertex>\n vBowl = ( uBowl * modelMatrix * vec4( transformed, 1.0 ) ).xyz;')
    s.fragmentShader = s.fragmentShader.replace('void main() {', /* glsl */ `varying vec3 vBowl; uniform float uPour, uSide; void main() {
      if ( uSide != 0.0 ) {
        float a = atan( vBowl.y, vBowl.x ), run = length( vBowl.xy ) < 0.34 && vBowl.z > 0.05 ? 0.0 : 1.0;
        float edge = uPour + run * ( 0.028 * sin( a * 5.0 + 1.0 ) + 0.018 * sin( a * 11.0 ) + 0.010 * sin( a * 23.0 + 2.0 ) );
        if ( ( vBowl.z - edge ) * uSide < 0.0 ) discard;
      }`)
  })
}
/** Miso soup: clear stock with a cloud in it that never quite settles. */
export function soup(shared: Shared, ladle = false) {
  const m = new MeshPhysicalMaterial({ color: '#ffffff', roughness: 0.09, ior: 1.34, clearcoat: 0.35, clearcoatRoughness: 0.03 })
  return patched(m, ladle ? 'sip' : 'soup', (s) => {
    Object.assign(s.uniforms, shared)
    if (!ladle)
      s.vertexShader = s.vertexShader.replace('void main() {', 'varying vec2 vAt; uniform sampler2D uPool; void main() {')
        .replace('#include <begin_vertex>', 'vec3 transformed = position; vAt = position.xy; transformed.z += texture2D( uPool, vAt / 0.76 + 0.5 ).x;')
    else s.vertexShader = s.vertexShader.replace('void main() {', 'varying vec2 vAt; void main() {').replace('#include <begin_vertex>', '#include <begin_vertex>\n vAt = position.xy;')
    s.fragmentShader = s.fragmentShader.replace('void main() {', /* glsl */ `
      varying vec2 vAt; uniform sampler2D uPool; uniform mat3 normalMatrix; uniform float uTime, uSwirl, uBath; uniform vec3 uDeep, uCloud; uniform vec4 uBody;
      float hash( vec2 p ) { p = fract( p * vec2( 123.34, 456.21 ) ); p += dot( p, p + 45.32 ); return fract( p.x * p.y ); }
      float field( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
        return mix( mix( hash( i ), hash( i + vec2( 1, 0 ) ), f.x ), mix( hash( i + vec2( 0, 1 ) ), hash( i + vec2( 1, 1 ) ), f.x ), f.y ); }
      float cloud( vec2 p ) { float s = 0.0, a = 0.5; for ( int i = 0; i < 4; i ++ ) { s += a * field( p ); p = p * 2.03 + vec2( 17.1, 9.2 ); a *= 0.55; } return s; }
      void main() {`)
      .replace('#include <color_fragment>', /* glsl */ `#include <color_fragment>
        float r = length( vAt ), spin = uSwirl * exp( - r * 4.5 ) + uTime * 0.012;
        vec2 p = mat2( cos( spin ), sin( spin ), - sin( spin ), cos( spin ) ) * vAt;
        vec2 bend = vec2( cloud( p * 6.0 + uTime * 0.05 ), cloud( p * 6.0 + 40.0 - uTime * 0.04 ) ) - 0.5;
        float low = cloud( p * 9.0 + bend * 2.4 ), high = cloud( p * 21.0 - bend * 3.0 + 9.0 );
        float mist = smoothstep( 0.30, 0.68, low * 0.68 + high * 0.32 );
        diffuseColor.rgb = mix( uDeep, uCloud, mist );
        ${ladle ? '' : `float gap = length( vAt - uBody.xy ) - uBody.z;
        diffuseColor.rgb *= mix( 1.0, mix( 0.58, 1.0, smoothstep( 0.0, 0.075, gap ) ), uBody.w ) * mix( 0.72, 1.0, smoothstep( 0.0, 0.05, 0.354 - r ) );`}`)
      .replace('#include <normal_fragment_begin>', ladle ? '#include <normal_fragment_begin>' : /* glsl */ `#include <normal_fragment_begin>
        vec2 slope = texture2D( uPool, vAt / 0.76 + 0.5 ).yz;
        // the broth climbs a little where it touches him and the clay
        slope -= ( vAt - uBody.xy ) / max( length( vAt - uBody.xy ), 1e-3 ) * exp( - max( gap, 0.0 ) * 170.0 ) * 0.9 * uBody.w;
        slope += vAt / max( r, 1e-3 ) * exp( - max( 0.352 - r, 0.0 ) * 170.0 ) * 0.9;
        slope += bend * 0.05;
        normal = normalize( normalMatrix * vec3( - slope, 1.0 ) );`)
  })
}
export const place = new Vector3()
