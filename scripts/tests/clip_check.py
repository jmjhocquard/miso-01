"""Every frame of every clip, measured on the posed meshes. blender -b scripts/blend/miso_v3.blend --python scripts/tests/clip_check.py -- clip[,clip]
Limits: arms may press at most .0065 into the bowl wall (a dent, 1 mm on the toy), nothing else may touch it (his stem stands on the floor of the bowl and is left out below the seam); the bean never enters the ladle or the bowl; the broth never leaves the bowl;
what floats stays between skin and wall; the foot ring neither sinks nor slides nor hangs in the air unless he jumps; eyes never pierce the lids; first and last frame equal the first frame of Soak."""
import sys, os; sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build')]
import bpy, numpy as np, anim, clips, props, skin, textures
from mathutils import Vector
from mathutils.bvhtree import BVHTree
arm = bpy.data.objects['MISO_rig']; O = bpy.data.objects; s = bpy.context.scene; top = max(range(len(props.SEC)), key=lambda i: props.SEC[i][1]); wall_in = [q for q in props.SEC[top + 1:] if q[1] > .10][::-1]
for o in O:
    for m in o.modifiers:
        if m.type == 'SUBSURF': m.levels = 1
def mesh(n): e = O[n].evaluated_get(bpy.context.evaluated_depsgraph_get()).data; V = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get('co', V); return V.reshape(-1, 3).astype(float), e
def field(e, n): v = np.empty(len(e.vertices), np.float32); e.attributes[n].data.foreach_get('value', v); return v
import arms as arms_
def local(P, bone): m = arm.pose.bones[bone].matrix @ arm.data.bones[bone].matrix_local.inverted(); return (np.c_[P, np.ones(len(P))] @ np.array(m.inverted()).T)[:, :3]
def wall(P, bone, sec, fr=None):
    q = local(P, bone)
    if fr: q = ((q - props.LC) @ np.array(props.rot('Y', props.LTILT))) / props.LS
    return textures.polygon(np.hypot(q[:, 0], q[:, 1]), q[:, 2], sec, 0) * (fr or 1)
def pose(c, f): anim.assign(arm, bpy.data.actions[c]) if arm.animation_data is None or arm.animation_data.action != bpy.data.actions[c] else None; s.frame_set(f)
KEY = ('skin', 'ladle', 'bean', 'bowl', 'pod', 'eye_L', 'eye_R', 'broth', 'garnish', 'drops'); pose('Soak', 0); home = {n: mesh(n)[0] for n in KEY}; _, e0 = mesh('skin'); arms = field(e0, 'arm_s') > 0; stem = (field(e0, 's_line') <= .0905) & ~arms; total = 0
for c in sys.argv[sys.argv.index('--') + 1].split(','):
    n, K, _ = clips.CLIPS[c](); worst = {}; ring0 = None; bzk = K.get('bz', [(0, 0), (n, 0)])
    def note(k, v, f, bad): w = worst.setdefault(k, [v, f, 0]); (v > w[0]) and w.__setitem__(slice(0, 2), [v, f]); w[2] += bool(bad)
    for f in range(0, n + 1):
        pose(c, f); V, e = mesh('skin'); d = wall(V, 'DEF_bowl', props.SEC); a = float(d[arms].max()); note('arm in bowl', a, f, a > .0065); b = float(d[~arms & ~stem].max()); note('bulb in bowl', b, f, b > 0)
        B, _ = mesh('bean'); x = float(wall(B, 'DEF_ladle', props.LSEC, props.LS).max()); note('bean in ladle', x, f, x > .0010); x = float(wall(B, 'DEF_bowl', props.SEC).max()); note('bean in bowl', x, f, x > 0)
        W, _ = mesh('broth'); q = local(W, 'DEF_bowl'); r = np.hypot(q[:, 0], q[:, 1]); x = float((r - np.interp(q[:, 2], [p[1] for p in wall_in], [p[0] for p in wall_in])).max()); note('broth in wall', x, f, x > .0100); x = float(q[:, 2].max() - (props.RIM - .003)); note('broth over rim', x, f, x > 0); G, _ = mesh('drops'); g = local(G, 'DEF_bowl'); g = G[g[:, 2] > skin.BROTH + .012]; x = float(wall(g, 'DEF_bowl', props.SEC).max()) if len(g) else -1.; note('drop in bowl', x, f, x > 0)
        L, _ = mesh('ladle'); t = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(p.vertices) for p in e.polygons])
        def inside(P):
            m = -9.
            for p in P: h, nn, _, dist = t.find_nearest(p); m = max(m, -dist if (h is None or (np.array(p) - np.array(h)) @ np.array(nn) > 0) else dist)
            return m
        x = inside(L[::9]); note('ladle in bulb', x, f, x > 0); x = inside(B[::3]); note('bean in skin', x, f, x > .0030); x = inside(g[::5]) if len(g) else -1.; note('drop in skin', x, f, x > 0)
        G, _ = mesh('garnish'); x = float(wall(G, 'DEF_bowl', props.SEC).max()); note('piece in wall', x, f, x > .0015); x = inside(G[::4]); note('piece in skin', x, f, x > .0045)
        G, _ = mesh('bowl'); z = float(G[:, 2].min()); jump = float(anim.value(bzk, f)); note('ring under floor', -z, f, z < -.0006); note('ring in the air', z - jump, f, z - jump > .0008); low = G[:, 2] < z + .0004; prev = ring0; ring0 = (G, low, jump)
        if prev is not None and jump < 2e-4 and prev[2] < 2e-4: k = prev[1] & low; x = float(np.linalg.norm((G - prev[0])[k].mean(0)[:2])) if k.any() else 0; note('ring slides', x, f, x > .0010)
        for S in 'LR': j = [np.array(arm.pose.bones[k + S].matrix.translation) for k in ('DEF_upper_', 'DEF_fore_', 'DEF_hand_')]; x = -arms_.clear(*j, lambda q: local(q, 'MCH_body')); note('arm in body', x, f, x > -.0060)          # the middle line of the arm stays outside the skin
        for S in 'LR':
            ec = np.array(arm.pose.bones['DEF_eye_' + S].matrix.translation); sd = 1 if S == 'L' else -1; k = np.linalg.norm(V - ec, axis=1) < skin.ER + .0045; k &= (V - ec) @ (arm.pose.bones['DEF_socket_' + S].matrix.to_3x3() @ (arm.data.bones['DEF_socket_' + S].matrix_local.to_3x3().inverted() @ Vector(skin.EYES[sd].n))) > .05; x = float((skin.ER - np.linalg.norm((V - ec)[k], axis=1)).max()) if k.any() else -1; note('eye through lid', x, f, x > .0004)
        if f in (0, n): x = max(float(np.abs(mesh(k)[0] - home[k]).max()) for k in KEY); note('start and end', x, f, x > .0002)
    bad = sum(w[2] for w in worst.values()); total += bad; print('CLIP', c, 'PASS' if not bad else 'FAIL', {k: (round(w[0], 4), 'f%d' % w[1], w[2]) for k, w in worst.items() if w[2]} if bad else '', '| all', {k: round(w[0], 4) for k, w in worst.items()}, flush=True)
print('RESULT', 'PASS' if not total else f'FAIL {total}')
