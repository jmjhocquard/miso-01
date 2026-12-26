"""Contact sheets of clips: blender -b MASTER --python scripts/build/sheet.py -- OUTDIR SHOTS SIZE clip ...   Each clip gives SHOTS frames from the front and SHOTS from three quarters behind or the side."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'anim')]
import bpy, numpy as np
import model, look, puppet as P, clips
a = sys.argv[sys.argv.index('--') + 1:]; OUT, K, PX, names = a[0], int(a[1]), int(a[2]), a[3:]; os.makedirs(OUT, exist_ok=True); s = bpy.context.scene; arm = bpy.data.objects['MISO rig']; cam = look.stage(s, '#E7DCC4'); look.engine(s, 'eevee', 6)
for n in names or clips.CLIPS:
    c = clips.CLIPS[n](); out, rep = P.solve(c); fr = np.linspace(0, c.n, K + 1).round().astype(int)[:-1] if c.loop else np.linspace(0, c.n, K).round().astype(int); t = 'table' in (c.start, c.end)
    at, size = ((0, 0, .50), 1.16) if not t else ((-.40, -.15, .50), 1.95) if c.start != c.end or n in ('PeekIn',) else ((*P.TABLE[:2], .46), 1.22)
    for i in fr:
        model.pose(arm, model.at(out, int(i))); bpy.context.view_layer.update()
        for v, q in (('a', dict(turn=8, lift=8)), ('b', dict(turn=62, lift=14))): look.aim(cam, at=at, size=size, res=(PX, PX), **q); look.shot(os.path.join(OUT, f'{n}_{v}_{i:03d}.png'))
