import { ShaderChunk } from 'three'

const TAPS = 20
/** three.js looks at the shadow map five times per pixel and hides the steps in noise. On pale clay the noise shows. Twenty fixed looks need none. */
export function softShadow(chunk: string): string {
  const five = /shadow = \(\s*(?:texture\( shadowMap, vec3\( shadowCoord\.xy \+ vogelDiskSample\( \d, 5, phi \) \* radius, shadowCoord\.z \) \)\s*\+?\s*){5}\) \* 0\.2;/
  return chunk.replace(five, `shadow = 0.0;
				for ( int i = 0; i < ${TAPS}; i ++ ) shadow += texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( i, ${TAPS}, 0.7 ) * radius, shadowCoord.z ) );
				shadow /= ${TAPS}.0;`)
}
ShaderChunk.shadowmap_pars_fragment = softShadow(ShaderChunk.shadowmap_pars_fragment)
