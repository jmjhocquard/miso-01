// Collects the licence texts of everything the site delivers to a visitor.   run: node tools/licences.mjs   (npm run build does)
import { readFile, readdir, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const SITE = path.dirname(path.dirname(fileURLToPath(import.meta.url)))
const MODULES = path.join(SITE, 'node_modules')
const json = async (f) => JSON.parse(await readFile(f, 'utf8'))
const todo = Object.keys((await json(path.join(SITE, 'package.json'))).dependencies)
const seen = new Map()
while (todo.length) {
  const name = todo.pop()
  if (seen.has(name) || name.startsWith('@types/')) continue
  const p = await json(path.join(MODULES, name, 'package.json')).catch(() => null)
  if (!p) continue // an optional peer that is not installed
  seen.set(name, p)
  todo.push(...Object.keys(p.dependencies ?? {}))
}
for (const f of ['@fontsource/bagel-fat-one', '@fontsource-variable/bricolage-grotesque']) seen.set(f, await json(path.join(MODULES, f, 'package.json')))
let out = 'This site uses the following free software and typefaces. Thank you.\n'
for (const [name, p] of [...seen].sort(([a], [b]) => (a < b ? -1 : 1))) {
  const file = (await readdir(path.join(MODULES, name))).find((f) => /^licen[cs]e/i.test(f))
  const text = file ? await readFile(path.join(MODULES, name, file), 'utf8') : `Licence: ${p.license}. ${p.homepage ?? ''}`
  out += `\n${'-'.repeat(100)}\n${name} ${p.version} (${p.license})\n\n${text.trim()}\n`
}
out += `\n${'-'.repeat(100)}\nmeshoptimizer decoder, delivered with three.js (MIT)\n\n${(await readFile(path.join(MODULES, 'meshoptimizer/LICENSE.md'), 'utf8').catch(() => 'Copyright (c) 2016-2026, by Arseny Kapoulkine. MIT licence, https://github.com/zeux/meshoptimizer')).trim()}\n`
await writeFile(path.join(SITE, 'public/licences.txt'), out.replace(/\r\n/g, '\n'))
console.log([...seen.keys()].sort().join(', '))
