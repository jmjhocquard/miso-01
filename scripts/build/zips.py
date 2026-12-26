"""The files people can take away, their sizes and their checksums: python scripts/build/zips.py
Before it: actions.py (Blender file), pack.mjs whole (GLB), plates.py (pictures), sheet.mjs (character sheet)."""
import os, json, zipfile, hashlib, shutil, sys, tempfile, getpass
from compression import zstd
V4 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(V4); P = lambda *a: os.path.join(V4, *a); OUT = P('release', 'out'); os.makedirs(OUT, exist_ok=True)
eds = json.load(open(P('data', 'editions.json'), encoding='utf8')); TERMS = os.path.join(ROOT, 'LICENSE-ARTWORK.md')
HEAD = 'MISO / 01, version 4.0.0\nhttps://jmjhocquard.github.io/miso-01/\n\n'; FOOT = '\nTerms: LICENSE-ARTWORK.md in this folder. Open it, study it, render it for yourself. Do not publish or sell it without permission.\n'
def plain(to, d):
    """A picture without the notes Blender writes into it (file name, date, render time); and no file with a private name leaves this computer."""
    if to.endswith('.png'):
        out, i = [d[:8]], 8
        while i < len(d):
            n = int.from_bytes(d[i:i + 4], 'big') + 12; d[i + 4:i + 8] in (b'tEXt', b'zTXt', b'iTXt', b'tIME', b'eXIf') or out.append(d[i:i + n]); i += n
        d = b''.join(out)
    assert not to.endswith(('.png', '.glb', '.txt', '.md')) or all(k not in d.lower() for k in (getpass.getuser().lower().encode(), b':\\users', b':/users')), 'a private name or path in ' + to
    return d
def pack(name, files, about):
    f = os.path.join(OUT, name); top = name[:-4]
    with zipfile.ZipFile(f, 'w') as z:
        def add(to, data): i = zipfile.ZipInfo(f'{top}/{to}', (2026, 12, 26, 0, 0, 0)); i.external_attr = 0o644 << 16; i.create_system = 3; z.writestr(i, data, zipfile.ZIP_STORED if to.endswith(('.png', '.glb', '.blend')) else zipfile.ZIP_DEFLATED)
        add('READ ME.txt', (HEAD + about + '\n' + FOOT).encode()); add('LICENSE-ARTWORK.md', open(TERMS, 'rb').read())
        for to, src in files: assert os.path.getsize(src) > 1000, src; add(to, plain(to, open(src, 'rb').read()))
def cleaned(src):
    """Blender writes down where the file and its pictures lay on this computer. Every such text is blanked, byte for byte; the packed pictures do not need it."""
    raw = open(src, 'rb').read(); d = bytearray(zstd.decompress(raw) if raw[:4] == b'\x28\xb5\x2f\xfd' else raw); n = 0; home = os.path.expanduser('~')
    for start in {q for p in (ROOT, home, tempfile.gettempdir()) for q in (p, p.replace('\\', '/'))}:
        key = start.encode(); i = d.find(key)
        while i >= 0:
            e = d.find(0, i); assert 0 < e - i < 1100, i; d[i:e] = bytes(e - i); n += 1; i = d.find(key, i + 1)
    assert getpass.getuser().lower().encode() not in bytes(d).lower(), 'a private name is left in the scene'
    to = src[:-6] + '-clean.blend'; open(to, 'wb').write(zstd.compress(bytes(d), 12)); print('paths cleared in the scene:', n); return to
shutil.copyfile(P('release', 'parts', 'miso-01.glb'), os.path.join(OUT, 'miso-01.glb')); blend = cleaned(P('release', 'parts', 'miso-01.blend'))
pack('miso-01-blender.zip', [('miso-01.blend', blend)], 'miso-01.blend opens in Blender 5.3 or newer. Everything is inside, pictures included.\nEvery move is an action of the skeleton "MISO rig". How to pose him by hand stands in the text "READ ME" inside the file.')
pack('miso-01-bowls.zip', [(f'miso-bowl-{e["id"]}.glb', P('release', 'parts', 'bowls', f'miso-bowl-{e["id"]}.glb')) for e in eds], 'Eight bowls, each a glTF 2.0 file with its pictures inside, in real size (13.7 cm across).\n\n' + '\n'.join(f'{e["name"]}: {e["line"]} {e["make"]}.' for e in eds))
KIND = dict(base='colour', nrm='relief (normal map, green up)', orm='red: open to the sky, green: rough, blue: gloss of the skin or metal of a bowl')
pack('miso-01-textures.zip', [(f'skin_{k}.png', P('textures', f'skin_{k}.png')) for k in KIND] + [(f'bowl_{e["id"]}_{k}.png', P('textures', 'bowls', f'{e["id"]}_{k}.png')) for e in eds for k in KIND], 'The painted surfaces of MISO and of the eight bowls.\n\n' + '\n'.join(f'_{k}: {v}' for k, v in KIND.items()))
pack('miso-01-wallpapers.zip', [('miso-hello-3840x2160.png', P('plates', 'wide.png')), ('miso-night-1440x3120.png', P('plates', 'tall.png')), ('miso-shelf-3200x1200.png', P('plates', 'shelf.png'))], 'One for a wide screen, one for a phone, one for a very wide screen.')
PICS = ['bath', 'soup', 'bean', 'mark', 'feet', 'seam', 'rope'] + [f'cup_{e["id"]}' for e in eds] + [f'sheet_{n}' for n in ('front', 'three', 'side', 'back')]
pack('miso-01-pictures.zip', [(n.replace('cup_', 'bowl_').replace('sheet_', 'miso_') + '.png', P('plates', n + '.png')) for n in PICS], 'Nineteen pictures from Blender: details, the eight bowls, and MISO from four sides.')
names = ['miso-01.glb', 'miso-01-blender.zip', 'miso-01-bowls.zip', 'miso-01-textures.zip', 'miso-01-wallpapers.zip', 'miso-01-pictures.zip', 'miso-01-sheet.png']; facts = {}
for n in names:
    f = os.path.join(OUT, n)
    if not os.path.exists(f): sys.exit('missing ' + n)
    if not n.endswith('.zip'): d = plain(n, open(f, 'rb').read()); open(f, 'wb').write(d)
    facts[n] = dict(bytes=os.path.getsize(f), sha256=hashlib.sha256(open(f, 'rb').read()).hexdigest()); print(n, round(facts[n]['bytes'] / 1e6, 1), 'MB')
shutil.copyfile(TERMS, os.path.join(OUT, 'LICENSE-ARTWORK.md'))
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', newline='\n').write(''.join(f'{v["sha256"]}  {n}\n' for n, v in facts.items())); json.dump(facts, open(os.path.join(ROOT, 'web', 'src', 'data', 'take.json'), 'w', newline='\n'), indent=1)
print('left over in the folder:', sorted(set(os.listdir(OUT)) - set(names) - {'SHA256SUMS.txt', 'LICENSE-ARTWORK.md'}))
