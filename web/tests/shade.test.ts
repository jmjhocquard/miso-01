import { expect, it } from 'vitest'
import { ShaderChunk } from 'three'
import '../src/stage/shade'

it('the soft shadow has taken the place of the noisy one', () => {
  // when an update of three.js rewrites this function, the page still works, but the grain is back: look at it again
  expect(ShaderChunk.shadowmap_pars_fragment).toContain('i < 20')
  expect(ShaderChunk.shadowmap_pars_fragment).not.toContain('vogelDiskSample( 4, 5, phi )')
})
