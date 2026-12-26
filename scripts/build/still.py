"""Large single frames: blender -b MASTER --python scripts/build/still.py -- OUTDIR SIZE clip:frame:turn[:lift[:size[:x,y,z]]] ..."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'anim')]
import bpy, model, look, puppet as P, clips
a = sys.argv[sys.argv.index('--') + 1:]; OUT, PX = a[0], int(a[1]); os.makedirs(OUT, exist_ok=True); s = bpy.context.scene; arm = bpy.data.objects['MISO rig']; cam = look.stage(s, '#E7DCC4'); look.engine(s, 'eevee', 24); done = {}
for q in a[2:]:
    n, f, *r = q.split(':'); c = clips.CLIPS[n]()
    if n not in done: done[n] = P.solve(c)[0]
    t = 'table' in (c.start, c.end); model.pose(arm, model.at(done[n], int(f))); bpy.context.view_layer.update()
    look.aim(cam, at=tuple(map(float, r[3].split(','))) if len(r) > 3 else (*P.TABLE[:2], .46) if t else (0, 0, .50), size=float(r[2]) if len(r) > 2 else 1.2, res=(PX, PX), turn=float(r[0]) if r else 8, lift=float(r[1]) if len(r) > 1 else 8); look.shot(os.path.join(OUT, f'{n}_{f}_{r[0] if r else 8}.png'))
