/** The colour behind him. A change falls like an eyelid; going back up the page lifts the lid again. */
export class Ground {
  private el: HTMLElement
  private now = ''
  get colour() {
    return this.now
  }
  constructor(el: HTMLElement) {
    this.el = el
  }
  to(ground: string, type: string, cut = false) {
    if (ground === this.now) return
    const before = this.now
    this.now = ground
    const root = document.documentElement.style
    root.setProperty('--ground', ground)
    root.setProperty('--type', type)
    document.querySelector('meta[name=theme-color]')?.setAttribute('content', ground)
    const s = this.el.style
    // the colour that was on its way counts as arrived: an interrupted lid never shows a third colour
    s.setProperty('--under', before || ground)
    s.setProperty('--over', ground)
    this.el.classList.remove('falls')
    if (cut || !before) {
      s.setProperty('--under', ground)
      return
    }
    void this.el.offsetWidth
    this.el.classList.add('falls')
  }
  level(x: number) {
    this.el.style.setProperty('--level', x.toFixed(3))
    // by lantern light every ground is dark, also the pale ones: the words turn light with it
    document.documentElement.classList.toggle('dim', x < 0.6)
  }
}
