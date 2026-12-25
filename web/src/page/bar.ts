/** The menu of a small window: a sheet that falls like a lid. On wide windows the same list stands in the bar. */
document.documentElement.dataset.awake = ''
const root = document.documentElement
const button = document.querySelector<HTMLButtonElement>('#menu-button')!
const menu = document.querySelector<HTMLElement>('#menu')!
function open(on: boolean, back = true) {
  if (on === root.classList.contains('menu')) return
  root.classList.toggle('menu', on)
  button.setAttribute('aria-expanded', String(on))
  button.textContent = on ? 'Close' : 'Menu'
  if (on) menu.querySelector('a')!.focus({ preventScroll: true })
  else if (back) button.focus({ preventScroll: true })
}
button.addEventListener('click', () => open(button.getAttribute('aria-expanded') !== 'true'))
addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && root.classList.contains('menu')) {
    e.stopImmediatePropagation()
    open(false)
  }
})
document.addEventListener('focusin', (e) => {
  if (root.classList.contains('menu') && !(e.target as Element).closest('#bar')) open(false, false)
})
menu.addEventListener('click', () => open(false, false))
matchMedia('(min-width: 641px)').addEventListener('change', () => open(false, false))
