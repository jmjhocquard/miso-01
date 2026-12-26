/** The bar: goes away while one reads down, comes back on the way up. On small screens the menu covers the page. */
const nav = document.getElementById('nav')!
const button = document.getElementById('menu-button') as HTMLButtonElement
const menu = document.getElementById('menu')!
const small = matchMedia('(width < 48rem)')
document.documentElement.dataset.awake = ''

let last = scrollY
addEventListener('scroll', () => {
  const y = scrollY
  if (Math.abs(y - last) < 6) return
  const open = button.getAttribute('aria-expanded') === 'true'
  nav.classList.toggle('away', !open && y > last && y > innerHeight * 0.5)
  // past the first screen anything may lie under the name
  nav.classList.toggle('over', y > innerHeight * 0.5)
  last = y
}, { passive: true })

function set(open: boolean, focus = true) {
  button.setAttribute('aria-expanded', String(open))
  menu.classList.toggle('open', open)
  document.documentElement.style.overflow = open ? 'hidden' : ''
  // what lies under the menu cannot be reached while it is open
  for (const x of document.body.children) if (x !== nav && !(x instanceof HTMLScriptElement)) (x as HTMLElement).inert = open
  button.querySelector('.name')!.textContent = open ? 'Close' : 'Menu'
  if (focus) (open ? menu.querySelector('a')! : button).focus({ preventScroll: true })
}
button.addEventListener('click', () => set(button.getAttribute('aria-expanded') !== 'true'))
addEventListener('keydown', (e) => { if (e.key === 'Escape' && button.getAttribute('aria-expanded') === 'true') set(false) })
menu.addEventListener('click', (e) => {
  const a = (e.target as Element).closest('a')
  if (small.matches && a && a.pathname === location.pathname) {
    set(false)
    scrollTo({ top: 0 })
  }
})
small.addEventListener('change', () => { if (button.getAttribute('aria-expanded') === 'true') set(false, false) })
addEventListener('pageshow', (e) => { if (e.persisted && button.getAttribute('aria-expanded') === 'true') set(false, false) })
