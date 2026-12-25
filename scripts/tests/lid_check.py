"""Does the eyeball stay behind the skin? Looks along the gaze at every lid position and counts skin points of the lids that lie inside the ball.
blender -b scripts/blend/wip.blend --python scripts/tests/lid_check.py"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build'))
import bpy, numpy as np, pose, skin
t = pose.Toy(); ob = bpy.data.objects['skin']; bad = 0
for blink in (-1, -.5, 0, .25, .5, .75, 1):
    for squint in (-1, 0, .5, 1):
        t.neutral(); t.set('face', blink_L=blink, blink_R=blink, squint_L=squint, squint_R=squint, lids_follow=0); t.arm.update_tag(); bpy.context.view_layer.update(); e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); V = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); r = []
        for s in (1, -1): y = skin.EYES[s]; d = V - y.c; out = d @ y.n; near = (np.linalg.norm(d - out[:, None] * y.n, axis=1) < .062) & (out > .045); r.append(float((np.linalg.norm(d[near], axis=1) - skin.ER).min()))
        ok = min(r) > -.0002; bad += not ok; print('LID blink %+.2f squint %+.2f' % (blink, squint), 'smallest clearance %.5f %.5f' % tuple(r), '' if ok else 'POKES')
print('RESULT', 'PASS' if not bad else f'FAIL {bad}')
