"""Writes src/ui/lettering.ts: the wordmark and the ladle mark as SVG paths, taken from the strokes printed on the carton (scripts/miso_pack.py)."""
import math, os, re
import numpy as np
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
src = open(os.path.join(root, 'scripts', 'miso_pack.py'), encoding='utf8').read()
ns = {'math': math, 'np': np}
exec(src[src.index('def arc_pts'):src.index('def text_width')], ns)
GL, H = ns['GL'], 100


def word(text, gap=.30):
    x, d = 0, []
    for ch in text:
        if ch == ' ':
            x += .5
            continue
        adv, strokes = GL[ch]
        for s in strokes:
            d.append('M' + 'L'.join(f'{(x + a) * H:.1f} {(1 - b) * H:.1f}' for a, b in s))
        x += adv + gap
    return ''.join(d), round((x - gap) * H, 1)


out = ['// Written by tools/lettering.py from the strokes printed on the carton. Do not edit.']
for name, text in (('WORD', 'MISO'), ('NUMBER', '01')):
    d, w = word(text)
    out.append(f"export const {name} = {{ width: {w}, height: {H}, d: '{d}' }}")
open(os.path.join(root, 'web', 'src', 'ui', 'lettering.ts'), 'w', encoding='utf8').write('\n'.join(out) + '\n')
