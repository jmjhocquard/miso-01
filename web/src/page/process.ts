import { once, tinted } from './tint'
tinted([...document.querySelectorAll<HTMLElement>('.chapter')], { bg: '#efe6d2', ink: '#20140f' })
once('.plate, .curves', (el) => el.classList.add(el.classList.contains('plate') ? 'open' : 'seen'))
// layers: a lid falls from one to the next
const text = document.querySelector<HTMLElement>('#layer-text')!
const layers = [...document.querySelectorAll<HTMLImageElement>('[data-layer]')]
const pick = (r: HTMLInputElement) => {
  text.textContent = r.dataset.text!
  for (const l of layers) {
    const on = l.dataset.layer === r.value
    l.classList.toggle('was', !on && l.classList.contains('on'))
    l.classList.toggle('on', on)
  }
}
// the other layers come when the page is done with itself, or as soon as somebody reaches for them
const fetchAll = () => layers.forEach((l) => (l.loading = 'eager'))
const thrifty = (navigator as { connection?: { saveData?: boolean } }).connection?.saveData === true
document.querySelector('.layers-pick')!.addEventListener('pointerover', fetchAll, { once: true })
if (thrifty) document.querySelector('.layers-pick')!.addEventListener('focusin', fetchAll, { once: true })
else if (document.readyState === 'complete') fetchAll()
else addEventListener('load', fetchAll, { once: true })
document.querySelectorAll<HTMLInputElement>('input[name=layer]').forEach((r) => {
  r.addEventListener('change', () => pick(r))
  if (r.checked) pick(r)
})
for (const c of document.querySelectorAll<HTMLElement>('.compare')) {
  const r = c.querySelector('input')!
  const cut = () => c.style.setProperty('--cut', `${r.value}%`)
  r.addEventListener('input', cut)
  cut()
}
