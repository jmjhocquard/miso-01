import { Color, MeshPhysicalMaterial, SRGBColorSpace, Vector4, type Texture, type WebGLProgramParametersWithUniforms } from 'three'
import type { Edition } from '../content'

export const TONES = ['skin', 'paint', 'leaf', 'leafDark', 'leafTip', 'iris', 'ink', 'line', 'white', 'bean', 'resin', 'wall', 'floor'] as const
export type Tone = (typeof TONES)[number]
export type Palette = Record<Tone, Color>

export const paletteOf = (e: Edition): Palette =>
  Object.fromEntries(TONES.map((t) => [t, new Color().setStyle(t === 'line' ? (e.line ?? e.ink) : e[t], SRGBColorSpace)])) as Palette

/** Balls that stand in for the body parts when working out how much sky each point sees. */
export const OCCLUDERS = 14
/** Which part each ball belongs to. Balls of one part overlap, so only the one that hides most counts: head, body, left foot, right foot, hands, ladle, pods. */
const PART_OF = [0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 5, 6, 7, 8]
export interface Shared {
  uOcc: { value: Vector4[] }
  uSoft: { value: number }
}
export const makeShared = (): Shared => ({ uOcc: { value: Array.from({ length: OCCLUDERS }, () => new Vector4(0, -9, 0, 0)) }, uSoft: { value: 1 } })

/** One printed layer: a channel of the distance map (or the airbrushed mist), its colour, sheen and cover. */
export interface Layer {
  channel: 0 | 1 | 2
  /** Taken from the second map. */
  second?: boolean
  tone: Tone
  rough: number
  mist?: number
}
export interface Coat {
  base: Tone
  rough: number
  map?: Texture
  second?: Texture
  layers?: Layer[]
  gloss?: number
  specular?: number
  /** Bit mask of occluders that belong to this part and must not darken it. */
  self?: number
  /** 0..1, how far light seems to travel into the vinyl. */
  soft?: number
}

const OCCLUSION = /* glsl */ `
uniform vec4 uOcc[ ${OCCLUDERS} ];
uniform int uSelf;
const int PART_OF[ ${OCCLUDERS} ] = int[ ${OCCLUDERS} ]( ${PART_OF.join(', ')} );
varying vec3 vWorld;
float ballOcclusion( vec3 p, vec3 n ) {
  float open = 1.0;
  float hidden = 0.0;
  for ( int i = 0; i < ${OCCLUDERS}; i ++ ) {
    if ( i > 0 && PART_OF[ i ] != PART_OF[ i - 1 ] ) {
      open *= 1.0 - hidden;
      hidden = 0.0;
    }
    if ( ( uSelf >> i & 1 ) == 1 || uOcc[ i ].w <= 0.0 ) continue;
    vec3 d = uOcc[ i ].xyz - p;
    float l = max( length( d ), uOcc[ i ].w );
    float h = uOcc[ i ].w / l;
    hidden = max( hidden, 0.82 * h * h * smoothstep( - 0.55, 1.0, dot( n, d / l ) ) );
  }
  return open * ( 1.0 - hidden );
}`

/**
 * Satin vinyl with printed layers. Mirrors the layering of the Blender materials: colours are looked up from exact
 * distance maps, so an edge stays sharp at any zoom and an edition is only a set of colours.
 */
export function vinyl(coat: Coat, colours: Record<Tone, { value: Color }>, shared: Shared): MeshPhysicalMaterial {
  const m = new MeshPhysicalMaterial({
    roughness: coat.rough, metalness: 0, clearcoat: coat.gloss ?? 0, clearcoatRoughness: 0.16, specularIntensity: coat.specular ?? 1,
  })
  m.userData.maps = [coat.map, coat.second].filter(Boolean)
  const layers = coat.layers ?? []
  m.onBeforeCompile = (s: WebGLProgramParametersWithUniforms) => {
    Object.assign(s.uniforms, shared, { uBase: colours[coat.base], uSelf: { value: coat.self ?? 0 }, uVinyl: { value: coat.soft ?? 1 } })
    if (coat.map) s.uniforms.uPrint = { value: coat.map }
    if (coat.second) s.uniforms.uPrint2 = { value: coat.second }
    layers.forEach((l, i) => (s.uniforms[`uTone${i}`] = colours[l.tone]))
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vPrint;\nvarying vec3 vWorld;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvPrint = uv;\nvWorld = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;')
    const mixes = layers
      .map((l, i) => {
        const c = 'rgb'[l.channel]
        const [from, edge] = l.second ? ['printed2', 'soft2'] : ['printed', 'soft']
        const k = l.mist !== undefined ? `${from}.${c} * ${l.mist.toFixed(3)}` : `1.0 - smoothstep( 0.5 - ${edge}.${c}, 0.5 + ${edge}.${c}, ${from}.${c} )`
        return `cover = ${k};\ndiffuseColor.rgb = mix( diffuseColor.rgb, uTone${i}, cover );\nlayered = mix( layered, ${l.rough.toFixed(3)}, cover );`
      })
      .join('\n')
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\n${OCCLUSION}\nvarying vec2 vPrint;\nuniform vec3 uBase;\nuniform float uVinyl;\nuniform float uSoft;
${coat.map ? 'uniform sampler2D uPrint;' : ''}\n${coat.second ? 'uniform sampler2D uPrint2;' : ''}\n${layers.map((_, i) => `uniform vec3 uTone${i};`).join('\n')}`)
      .replace('#include <map_fragment>', `diffuseColor.rgb = uBase;\nfloat layered = roughness;
${coat.map ? `{\nvec3 printed = texture2D( uPrint, vPrint ).rgb;\nvec3 soft = max( fwidth( printed ) * 0.75, vec3( 0.019 ) );\n${coat.second ? 'vec3 printed2 = texture2D( uPrint2, vPrint ).rgb;\nvec3 soft2 = max( fwidth( printed2 ) * 0.75, vec3( 0.019 ) );\n' : ''}float cover;\n${mixes}\n}` : ''}`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = layered;')
      // vinyl lets a little light in: it wraps past the terminator, the red part furthest
      .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>
void RE_Direct_Vinyl( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  vec3 sheenBefore = reflectedLight.directSpecular;
  RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
  reflectedLight.directSpecular = mix( sheenBefore, reflectedLight.directSpecular, 0.3 );   // its mirror image is the softbox in the environment
  float nl = dot( geometryNormal, directLight.direction );
  vec3 w = vec3( 0.34, 0.20, 0.13 ) * uVinyl * uSoft;
  vec3 wrapped = saturate( ( vec3( nl ) + w ) / ( ( 1.0 + w ) * ( 1.0 + w ) ) );
  reflectedLight.directDiffuse += max( wrapped - saturate( nl ), 0.0 ) * directLight.color * BRDF_Lambert( material.diffuseContribution );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Vinyl`)
      .replace('#include <aomap_fragment>', `{
  vec3 wn = inverseTransformDirection( normal, viewMatrix );
  float open = ballOcclusion( vWorld, wn );
  // the floor and everything under the chin see less sky
  reflectedLight.indirectDiffuse *= computeMultiBounceOcclusion( open, material.diffuseContribution );
  float dotNV = saturate( dot( geometryNormal, geometryViewDir ) );
  reflectedLight.indirectSpecular *= computeSpecularOcclusion( dotNV, open, material.roughness );
}`)
  }
  m.customProgramCacheKey = () => JSON.stringify([coat.map ? 1 : 0, coat.second ? 1 : 0, layers.map((l) => [l.channel, l.second ? 1 : 0, l.rough, l.mist ?? 0])])
  return m
}
