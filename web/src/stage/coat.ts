import { Color, Matrix4, MeshPhysicalMaterial, Vector2, Vector3, Vector4, type Texture, type WebGLProgramParametersWithUniforms } from 'three'
import { TONES, type Tone } from '../data/editions'
import { FORM } from './slosh'

/** Balls that stand in for the parts when working out how much sky each point sees while he moves. */
export const BALLS: { bone: string; at: [number, number, number]; r: number; part: number }[] = [
  { bone: 'DEF_bulb', at: [0, 0, 0.33], r: 0.215, part: 0 },
  { bone: 'DEF_bulb', at: [0, 0, 0.46], r: 0.22, part: 0 },
  { bone: 'DEF_bulb', at: [0, 0, 0.61], r: 0.1, part: 0 },
  { bone: 'DEF_bowl', at: [0, 0, 0.175], r: 0.205, part: 1 },
  { bone: 'DEF_bowl', at: [0, 0, 0.05], r: 0.12, part: 1 },
  { bone: 'DEF_ladle', at: [0.339, 0, 0.625], r: 0.085, part: 2 },
  { bone: 'DEF_hand_L', at: [0.3, -0.18, 0.28], r: 0.045, part: 3 },
  { bone: 'DEF_hand_R', at: [-0.2, -0.24, 0.31], r: 0.05, part: 4 },
]
const N = BALLS.length
const parts = (...p: number[]) => BALLS.reduce((a, b, i) => (p.includes(b.part) ? a | (1 << i) : a), 0)

export type Colours = Record<Tone, { value: Color }>
export interface Shared {
  uBall: { value: Vector4[] }
  /** 1 turns every part into one flat colour: the silhouette. */
  uFlat: { value: number }
  uFlatColour: { value: Color }
  /** 1 takes the paint off and leaves clay. */
  uClay: { value: number }
  uTime: { value: number }
  /** A study in another material: how rough, how glossy, how metallic, how much light passes through. */
  uFinish: { value: Vector4 }
  /** How far the study has taken over from the glaze, and how strong the fine grain is. */
  uStudy: { value: Vector2 }
  /** What is shown instead of the lit surface: 0 nothing, 1 normals, 2 layout, 3 shares, 4 edge of the glaze. */
  uView: { value: number }
  /** How the bowl has moved from its rest pose, in the space of the figure. */
  uBowl: { value: Matrix4 }
  /** Middle of his body at the surface of the broth, and its size against rest. */
  uBody: { value: Vector3 }
  /** The six standing waves of the broth, cosine and sine parts. */
  uWave: { value: Float32Array }
  /** Small rings where something touched the broth: place, age, strength. */
  uDrop: { value: Vector4[] }
}
export const makeShared = (): Shared => ({
  uBall: { value: BALLS.map(() => new Vector4(0, -9, 0, 0)) }, uFlat: { value: 0 }, uFlatColour: { value: new Color('#0e1a18') }, uClay: { value: 0 }, uTime: { value: 0 },
  uFinish: { value: new Vector4(0.4, 0.5, 0, 0) }, uStudy: { value: new Vector2(0, 1) }, uView: { value: 0 },
  uBowl: { value: new Matrix4() }, uBody: { value: new Vector3(0, 0, 1) }, uWave: { value: new Float32Array(12) }, uDrop: { value: [0, 1, 2, 3].map(() => new Vector4()) },
})

interface Coat {
  base: Tone
  /** Colours whose shares lie in the red and green channel of the sheet. */
  first?: Tone
  second?: Tone
  rough: number
  gloss?: number
  specular?: number
  self: number
  /** How far light seems to travel inside: 0 stone, 1 wax. */
  soft: number
  kind?: 'skin' | 'broth' | 'eye' | 'glaze'
  /** Which of the two shares is bare clay: no gloss, rough. */
  dry?: 'r' | 'g'
  /** Height of the fine grain. */
  grain?: number
}
export const COATS: Record<string, Coat> = {
  skin: { base: 'body', rough: 0.5, self: parts(0, 3, 4), soft: 1, kind: 'skin', gloss: 0.3, grain: 0.5 },
  bowl: { base: 'lacquer', first: 'inside', second: 'clay', dry: 'g', rough: 0.4, gloss: 0.95, self: parts(1), soft: 0.1, kind: 'glaze' },
  broth: { base: 'broth', first: 'cloud', second: 'inside', rough: 0.045, self: parts(1), soft: 0.5, kind: 'broth' },
  drops: { base: 'broth', rough: 0.05, self: parts(1), soft: 1 },
  garnish: { base: 'tofu', first: 'leek', second: 'wakame', rough: 0.42, gloss: 0.3, self: parts(1), soft: 1 },
  ladle: { base: 'amber', first: 'clay', dry: 'r', rough: 0.38, gloss: 0.95, self: parts(2), soft: 0.2 },
  stub: { base: 'amber', first: 'clay', dry: 'r', rough: 0.38, gloss: 0.95, self: parts(2), soft: 0.2 },
  lash: { base: 'cord', first: 'warm', rough: 0.92, self: parts(2), soft: 0.4, grain: 2 },
  bean: { base: 'soy', first: 'warm', second: 'hilum', rough: 0.4, gloss: 0.15, self: parts(2), soft: 0.8 },
  pod: { base: 'pod', first: 'pod_warm', rough: 0.7, self: parts(1), soft: 0.8, specular: 0.6, grain: 1.2 },
  eye_white: { base: 'white', rough: 0.25, specular: 0.5, self: parts(0), soft: 0.4, kind: 'eye' },
  iris: { base: 'iris', first: 'iris_light', rough: 0.3, specular: 0.2, self: parts(0), soft: 0.2, kind: 'eye' },
  pupil: { base: 'ink', rough: 0.4, specular: 0, self: parts(0), soft: 0, kind: 'eye' },
}

/** Material studies. They replace glaze and skin on everything that is solid; eyes and soup stay what they are. */
export const FINISHES = [
  { id: 'glaze', name: 'Glazed', remark: 'The original: porous skin, dipped glaze, bare clay at the foot.', rough: 0.4, gloss: 0.5, metal: 0, thin: 0, grain: 1, study: 0 },
  { id: 'matte', name: 'Matte vinyl', remark: 'One even, dry surface. The form has to do the work.', rough: 0.74, gloss: 0, metal: 0, thin: 0.12, grain: 0.4, study: 1 },
  { id: 'gloss', name: 'Gloss vinyl', remark: 'Fresh from the mould and polished with a sleeve.', rough: 0.3, gloss: 1, metal: 0, thin: 0.12, grain: 0, study: 1 },
  { id: 'soft', name: 'Soft touch', remark: 'Rubber paint. It takes fingerprints and keeps them.', rough: 0.95, gloss: 0, metal: 0, thin: 0.3, grain: 4, study: 1 },
  { id: 'resin', name: 'Translucent', remark: 'Milky resin. Light goes in and takes its time.', rough: 0.2, gloss: 0.9, metal: 0, thin: 1, grain: 0, study: 1 },
  { id: 'metal', name: 'Metal', remark: 'Anodised. He finds it cold.', rough: 0.36, gloss: 0.25, metal: 0.72, thin: 0, grain: 0.3, study: 1 },
] as const
export type FinishId = (typeof FINISHES)[number]['id']
/** Coats that take part in a study. */
const SOLID = new Set(['skin', 'bowl', 'ladle', 'stub', 'pod', 'bean', 'lash'])

export interface Maps { mark: Texture; tone: Texture; props: Texture }

const HEAD = /* glsl */ `
uniform vec4 uBall[ ${N} ];
uniform int uSelf;
uniform float uFlat, uClay, uTime, uSoft, uBare, uView;
uniform vec4 uFinish;
uniform vec2 uStudy;
uniform vec3 uFlatColour;
varying vec3 vWorld;
varying vec2 vPrint;
varying vec4 vInk;
varying vec3 vBowl, vEye;
const int PART[ ${N} ] = int[ ${N} ]( ${BALLS.map((b) => b.part).join(', ')} );
float openSky( vec3 p, vec3 n ) {
  float open = 1.0, hidden = 0.0;
  for ( int i = 0; i < ${N}; i ++ ) {
    if ( i > 0 && PART[ i ] != PART[ i - 1 ] ) { open *= 1.0 - hidden; hidden = 0.0; }
    if ( ( uSelf >> i & 1 ) == 1 || uBall[ i ].w <= 0.0 ) continue;
    vec3 d = uBall[ i ].xyz - p;
    float l = max( length( d ), uBall[ i ].w ), h = uBall[ i ].w / l;
    hidden = max( hidden, 0.8 * h * h * smoothstep( - 0.55, 1.0, dot( n, d / l ) ) );
  }
  return open * ( 1.0 - hidden );
}
float hash( vec3 p ) { return fract( sin( dot( p, vec3( 127.1, 311.7, 74.7 ) ) ) * 43758.5453 ); }
float grain( vec2 p ) {
  vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( hash( vec3( i, 1.0 ) ), hash( vec3( i + vec2( 1, 0 ), 1.0 ) ), f.x ), mix( hash( vec3( i + vec2( 0, 1 ), 1.0 ) ), hash( vec3( i + vec2( 1, 1 ), 1.0 ) ), f.x ), f.y );
}
vec3 bumped( vec3 n, vec3 p, float h ) {
  vec3 dx = dFdx( p ), dy = dFdy( p ), r1 = cross( dy, n ), r2 = cross( n, dx );
  float det = dot( dx, r1 );
  return normalize( abs( det ) * n - sign( det ) * ( dFdx( h ) * r1 + dFdy( h ) * r2 ) );
}`

const R_WALL = FORM.R.toFixed(5)
/** Height and slope of the standing waves at a place of the bowl: the same sum as Broth.at in slosh.ts. */
const WAVES = /* glsl */ `
uniform float uWave[ 12 ];
varying mat3 turned;
vec3 lifted;
vec3 waveAt( vec2 p ) {
  float r = max( length( p ), 1e-4 ), q = atan( p.x, - p.y ), h = ( uWave[ 1 ] * p.x - uWave[ 0 ] * p.y ) / ${R_WALL}, dq = 0.0;
  for ( int m = 2; m < 7; m ++ ) {
    float c = cos( float( m ) * q ), s = sin( float( m ) * q ), a = uWave[ 2 * m - 2 ], b = uWave[ 2 * m - 1 ];
    h += a * c + b * s; dq += float( m ) * ( b * c - a * s );
  }
  return vec3( h, uWave[ 1 ] / ${R_WALL} - dq * p.y / ( r * r ), - uWave[ 0 ] / ${R_WALL} + dq * p.x / ( r * r ) );
}`
/** Runs before the normal is used: finds the place in the bowl, leans the normal, keeps the rise for the position. */
const RISE = /* glsl */ `
{
  vec4 sv = bindMatrix * vec4( position, 1.0 );
  vec3 at = ( bindMatrixInverse * ( boneMatX * sv * skinWeight.x + boneMatY * sv * skinWeight.y + boneMatZ * sv * skinWeight.z + boneMatW * sv * skinWeight.w ) ).xyz;
  at = transpose( mat3( uBowl ) ) * ( at - uBowl[ 3 ].xyz );
  vec2 p = vec2( at.x, - at.z ); vec3 w = waveAt( p ); float r = max( length( p ), 1e-4 ), out_ = smoothstep( ${R_WALL} - 0.03, ${R_WALL}, r ) * ${FORM.WALL.toFixed(4)} * w.x / r;
  lifted = vec3( p.x * out_, w.x, - p.y * out_ );
  objectNormal = normalize( objectNormal + mat3( uBowl ) * vec3( - w.y, 0.0, w.z ) );
  turned = mat3( modelMatrix ) * mat3( uBowl );
}`
const POOL = /* glsl */ `
#define R_WALL ${R_WALL}
uniform vec3 uBody; uniform vec4 uDrop[ 4 ]; varying mat3 turned;
float cloud( vec2 p ) { return 0.53 * grain( p ) + 0.27 * grain( p * 2.1 + 4.7 ) + 0.13 * grain( p * 4.3 + 1.9 ) + 0.07 * grain( p * 8.7 ); }`

/**
 * One material for every part. The maps hold no colours: they hold the share of each named colour, and for the skin the distance to the edge
 * of the dipped red. The edge stays sharp at any size and an edition is only a list of colours.
 */
export function makeCoat(name: string, maps: Maps, colours: Colours, shared: Shared): MeshPhysicalMaterial {
  const c = COATS[name]
  const skin = c.kind === 'skin'
  const broth = c.kind === 'broth'
  const inBowl = broth || c.kind === 'glaze'
  const solid = SOLID.has(name)
  const gloss = (c.gloss ?? 0).toFixed(3)
  const m = new MeshPhysicalMaterial({ roughness: c.rough, clearcoat: solid ? 1 : (c.gloss ?? 0), clearcoatRoughness: 0.1, specularIntensity: c.specular ?? 1, ior: broth ? 1.34 : 1.5 })
  m.name = name
  /** 1 takes the paint off this part alone. */
  m.userData.bare = { value: 0 }
  m.onBeforeCompile = (s: WebGLProgramParametersWithUniforms) => {
    Object.assign(s.uniforms, shared, { uBare: m.userData.bare, uSelf: { value: c.self }, uSoft: { value: c.soft }, uSheet: { value: skin ? maps.tone : maps.props }, uMark: { value: maps.mark } })
    for (const t of TONES) s.uniforms['c_' + t] = colours[t]
    const tones = skin ? (['body', 'warm', 'mark', 'mark_thin', 'lacquer', 'ink', 'mouth'] as Tone[]) : ([c.base, c.first, c.second].filter(Boolean) as Tone[])
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vWorld;\nvarying vec2 vPrint;\nvarying vec4 vInk;\n${skin ? 'attribute vec4 color;' : ''}${inBowl ? 'varying vec3 vBowl, vEye;\nuniform mat4 uBowl;' : ''}${broth ? WAVES : ''}`)
      .replace('#include <skinnormal_vertex>', `#include <skinnormal_vertex>${broth ? RISE : ''}`)
      .replace('#include <skinning_vertex>', `#include <skinning_vertex>
        ${broth ? 'transformed += mat3( uBowl ) * lifted;' : ''}
        ${inBowl ? 'vBowl = transpose( mat3( uBowl ) ) * ( transformed - uBowl[ 3 ].xyz );\nvEye = transpose( mat3( modelMatrix ) * mat3( uBowl ) ) * ( cameraPosition - ( modelMatrix * vec4( transformed, 1.0 ) ).xyz );' : ''}`)
      .replace('#include <project_vertex>', `#include <project_vertex>\nvPrint = uv;\nvWorld = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;\nvInk = ${skin ? 'color' : 'vec4( 0.0 )'};`)
    const paint = skin
      ? /* glsl */ `
        float d = ( texture2D( uMark, vPrint ).r - 0.5 ) * 0.048;
        float aa = max( fwidth( d ) * 0.7, 0.00035 );
        float red = smoothstep( - aa, aa, d );
        vec3 base = mix( c_body, c_warm, share.r );
        vec3 glaze = mix( c_mark, c_mark_thin, 0.75 * ( 1.0 - smoothstep( 0.0002, 0.0042, d ) ) );
        glaze = mix( glaze, c_lacquer, share.g * 0.22 );
        base = mix( base, glaze, red );
        base = mix( base, c_ink, smoothstep( 0.35, 0.75, vInk.r ) );
        diffuseColor.rgb = mix( base, c_mouth, vInk.g );
        layered = mix( 0.52, 0.36, red );
        relief = 0.0011 * ( smoothstep( - 0.0012, 0.0010, d ) + 0.55 * smoothstep( 0.0022, 0.0, abs( d - 0.0016 ) ) );
        glossy = red;`
      : /* glsl */ `
        diffuseColor.rgb = c_${c.base};
        ${c.first ? `diffuseColor.rgb = mix( diffuseColor.rgb, c_${c.first}, share.r );` : ''}
        ${c.second ? `diffuseColor.rgb = mix( diffuseColor.rgb, c_${c.second}, share.g );` : ''}
        ${c.dry ? `layered = mix( layered, 0.82, share.${c.dry} );\nglossy = 1.0 - share.${c.dry};` : ''}
        ${c.kind === 'glaze' ? 'relief = 0.0009 * smoothstep( 0.45, 0.95, share.b ) + 0.00036 * sin( vBowl.y * 214.0 + 3.0 * grain( vBowl.xz * 7.0 ) ) * smoothstep( 0.285, 0.20, vBowl.y ) * smoothstep( 0.05, 0.085, vBowl.y );' : ''}`
    const liquid = /* glsl */ `
        vec2 here = vec2( vBowl.x, - vBowl.z );
        float wide = length( here ), wallGap = R_WALL - wide;
        vec2 fromHim = ( here - uBody.xy ) / uBody.z;
        float skinGap = length( fromHim ) * ( 1.0 - 1.0 / length( fromHim / vec2( ${FORM.BODY[0].toFixed(5)}, ${FORM.BODY[1].toFixed(5)} ) ) );
        vec3 eye = normalize( vEye );
        vec2 slide = vec2( eye.x, - eye.z ) / 1.34;
        float cl = 0.0;
        cl += 0.30 * smoothstep( 0.42, 0.62, cloud( ( here - 0.016 * slide ) * 21.0 + vec2( uTime * 0.05, 3.1 ) ) );
        cl += 0.40 * smoothstep( 0.42, 0.62, cloud( ( here - 0.044 * slide ) * 18.0 + vec2( 7.7, uTime * 0.04 ) ) );
        cl += 0.30 * smoothstep( 0.42, 0.62, cloud( ( here - 0.083 * slide ) * 15.0 + vec2( 1.3 - uTime * 0.03, 9.2 ) ) );
        cl *= 0.10 + 0.90 * smoothstep( 0.008, 0.040, wallGap ) * smoothstep( 0.004, 0.024, skinGap );
        vec3 under = mix( c_inside, c_broth, smoothstep( 0.0, 0.030, wallGap ) );
        under = mix( under, under * c_broth, 0.42 );
        diffuseColor.rgb = mix( under, c_cloud, cl );
        share.b = 1.0;`
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\n${HEAD}\nuniform sampler2D uSheet, uMark;\nuniform vec3 ${tones.map((t) => 'c_' + t).join(', ')};\n${broth ? POOL : ''}`)
      .replace('#include <map_fragment>', `
        vec3 share = ${broth || name === 'drops' || c.kind === 'eye' && name !== 'iris' ? 'vec3( 0.0, 0.0, 1.0 )' : 'texture2D( uSheet, vPrint ).rgb'};
        ${name === 'iris' ? 'share.b = 1.0;' : ''}
        float layered = roughness, relief = 0.0, glossy = 1.0;
        ${broth ? liquid : paint}
        float bare = max( uClay, uBare );
        ${solid ? `float study = uStudy.x * ( 1.0 - bare );
        layered = mix( layered, uFinish.x, study );
        diffuseColor.rgb = mix( diffuseColor.rgb, pow( diffuseColor.rgb, vec3( 1.7, 1.5, 1.4 ) ), study * uFinish.w );` : ''}
        diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.62, 0.585, 0.54 ), bare );
        layered = mix( layered, 0.62, bare );`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = layered;')
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>${solid ? '\nmetalnessFactor = uFinish.z * study;' : ''}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        relief *= 1.0 - bare;
        ${skin ? '// seen from afar the bead is smaller than a pixel: its slope would only sparkle\nrelief *= 1.0 - smoothstep( 0.0007, 0.0022, fwidth( ( texture2D( uMark, vPrint ).r - 0.5 ) * 0.048 ) );' : ''}
        ${c.grain ? `relief += ${(0.0001 * c.grain).toFixed(6)} * grain( vPrint * 620.0 )${solid ? ' * mix( 1.0, uStudy.y, uStudy.x )' : ''};` : ''}
        ${skin || c.grain || c.kind === 'glaze' ? 'normal = bumped( normal, - vViewPosition, relief );' : ''}
        ${broth ? `{
          // small rings where something touched it; the large waves are in the form itself
          vec2 lean = vec2( 0.0 );
          for ( int i = 0; i < 4; i ++ ) {
            vec4 d = uDrop[ i ]; if ( d.w <= 0.0 ) continue;
            vec2 o = vec2( vBowl.x, - vBowl.z ) - d.xy; float l = length( o ), x = l - 1.2 * d.z;
            lean += o / max( l, 1e-4 ) * 0.34 * d.w * exp( - 2.4 * d.z - x * x / ( 0.0005 + 0.010 * d.z ) ) * cos( x * 210.0 ) / ( 1.0 + 5.0 * d.z );
          }
          normal = normalize( normal - ( viewMatrix * vec4( turned * vec3( lean.x, 0.0, - lean.y ), 0.0 ) ).xyz );
        }` : ''}`)
      .replace('#include <clearcoat_normal_fragment_maps>', '#include <clearcoat_normal_fragment_maps>\n#ifdef USE_CLEARCOAT\nclearcoatNormal = normal;\n#endif')
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>\n#ifdef USE_CLEARCOAT\n${solid ? `material.clearcoat = mix( ${gloss} * glossy, uFinish.y, study );` : 'material.clearcoat *= glossy;'}
material.clearcoat *= 1.0 - bare;\n#endif`)
      // light goes a little way in and comes out past the terminator, the red part furthest
      .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>
        void RE_Direct_Soft( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
          vec3 before = reflectedLight.directSpecular;
          RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
          reflectedLight.directSpecular = mix( before, reflectedLight.directSpecular, 0.25 );   // the lamp itself is mirrored from the room
          float nl = dot( geometryNormal, directLight.direction );
          vec3 w = vec3( 0.36, 0.20, 0.12 ) * uSoft;
          vec3 wrapped = saturate( ( vec3( nl ) + w ) / ( ( 1.0 + w ) * ( 1.0 + w ) ) );
          reflectedLight.directDiffuse += max( wrapped - saturate( nl ), 0.0 ) * directLight.color * BRDF_Lambert( material.diffuseContribution );
          ${solid ? `// a thin, milky body: the lamp behind him shows through, most where the eye looks along the surface
          float through = uFinish.w * uStudy.x * ( 1.0 - max( uClay, uBare ) );
          reflectedLight.directDiffuse += through * directLight.color * BRDF_Lambert( material.diffuseContribution ) * ( 0.95 * saturate( 0.5 - 0.5 * nl ) + 0.8 * pow( saturate( - dot( geometryViewDir, directLight.direction ) ), 3.0 ) + 0.55 * pow( 1.0 - saturate( dot( geometryNormal, geometryViewDir ) ), 3.0 ) );` : ''}
        }
        #undef RE_Direct
        #define RE_Direct RE_Direct_Soft`)
      .replace('#include <aomap_fragment>', `{
        float open = openSky( vWorld, inverseTransformDirection( normal, viewMatrix ) ) * mix( 0.25, 1.0, share.b );
        reflectedLight.directDiffuse *= mix( 0.6, 1.0, share.b );
        reflectedLight.indirectDiffuse *= computeMultiBounceOcclusion( open, material.diffuseContribution );
        float dotNV = saturate( dot( geometryNormal, geometryViewDir ) );
        reflectedLight.indirectSpecular *= computeSpecularOcclusion( dotNV, open, material.roughness );
        #ifdef USE_CLEARCOAT
        clearcoatSpecularIndirect *= computeSpecularOcclusion( dotNV, open, 0.1 );
        #endif
      }`)
      .replace('#include <colorspace_fragment>', `#include <colorspace_fragment>
        if ( uView > 0.5 ) {
          vec3 seen = inverseTransformDirection( normal, viewMatrix ) * 0.5 + 0.5;
          if ( uView > 1.5 ) { vec2 q = floor( vPrint * 32.0 ); float odd = mod( q.x + q.y, 2.0 ); seen = mix( vec3( vPrint, 0.45 ), vec3( 0.96 ), 0.16 + 0.42 * odd ); }
          if ( uView > 2.5 ) { vec3 q = texture2D( uSheet, vPrint ).rgb; seen = mix( mix( vec3( 0.93, 0.89, 0.8 ), vec3( 0.87, 0.24, 0.1 ), q.r ), vec3( 0.13, 0.52, 0.5 ), q.g ) * ( 0.3 + 0.7 * q.b ); }
          if ( uView > 3.5 ) seen = ${skin ? 'vec3( texture2D( uMark, vPrint ).r )' : 'vec3( 0.18 )'};
          gl_FragColor.rgb = seen;
        }
        gl_FragColor.rgb = mix( gl_FragColor.rgb, uFlatColour, uFlat );`)
  }
  m.customProgramCacheKey = () => name
  return m
}
