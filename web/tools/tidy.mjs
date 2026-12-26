// After the build: nothing that is only for the workshop goes out, and every file the pages name is there.   node tools/tidy.mjs
import { readFile, readdir, rm, stat } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
const DIST = path.join(path.dirname(path.dirname(fileURLToPath(import.meta.url))), 'dist'), BASE = '/miso-01/'
await rm(path.join(DIST, 'lab'), { recursive: true, force: true })
const files = (await readdir(DIST, { recursive: true, withFileTypes: true })).filter((f) => f.isFile()).map((f) => path.relative(DIST, path.join(f.parentPath, f.name)).split(path.sep).join('/')), have = new Set(files), missing = new Set()
let size = 0; for (const f of files) size += (await stat(path.join(DIST, f))).size
for (const f of files.filter((f) => /\.(html|css|js)$/.test(f))) {
  const s = await readFile(path.join(DIST, f), 'utf8')
  for (const m of s.matchAll(/["'(=, ](\/miso-01\/[^"'()\s,?#`$\\]*)/g)) { const p = m[1].slice(BASE.length), q = p === '' || p.endsWith('/') ? p + 'index.html' : p; if (!have.has(q) && !have.has(q + '/index.html') && /\.\w+$|\/$|^$/.test(p) && !files.some((g) => g.startsWith(p) && p.endsWith('/'))) missing.add(`${p} (in ${f})`) }
  if (/127\.0\.0\.1|localhost:4/.test(s)) missing.add('a local address in ' + f)
}
console.log('TIDY', files.length, 'files', (size / 1e6).toFixed(1), 'MB'); if (missing.size) { console.log('MISSING', [...missing].join(' | ')); process.exit(1) }
