"""MISO v3: armature, skin weights and controls, built from nothing.
CTRL_ what the animator moves, MCH_ hidden mechanisms, DEF_ the skeleton that deforms and is exported (hierarchy, 4 influences, no scale on parents).
Controls lie along +y, so their channels read as world axes. Guide: docs/RIG.md
"""
import math, bpy, numpy as np
from mathutils import Vector, Matrix, Quaternion
import skin, props, roll
from slosh import WALL, R as WALL_R
from skin import A, SHO, ELB, WRI, HX, HZ, FWD, UL, FL, AZ, SH_ROW, row, surf, EYES, BROTH, sstep, unit, at, _c, _l
SIDES = (('L', 1), ('R', -1)); fl = lambda p, s: Vector((p[0] * s, p[1], p[2])); PI = math.pi
ST = [.585, .660, .735, .815, .900, .985, 1.075, 1.165, skin.SEND]                                         # joints of the neck and stalk, as lengths on the centre line
BODY_P = Vector((0, 0, .19)); LEAN, _err = roll.fit(props.FOOT); assert _err < 1e-4
# lift that keeps the edge of the foot ring on the floor whichever way he leans; where the bowl goes while it rolls on that edge is solved in roll.py
_s = 'sqrt(max(0,1-pow(cos(a*.01745329)*cos(b*.01745329),2)))'; ROCK = f'({LEAN[0]:.5f}+({LEAN[1]:.5f}+{LEAN[2]:.5f}*{_s})*{_s})*{_s}'; assert len(ROCK) < 250      # Blender cuts a driver at 255 signs
FROOT = {1: ((.0540, .0208, .0006), (.0735, .0258, .0012), (.1010, .0326, 0)), 2: ((.0555, -.0004, .0006), (.0790, -.0003, .0012), (.1115, -.0002, 0)), 3: ((.0120, .0165, -.0035), (.0285, .0360, -.0070), (.0500, .0540, -.0115)), 4: ((.0535, -.0218, .0006), (.0705, -.0267, .0012), (.0950, -.0338, 0))}      # 1 to 4: first, middle, thumb, last
hw = lambda q: WRI + HX * q[0] + FWD * q[1] + HZ * q[2]
MOUTH = skin.surf(A(skin.col(2)), A(skin.row(-4)))

ROOT = surf(A(AZ), A(row(SH_ROW)))

def build_armature(scene):
    arm = bpy.data.objects.new('MISO_rig', bpy.data.armatures.new('MISO_rig')); scene.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); E = arm.data.edit_bones
    def bone(n, h, t=None, par=None, z=None, scale=False):
        b = E.new(n); b.head = Vector(h); b.tail = Vector(t) if t is not None else b.head + Vector((0, .05, 0)); b.use_deform = n.startswith('DEF_')
        if z is not None: b.align_roll(Vector(z))
        if par: b.parent = E[par]
        if not scale: b.inherit_scale = 'NONE'                                                             # squash never travels down a chain: glTF cannot store the shear
        return b
    C, D, M = 'CTRL_', 'DEF_', 'MCH_'
    bone(C + 'root', (0, 0, 0), (0, .12, 0)); bone(C + 'bowl', (0, 0, 0), None, C + 'root'); bone(M + 'rock', (0, 0, 0), None, C + 'root'); bone(M + 'bowl', (0, 0, 0), None, M + 'rock')
    bone(C + 'broth', (0, 0, BROTH), None, M + 'bowl'); bone(C + 'body', BODY_P, None, M + 'bowl'); bone(M + 'body', BODY_P, None, C + 'body', scale=True)
    bone(D + 'ground', (0, 0, 0), (0, .05, 0)); bone(D + 'bowl', (0, 0, 0), None, D + 'ground'); bone(D + 'broth', (0, 0, BROTH), None, D + 'bowl')
    bone(C + 'shore', (0, 0, BROTH), (0, .03, BROTH), M + 'bowl'); bone(D + 'shore', (0, 0, BROTH), None, D + 'bowl')                          # inner edge of the liquid: goes with the body
    for i, (_, a, r, *_x) in enumerate(props.FLOATS): p = (r * math.sin(math.radians(a)), -r * math.cos(math.radians(a)), BROTH); bone(f'{C}float_{i}', p, None, M + 'bowl'); bone(f'{D}float_{i}', p, None, D + 'bowl')
    e = Vector((math.sin(math.radians(-118)), -math.cos(math.radians(-118)), 0))
    for i, (r0, z0, r1, z1) in enumerate(((.3560, .312, .3850, .245), (.3850, .245, .385, .165)), 1):
        for K in (C, D): bone(f'{K}pod_{i}', e * r0 + Vector((0, 0, z0)), e * r1 + Vector((0, 0, z1)), (D + 'bowl' if K == D else M + 'bowl') if i == 1 else f'{K}pod_1', z=e)
    for i, (a, r) in enumerate(props.DROPS): p = (r * math.sin(a), -r * math.cos(a), BROTH - .040); bone(f'{C}drop_{i}', p, None, M + 'bowl'); bone(f'{D}drop_{i}', p, None, D + 'bowl')
    bone(D + 'body', BODY_P, None, D + 'bowl'); bone(D + 'bulb', BODY_P, None, D + 'body')
    J = [Vector(at(_c, s)) for s in ST]; par = {C: M + 'body', D: D + 'body'}
    bone(C + 'bend', J[0] + Vector((0, .10, 0)), J[0] + Vector((0, .17, 0)), M + 'body')
    for i in range(len(J) - 1):
        for K in (C, D): bone(f'{K}stalk_{i+1}', J[i], J[i + 1], par[K], z=(0, -1, 0)); par[K] = f'{K}stalk_{i+1}'
    tip = J[-1]
    for K in (C, D): bone(K + 'ladle', tip, None, par[K]); bone(K + 'bean', props.BEAN_C, None, K + 'ladle')
    bone(C + 'face', J[0] + Vector((0, -.32, 0)), None, M + 'body'); bone(C + 'gaze', (0, -1.1, .455), (0, -1.0, .455), C + 'root')
    for S, s in SIDES:
        ey = EYES[s]; c, n = Vector(ey.c), Vector(ey.n)
        bone(M + 'aim_' + S, c, c + Vector((0, -.07, 0)), M + 'body', z=(0, 0, 1)); bone(M + 'socket_' + S, c, None, M + 'body'); bone(D + 'socket_' + S, c, None, D + 'body'); bone(D + 'eye_' + S, c, c + Vector((0, -.07, 0)), D + 'body', z=(0, 0, 1))
        for lid in ('up', 'mid', 'lo'): bone(f'{M}lid_{lid}_{S}', c, c + n * .07, M + 'body', z=ey.y); bone(f'{D}lid_{lid}_{S}', c, c + n * .07, D + 'body', z=ey.y)
        bone(f'{M}gaze_{S}', fl((.330, -1.1, .455), s), None, C + 'gaze')
        sh, el, wr = (fl(p, s) for p in (SHO, ELB, WRI)); hx, hz = fl(HX, s), fl(HZ, s); up = Vector((0, 0, 1)); d0 = (el - sh).normalized(); back = sh - Vector((sh.x, sh.y, 0)).normalized() * .05
        nz = up - d0 * up.dot(d0); d1 = (wr - el).normalized(); nf = up - d1 * up.dot(d1)
        bone(C + 'shoulder_' + S, back, sh, M + 'body', z=up); bone(D + 'clav_' + S, back, sh, D + 'body', z=up)
        for tag, K in (('fk', C), ('ik', M), ('', M), ('def', D)):
            suf = ('_fk_' if tag == 'fk' else '_ik_' if tag == 'ik' else '_') + S; p0 = D + 'clav_' + S if K == D else C + 'shoulder_' + S
            bone(K + 'upper' + suf, sh, el, p0, z=nz); bone(K + 'fore' + suf, el, wr, K + 'upper' + suf, z=nf)
            if tag != 'ik': bone(K + 'hand' + suf, wr, wr + hx * .055, K + 'fore' + suf, z=hz)
        bone(D + 'delt_' + S, sh, sh + d0 * .05, D + 'clav_' + S, z=nz); bone(D + 'elbow_' + S, el, el + nz.normalized() * .05, D + 'upper_' + S, z=-d0); bone(D + 'twist_' + S, el.lerp(wr, .5), wr, D + 'fore_' + S, z=nf); bone(D + 'wrist_' + S, wr, wr + hx * .03, D + 'fore_' + S, z=hz)
        for par_, n_ in ((M + 'bowl', 'bowl'), (M + 'body', 'body'), (C + 'root', 'root')): bone(f'{M}hand_{n_}_{S}', wr, None, par_)
        bone(C + 'hand_ik_' + S, wr, None, None); bone(M + 'hand_tgt_' + S, wr, wr + hx * .055, C + 'hand_ik_' + S, z=hz); m_ = (wr - sh).normalized(); bend = (el - sh) - m_ * (el - sh).dot(m_); bone(C + 'elbow_' + S, el + bend.normalized() * .20, None, M + 'body')
        for f, pts in FROOT.items():
            P = [fl(hw(q), s) for q in pts]; zf = hz if f != 3 else (hz + fl(FWD, s) * .8 - hx * .4)
            for K in (C, D): bone(f'{K}f{f}a_{S}', P[0], P[1], f'{M if K == C else D}hand_{S}', z=zf); bone(f'{K}f{f}b_{S}', P[1], P[2], f'{K}f{f}a_{S}', z=zf)
    mp = Vector(MOUTH); mx = Vector(unit(np.cross([0, 0, 1.], skin.normal(A(skin.col(2)), A(skin.row(-4))))))
    bone(C + 'mouth', mp, None, M + 'body')
    for n, o in (('lip_up', Vector((0, 0, .003))), ('lip_lo', Vector((0, 0, -.003))), ('lip_a', mx * .0195), ('lip_b', -mx * .0195)):
        for K in (C, D): bone(K + n, mp + o, mp + o + Vector((0, .02, 0)), C + 'mouth' if K == C else D + 'body')
    bpy.ops.object.mode_set(mode='OBJECT'); return arm

PROPS = {'CTRL_bowl': dict(rock_x=(0, -20, 20), rock_y=(0, -20, 20)), 'CTRL_broth': {f'm{m}{p}': (0, -.03, .03) for m in range(1, 7) for p in 'cs'}, 'CTRL_face': dict(blink_L=(0, -1, 1), blink_R=(0, -1, 1), squint_L=(0, -1, 1), squint_R=(0, -1, 1), droop_L=(0, -15, 15), droop_R=(0, -15, 15), lids_follow=(.35, 0, 1), look=(1, 0, 1)),
         'CTRL_mouth': dict(open=(0, 0, 1), smile=(0, -1, 1), wide=(0, -1, 1))}
for S in 'LR': PROPS['CTRL_hand_ik_' + S] = dict(ik=(1, 0, 1), space=(0, 0, 2), curl_1=(0, -1, 1.25), curl_2=(0, -1, 1.25), spread=(0, -.3, 1), thumb=(0, -1, 1.5), oppose=(0, -1, 1))

def constrain(arm):
    P = arm.pose.bones
    for p in P: p.rotation_mode = 'XYZ'
    for b, ps in PROPS.items():
        for k, (d, lo, hi) in ps.items(): P[b][k] = float(d); P[b].id_properties_ui(k).update(min=lo, max=hi, soft_min=lo, soft_max=hi, default=float(d))
    def con(b, kind, sub=None, inf=1.0, **k):
        c = P[b].constraints.new(kind); c.influence = inf
        if sub: c.target = arm; c.subtarget = sub
        for a, v in k.items(): setattr(c, a, v)
        return c
    def drive(owner, path, expr, idx=-1, **var):
        f = owner.driver_add(path, idx) if idx >= 0 else owner.driver_add(path); d = f.driver; d.type = 'SCRIPTED'
        for n, dp in var.items():
            v = d.variables.new(); v.name = n
            if isinstance(dp, tuple): v.type = 'TRANSFORMS'; v.targets[0].id = arm; v.targets[0].bone_target, v.targets[0].transform_type = dp; v.targets[0].transform_space = 'LOCAL_SPACE'
            else: v.type = 'SINGLE_PROP'; v.targets[0].id = arm; v.targets[0].data_path = dp
        d.expression = expr; return f
    pr = lambda b, k: f'pose.bones["{b}"]["{k}"]'; copy = lambda d, m, scale=False: (con(d, 'COPY_LOCATION', m), con(d, 'COPY_ROTATION', m), scale and con(d, 'COPY_SCALE', m))
    # bowl: free move, plus a rock over the edge of the foot ring that never sinks into the floor
    copy('MCH_rock', 'CTRL_bowl'); P['CTRL_bowl'].rotation_mode = 'XYZ'
    for i, k in ((0, 'rock_x'), (1, 'rock_y')): drive(P['MCH_bowl'], 'rotation_euler', 'radians(a)', i, a=pr('CTRL_bowl', k))
    drive(P['MCH_bowl'], 'location', ROCK, 2, a=pr('CTRL_bowl', 'rock_x'), b=pr('CTRL_bowl', 'rock_y'))
    copy('DEF_bowl', 'MCH_bowl'); copy('DEF_broth', 'CTRL_broth'); copy('DEF_shore', 'CTRL_shore', True)
    for i in (0, 1): drive(P['DEF_broth'], 'scale', f'1+{WALL / WALL_R:.4f}*z', i, z=('CTRL_broth', 'LOC_Z'))      # the wall leans out: a higher surface is a wider one
    for i in range(len(props.FLOATS)): copy(f'DEF_float_{i}', f'CTRL_float_{i}')
    for i in (1, 2): copy(f'DEF_pod_{i}', f'CTRL_pod_{i}')
    for i in range(len(props.DROPS)): copy(f'DEF_drop_{i}', f'CTRL_drop_{i}')
    for i in (0, 1): drive(P['MCH_body'], 'scale', '1/sqrt(max(z,0.3))', i, z=('CTRL_body', 'SCALE_Z'))                          # squash keeps its volume
    copy('DEF_body', 'CTRL_body'); copy('DEF_bulb', 'CTRL_body'); con('DEF_bulb', 'COPY_SCALE', 'MCH_body')
    n = len(ST) - 1
    for i in range(1, n + 1):
        con(f'CTRL_stalk_{i}', 'COPY_ROTATION', 'CTRL_bend', 1 / n, mix_mode='BEFORE', owner_space='LOCAL', target_space='LOCAL_OWNER_ORIENT'); copy(f'DEF_stalk_{i}', f'CTRL_stalk_{i}')
    con('CTRL_bend', 'LIMIT_ROTATION', owner_space='LOCAL', use_limit_y=True, min_y=math.radians(-90), max_y=math.radians(45), use_transform_limit=True)      # beyond this the ladle would enter the bulb
    copy('DEF_ladle', 'CTRL_ladle'); copy('DEF_bean', 'CTRL_bean')
    for S, s in SIDES:
        f = 'CTRL_face'; aim, up, lo = 'MCH_aim_' + S, 'MCH_lid_up_' + S, 'MCH_lid_lo_' + S; close = EYES[s].close
        con(aim, 'DAMPED_TRACK', 'MCH_gaze_' + S, track_axis='TRACK_Y'); c = con(aim, 'LIMIT_ROTATION', owner_space='LOCAL', use_limit_x=True, min_x=math.radians(-20), max_x=math.radians(20), use_limit_z=True, min_z=math.radians(-26), max_z=math.radians(26)); drive(P[aim].constraints[0], 'influence', 'a', a=pr(f, 'look')); copy('DEF_eye_' + S, aim); copy('DEF_socket_' + S, 'MCH_socket_' + S)
        sq = f'{.62 * close:.3f}*max(q,0)+{.35 * close:.3f}*min(q,0)*(1-max(b,0))'; drive(P[lo], 'rotation_euler', f'radians({sq})', 0, q=pr(f, 'squint_' + S), b=pr(f, 'blink_' + S))
        drive(P[up], 'rotation_euler', f'g*pitch*(1-max(b,0))-radians(({1.03 * close:.3f}-({sq}))*max(b,0)+{.85 * close:.3f}*min(b,0))', 0, b=pr(f, 'blink_' + S), q=pr(f, 'squint_' + S), g=pr(f, 'lids_follow'), pitch=('DEF_eye_' + S, 'ROT_X')); drive(P[up], 'rotation_euler', f'radians(a*{s})', 1, a=pr(f, 'droop_' + S))
        con('MCH_lid_mid_' + S, 'COPY_ROTATION', up, .5)                                                     # half way: keeps the skin on the ball while the lid travels
        for l in ('up', 'mid', 'lo'): copy(f'DEF_lid_{l}_{S}', f'MCH_lid_{l}_{S}')
        # arm
        h = 'CTRL_hand_ik_' + S; sp = con(h, 'ARMATURE'); 
        for i, n_ in enumerate(('bowl', 'body', 'root')): t = sp.targets.new(); t.target = arm; t.subtarget = f'MCH_hand_{n_}_{S}'; drive(t, 'weight', f'max(0,1-abs(a-{i}))', a=pr(h, 'space'))
        P[h].rotation_mode = 'QUATERNION'; k = con('MCH_fore_ik_' + S, 'IK', h, pole_target=arm, pole_subtarget='CTRL_elbow_' + S, chain_count=2, use_stretch=False); k.pole_angle = 0
        for b in ('upper', 'fore'):
            con(f'MCH_{b}_{S}', 'COPY_TRANSFORMS', f'CTRL_{b}_fk_{S}'); drive(con(f'MCH_{b}_{S}', 'COPY_TRANSFORMS', f'MCH_{b}_ik_{S}'), 'influence', 'a', a=pr(h, 'ik')); copy(f'DEF_{b}_{S}', f'MCH_{b}_{S}')
        con('MCH_hand_' + S, 'COPY_ROTATION', 'CTRL_hand_fk_' + S); drive(con('MCH_hand_' + S, 'COPY_ROTATION', 'MCH_hand_tgt_' + S), 'influence', 'a', a=pr(h, 'ik')); copy('DEF_hand_' + S, 'MCH_hand_' + S); copy('DEF_clav_' + S, 'CTRL_shoulder_' + S)
        con('DEF_delt_' + S, 'COPY_ROTATION', 'DEF_upper_' + S, .5, owner_space='LOCAL', target_space='LOCAL_OWNER_ORIENT', mix_mode='ADD')          # the root of the arm turns half way: shoulder without a hinge
        con('DEF_elbow_' + S, 'COPY_ROTATION', 'DEF_fore_' + S, .5, owner_space='LOCAL', target_space='LOCAL_OWNER_ORIENT', mix_mode='ADD')
        con('DEF_wrist_' + S, 'COPY_ROTATION', 'DEF_hand_' + S, .5, owner_space='LOCAL', target_space='LOCAL_OWNER_ORIENT', mix_mode='ADD')
        con('DEF_twist_' + S, 'COPY_ROTATION', 'DEF_hand_' + S, .5, use_x=False, use_z=False, owner_space='LOCAL', target_space='LOCAL_OWNER_ORIENT', mix_mode='ADD')
        for f_ in FROOT:
            for j in 'ab': copy(f'DEF_f{f_}{j}_{S}', f'CTRL_f{f_}{j}_{S}')
        h = 'CTRL_hand_ik_' + S
        for f_, e, v in ((1, 'a', dict(a=pr(h, 'curl_1'))), (2, '(a+b)/2', dict(a=pr(h, 'curl_1'), b=pr(h, 'curl_2'))), (4, 'a', dict(a=pr(h, 'curl_2'))), (3, 'a', dict(a=pr(h, 'thumb')))):      # the middle finger goes between its neighbours
            for j, g in (('a', 38 if f_ != 3 else 30), ('b', 52 if f_ != 3 else 40)):
                c = con(f'CTRL_f{f_}{j}_{S}', 'TRANSFORM', 'CTRL_root', owner_space='LOCAL', target_space='LOCAL', map_to='ROTATION', mix_mode_rot='AFTER')      # constant source: only the offset below matters
                drive(c, 'to_min_x_rot', f'radians(-{g}*({e}))', **v); drive(c, 'to_max_x_rot', f'radians(-{g}*({e}))', **v)
                if j == 'a' and f_ != 2: k2, g2 = ('oppose', -34 * s) if f_ == 3 else ('spread', (17 if f_ == 1 else -17) * -s); drive(c, 'to_min_z_rot', f'radians({g2}*a)', a=pr(h, k2)); drive(c, 'to_max_z_rot', f'radians({g2}*a)', a=pr(h, k2))
    m = 'CTRL_mouth'
    for n_ in ('lip_up', 'lip_lo', 'lip_a', 'lip_b'): copy('DEF_' + n_, 'CTRL_' + n_)
    for n_, x, z in (('lip_up', '0', '.0045*o+.0025*o*o-.0006*m'), ('lip_lo', '0', '-.0130*o-.0130*o*o-.0022*m'), ('lip_a', '.0055*w-.0030*o+.0030*abs(m)', '.0088*m-.003*o'), ('lip_b', '-.0055*w+.0030*o-.0030*abs(m)', '.0088*m-.003*o')):
        c = con('CTRL_' + n_, 'TRANSFORM', 'CTRL_root', owner_space='LOCAL', target_space='LOCAL', map_to='LOCATION'); v = dict(o=pr(m, 'open'), m=pr(m, 'smile'), w=pr(m, 'wide'))
        for ax, e in (('x', x), ('z', z)):
            use = {k: q for k, q in v.items() if k in e.replace('max', '')}
            if use: drive(c, f'to_min_{ax}', e, **use); drive(c, f'to_max_{ax}', e, **use)
def set_poles(arm):
    """Finds the pole angle that leaves the rest pose alone, by measurement: coarse scan, then halving steps."""
    upd = bpy.context.view_layer.update; dev = {}
    for S, _ in SIDES:
        k = next(c for c in arm.pose.bones['MCH_fore_ik_' + S].constraints if c.type == 'IK'); b = arm.pose.bones['MCH_fore_ik_' + S]; r = arm.data.bones['MCH_fore_ik_' + S].head_local
        def err(a): k.pole_angle = a; arm.update_tag(); upd(); return (b.head - r).length
        a = min((math.radians(d) for d in range(-180, 180, 10)), key=err); h = math.radians(5)
        while h > 1e-5: a = min((a - h, a, a + h), key=err); h /= 2
        dev[S] = err(a)
    return dev

# ------------------------------------------------------------------ weights, computed from the fields of the cages
def skin_weights(V, F):
    n = len(V); W = {}; side = np.where(F['arm'] > 0, 1, np.where(F['arm'] < 0, -1, 0)); add = lambda k, w: W.__setitem__(k, W.get(k, 0) + w); one = np.ones(n); s = F['s_line']; bulb = F['bulb'] > 0
    body = one.copy(); mid = A(ST); chain = np.zeros((n, len(ST))); x = np.clip(np.interp(s, A([.558, *(mid[:-1] + mid[1:]) / 2]), np.arange(len(ST))), 0, len(ST) - 1); i = np.floor(x).astype(int); u = x - i; u = u * u * (3 - 2 * u); r = np.arange(n)
    chain[r, i] += 1 - u; chain[r, np.minimum(i + 1, len(ST) - 1)] += u; chain = np.where(bulb[:, None], chain, 0); chain[~bulb, 0] = 1
    for sd, S in ((1, 'L'), (-1, 'R')):
        m = side == sd; ar = np.where(m, np.where(F['digit'] > 0, UL + FL + .07, F['arm_s']), 0); root = np.where(m, F['root'], 0); q = V * A([sd, 1, 1]); d = np.linalg.norm(q - ROOT, axis=1); near = np.where(bulb & (V[:, 0] * sd > 0), .50 * (1 - sstep(.045, .155, d)), 0); arm_w = np.where(m, 1 - .50 * root, 0)
        t_ = sstep(.010, .086, ar); clav = np.where(m, arm_w * (1 - t_) ** 2, near * .65); delt = np.where(m, arm_w * 2 * t_ * (1 - t_), near * .35); rest = np.where(m, arm_w * t_ ** 2, 0)              # body, collar, half-way joint, arm: four steps over a third of the arm
        e1 = sstep(UL - .027, UL + .030, ar); el = .46 * np.maximum(0, 1 - np.abs(ar - UL) / .027) ** 1.2; tw = sstep(UL + .026, UL + .068, ar); hd = sstep(UL + FL - .034, UL + FL + .024, ar) * m; wb = .46 * np.maximum(0, 1 - np.abs(ar - UL - FL) / .030) ** 1.2 * (F['digit'] == 0) * m
        dg = np.where(m, F['digit'], 0); fing = np.zeros(n); fw = {}
        for f in FROOT:
            on = dg == f; a = np.where(on, sstep(-.05, .30, F['ds']) if f != 3 else sstep(-.12, .34, F['ds']), 0); b = np.where(on, sstep(.36, .62, F['ds']), 0); fw[f] = (a * (1 - b), a * b); fing += a
        hand = np.where(dg > 0, 1.0, hd); web = np.where(m, F['web'], 0)
        add('DEF_clav_' + S, clav); add('DEF_delt_' + S, delt); add('DEF_upper_' + S, rest * (1 - e1) * (1 - el) * (1 - hand)); add('DEF_elbow_' + S, rest * el * (1 - hand)); add('DEF_fore_' + S, rest * e1 * (1 - tw) * (1 - el) * (1 - hand)); add('DEF_twist_' + S, rest * e1 * tw * (1 - el) * (1 - hand)); add('DEF_hand_' + S, rest * hand * (1 - fing))
        for k in ('fore', 'twist', 'hand'): k = f'DEF_{k}_{S}'; W[k] = W[k] * (1 - wb)
        add('DEF_wrist_' + S, rest * wb)
        for f in FROOT: add(f'DEF_f{f}a_{S}', rest * fw[f][0]); add(f'DEF_f{f}b_{S}', rest * fw[f][1])
        body = body - np.where(m, arm_w, near)
        w = np.where(F['eye'] == sd, F['lid_lo'], 0); add('DEF_lid_lo_' + S, w); body = body - w; w = np.where(F['eye'] == sd, F['lid_up'], 0); a, b = np.clip(2 * w, 0, 1), np.clip(2 * w - 1, 0, 1); add('DEF_lid_mid_' + S, a - b); add('DEF_lid_up_' + S, b); body = body - a
    sp, sn = np.maximum(F['lip_side'], 0), np.maximum(-F['lip_side'], 0); k = 1 - F['lip_side'] ** 2; most = 1 - np.abs(F['lip_side'])                                  # full towards the corners, so that an open mouth is round and not a kite
    for nme, w in (('lip_a', sp), ('lip_b', sn), ('lip_up', np.minimum(F['lip_up'] * k, most)), ('lip_lo', np.minimum(F['lip_lo'] * k, most))): add('DEF_' + nme, w); body = body - w
    body = np.maximum(body, 0); near_eye = {S: 1 - sstep(.074, .118, np.linalg.norm(V - EYES[sd].p, axis=1)) for S, sd in SIDES}; tot = np.maximum(sum(near_eye.values()), 1)
    for S in near_eye: add('DEF_socket_' + S, body * chain[:, 0] * near_eye[S] / tot)                       # the socket does not squash, so the ball never meets the skin
    stem = np.where(bulb, 1 - sstep(.086, .150, s), 0); add('DEF_bowl', body * chain[:, 0] * stem); add('DEF_bulb', body * chain[:, 0] * (1 - stem) * (1 - sum(near_eye.values()) / tot))      # the stem stands on the floor of the bowl
    for j in range(1, len(ST)): add(f'DEF_stalk_{j}', body * chain[:, j])
    return W
def prop_weights(name, V, F):
    n = len(V); one = np.ones(n)
    if name == 'broth':
        return {'DEF_broth': 1 - F['shore'], 'DEF_shore': F['shore']}
    if name == 'garnish': return {f'DEF_float_{i}': (F['piece'] == i) * 1. for i in range(len(props.FLOATS))}
    if name == 'pod': a, b = sstep(.30, .42, F['t']), sstep(.52, .72, F['t']); return {'DEF_bowl': 1 - a, 'DEF_pod_1': a * (1 - b), 'DEF_pod_2': a * b}
    if name == 'drops': return {f'DEF_drop_{i}': (F['drop'] == i) * 1. for i in range(len(props.DROPS))}
    return {{'bowl': 'DEF_bowl', 'ladle': 'DEF_ladle', 'stub': 'DEF_ladle', 'bean': 'DEF_bean', 'lash': 'DEF_stalk_%d' % (len(ST) - 1)}[name]: one}
def bind(ob, arm, W):
    M = np.stack(list(W.values()), 1); names = list(W); o = np.argsort(-M, 1); 
    for i in range(M.shape[0]): M[i, o[i, 4:]] = 0
    M = np.maximum(M, 0); M[M < 1e-3] = 0; M /= M.sum(1, keepdims=True)
    for j, k in enumerate(names):
        idx = np.where(M[:, j] > 0)[0]
        if len(idx): g = ob.vertex_groups.new(name=k); [g.add([int(i)], float(M[i, j]), 'REPLACE') for i in idx]
    ob.parent = arm; m = ob.modifiers.new('Armature', 'ARMATURE'); m.object = arm; return m
def finish(arm):
    """Collections, shapes and locks: what the animator sees, and only the channels with a meaning."""
    A_ = arm.data; cols = {n: A_.collections.new(n) for n in ('Main', 'Body', 'Face', 'Arms', 'Fingers', 'Mechanism', 'Deform')}; cols['Mechanism'].is_visible = cols['Deform'].is_visible = False; P = arm.pose.bones; shapes = {}
    def shape(kind):
        if kind not in shapes:
            me = bpy.data.meshes.new('WGT_' + kind); k = 24; ring = lambda ax: [tuple(np.roll([0, math.cos(2 * PI * i / k), math.sin(2 * PI * i / k)], ax)) for i in range(k)]
            v = {'ring': ring(1), 'ball': ring(0) + ring(1) + ring(2), 'box': [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]}[kind]; e = [(0, 1), (0, 2), (0, 4), (1, 3), (1, 5), (2, 3), (2, 6), (3, 7), (4, 5), (4, 6), (5, 7), (6, 7)] if kind == 'box' else [(j * k + i, j * k + (i + 1) % k) for j in range(len(v) // k) for i in range(k)]
            me.from_pydata(v, e, []); shapes[kind] = bpy.data.objects.new('WGT_' + kind, me); shapes[kind].use_fake_user = True
        return shapes[kind]
    size = dict(root=.42, bowl=.34, broth=.27, body=.24, bend=.05, face=.05, gaze=.05, mouth=.022, ladle=.06, bean=.04)
    for p in P:
        n = p.name; col = 'Mechanism' if n[:4] == 'MCH_' else 'Deform' if n[:4] == 'DEF_' else 'Main' if n[5:] in ('root', 'bowl', 'broth', 'body') else 'Face' if any(k in n for k in ('face', 'gaze', 'lip', 'mouth')) else 'Fingers' if n[5] == 'f' and n[6].isdigit() else 'Arms' if any(k in n for k in ('hand', 'elbow', 'upper', 'fore', 'shoulder')) else 'Body'; cols[col].assign(p.bone)
        if n[:4] != 'CTRL': continue
        k = n[5:]; p.custom_shape = shape('ring' if k in ('root', 'bowl', 'broth', 'body') or 'stalk' in k or '_fk' in k else 'box' if 'hand' in k else 'ball'); p.use_custom_shape_bone_size = False; z = size.get(k, .032 if 'hand' in k else .030 if 'stalk' in k or '_fk' in k else .012 if n[5] == 'f' or 'lip' in k else .022); p.custom_shape_scale_xyz = (z, z, z)
        if k != 'body' and k != 'root': p.lock_scale = (True,) * 3
        if k == 'body': p.lock_scale = (True, True, False)
        if any(q in k for q in ('_fk_', 'stalk', 'pod')) or (n[5] == 'f' and n[6].isdigit()): p.lock_location = (True,) * 3
        if k in ('gaze', 'bend') or 'elbow' in k or 'lip' in k: p.lock_rotation = (k != 'bend',) * 3; p.lock_location = (k == 'bend',) * 3
        if k == 'face': p.lock_location = p.lock_rotation = (True,) * 3
