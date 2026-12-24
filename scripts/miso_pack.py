"""MISO / 01 - carton: a lift-off lid box in 1.2 mm board. Olive base, cream lid, one half-lidded eye
cropped round the corner, large wordmark and a typeset side. Sized so the toy (0.93 H wide) really fits.
All print, lettering included, is drawn as distance fields on the unrolled walls. Executed by miso_build.py."""
BW, BD, BH, LID = .99, .66, .90, .195               # width, depth, base height, lid height (H)
RC, BOARD, GAP = .0085, .0067, .0036                # 1.5 mm corners, 1.2 mm board, 0.65 mm of air under the lid


def wall_path(w, d, rc, flats=7, arc=8):
    """Rounded rectangle from the back centre, round the viewer's left side, to the front and on. Points and arc length."""
    hw, hd = w / 2, d / 2
    P2 = [(0, hd)]
    prev = None
    for cx, cy, a0 in ((-hw + rc, hd - rc, .5), (-hw + rc, -hd + rc, 1.0), (hw - rc, -hd + rc, 1.5), (hw - rc, hd - rc, 2.0), (0, hd, None)):
        if a0 is None:
            c = [(0, hd)]
        else:
            c = [(cx + rc * math.cos(a), cy + rc * math.sin(a)) for a in np.linspace(a0 * math.pi, (a0 + .5) * math.pi, arc)]
        a_, b_ = np.array(P2[-1]), np.array(c[0])
        L_ = np.linalg.norm(b_ - a_)
        ts = [.0035 / L_] + list(np.linspace(0, 1, flats)[1:-1]) + [1 - .0035 / L_]       # guard loops keep the walls dead flat
        P2 += [tuple(a_ + (b_ - a_) * t) for t in ts] + c
    P2 = np.array(P2[:-1])
    c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([P2, P2[:1]]), axis=0), axis=1))])
    return P2, c


def board(name, w, d, rows, mat, core):
    """Sweeps a wall profile [(height, inset, is_cut_edge)] round the box and caps both ends."""
    xy, cu = wall_path(w, d, RC)
    n, per = len(xy), cu[-1]
    nr = np.roll(xy, -1, 0) - np.roll(xy, 1, 0)
    nr = np.stack([nr[:, 1], -nr[:, 0]], 1) / np.linalg.norm(nr, axis=1)[:, None]
    V = np.vstack([np.column_stack([xy - nr * ins, np.full(n, z)]) for z, ins, _ in rows])
    R, z0, z1 = len(rows), min(r_[0] for r_ in rows), max(r_[0] for r_ in rows)
    F = [(r_ * n + i, r_ * n + (i + 1) % n, (r_ + 1) * n + (i + 1) % n, (r_ + 1) * n + i) for r_ in range(R - 1) for i in range(n)]
    F += [tuple(range(n - 1, -1, -1)), tuple((R - 1) * n + i for i in range(n))]
    o = make(name, V, F, mat)
    C_TOY.objects.unlink(o)
    C_BOX.objects.link(o)
    me = o.data
    me.materials.append(core)
    uv = [(cu[i + a] / per, (rows[r_ + b][0] - z0) / (z1 - z0)) for r_ in range(R - 1) for i in range(n) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
    uv += [(.001, .999)] * (2 * n)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(uv, np.float32).ravel())
    cut = [r_ for r_ in range(R - 1) if rows[r_][2]]
    for r_ in cut:
        for i in range(n):
            me.polygons[r_ * n + i].material_index = 1
            me.polygons[r_ * n + i].use_smooth = False
    for p_ in me.polygons[-2:]:
        p_.use_smooth = False
    sharp = me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
    lev = {r_ * n + i: r_ for r_ in range(R) for i in range(n)}
    hard = {r_ for r_ in range(R) if r_ in (0, R - 1) or rows[r_][2] or rows[r_ - 1][2]}
    sharp.data.foreach_set('value', [lev[e_.vertices[0]] == lev[e_.vertices[1]] and lev[e_.vertices[0]] in hard for e_ in me.edges])
    return o, per


# ------------------------------------------------------------ original rounded monoline lettering
def arc_pts(cx, cy, rx, ry, a0, a1, n=20):
    return [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]


_P = [(0, 0), (0, 1), (.30, 1)] + arc_pts(.30, .73, .25, .27, 90, -90, 12) + [(0, .46)]
GL = {  # advance, strokes on a unit cap height
    'A': (.72, [[(0, 0), (.36, 1), (.72, 0)], [(.13, .34), (.59, .34)]]),
    'B': (.56, [[(0, 0), (0, 1), (.28, 1)] + arc_pts(.28, .755, .22, .245, 90, -90, 12) + [(0, .51)], [(.28, .51)] + arc_pts(.30, .255, .26, .255, 90, -90, 12) + [(0, 0)]]),
    'C': (.74, [arc_pts(.42, .5, .42, .5, 48, 312)]), 'D': (.68, [[(0, 0), (0, 1), (.24, 1)] + arc_pts(.24, .5, .44, .5, 90, -90) + [(0, 0)]]),
    'E': (.50, [[(.50, 1), (0, 1), (0, 0), (.50, 0)], [(0, .51), (.42, .51)]]), 'F': (.48, [[(.48, 1), (0, 1), (0, 0)], [(0, .51), (.40, .51)]]),
    'G': (.82, [arc_pts(.42, .5, .42, .5, 48, 335) + [(.82, .46), (.48, .46)]]), 'H': (.64, [[(0, 0), (0, 1)], [(.64, 0), (.64, 1)], [(0, .51), (.64, .51)]]),
    'I': (.0, [[(0, 0), (0, 1)]]), 'K': (.58, [[(0, 0), (0, 1)], [(.54, 1), (0, .42)], [(.17, .60), (.58, 0)]]), 'L': (.46, [[(0, 1), (0, 0), (.46, 0)]]),
    'M': (.86, [[(0, 0), (.03, 1), (.43, .28), (.83, 1), (.86, 0)]]), 'N': (.64, [[(0, 0), (0, 1), (.64, 0), (.64, 1)]]), 'O': (.84, [arc_pts(.42, .5, .42, .5, 0, 360, 36)]),
    'P': (.55, [_P]), 'R': (.56, [_P, [(.28, .46), (.56, 0)]]),
    'S': (.58, [arc_pts(.29, .745, .27, .255, 35, 270) + arc_pts(.29, .245, .29, .245, 90, -145)]), 'T': (.60, [[(0, 1), (.60, 1)], [(.30, 1), (.30, 0)]]),
    'U': (.62, [[(0, 1), (0, .32)] + arc_pts(.31, .31, .31, .31, 180, 360) + [(.62, 1)]]), 'V': (.72, [[(0, 1), (.36, 0), (.72, 1)]]),
    'W': (1.0, [[(0, 1), (.26, 0), (.50, .72), (.74, 0), (1, 1)]]), 'Y': (.64, [[(0, 1), (.32, .48), (.64, 1)], [(.32, .48), (.32, 0)]]),
    '0': (.62, [arc_pts(.31, .5, .31, .5, 0, 360, 32)]), '1': (.26, [[(0, .78), (.26, 1), (.26, 0)]]), '2': (.56, [arc_pts(.27, .73, .27, .27, 165, -38, 16) + [(0, 0), (.56, 0)]]),
    '6': (.56, [arc_pts(.28, .28, .28, .28, 0, 360, 28), [(.46, 1), (.14, .58), (.02, .36)]]), '8': (.56, [arc_pts(.28, .75, .23, .25, 0, 360, 24), arc_pts(.28, .26, .28, .26, 0, 360, 28)]),
    '/': (.42, [[(0, -.12), (.42, 1.12)]]), '.': (.0, [[(0, 0), (0, .01)]]), ' ': (.16, [])}


def text_width(text, h, gap=.30):
    return (sum(GL[c][0] + gap for c in text) - gap) * h


def lettering(q, text, x, z, h, gap=.30, w=.078, d=None):
    d = np.full(len(q), 1.0) if d is None else d
    for ch in text:
        adv, strokes = GL[ch]
        near = np.nonzero((np.abs(q[:, 0] - x - adv * h / 2) < adv * h / 2 + .02) & (q[:, 1] > z - .02 - .12 * h) & (q[:, 1] < z + .02 + 1.12 * h))[0]
        for st in strokes if len(near) else ():
            d[near] = np.minimum(d[near], G.polyline(q[near], np.array(st) * h + [x, z])[0] - w * h)
        x += (adv + gap) * h
    return d


# ------------------------------------------------------------ artwork, u = 0 at the front centre, corner at -BW/2
EC, ER = (-BW / 2 + .012, .485), .335                # the eye is cut by the corner


def eye_uv(q):
    a = math.radians(5)
    x, y = q[:, 0] - EC[0], q[:, 1] - EC[1]
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)


def bx_white(q):
    return np.hypot(*eye_uv(q)) - ER


def bx_iris(q):
    x, y = eye_uv(q)
    return G.smax(np.hypot(x - .050, y + .030) - .222, np.hypot(x, y) - ER + .004, .004)


def bx_pupil(q):
    x, y = eye_uv(q)
    return np.hypot(x - .050, y + .030) - .162


SIDE = [('MISO / 01', .032), ('GARLIC SPIRIT WITH LADLE', .0175), ('VINYL FIGURE / 18 CM', .0175), ('ONE BEAN INSIDE', .0175), ('NOT FOR SOUP', .0175)]


def bx_cream(q):
    """Catchlight, wordmark, side panel."""
    x, y = eye_uv(q)
    d = np.hypot(x + .035, y + .035) - .036
    h = .112
    right = BW / 2 - .085                          # margins: 8% of the face
    d = lettering(q, 'MISO', right - text_width('MISO', h), .205, h, d=d)
    d = lettering(q, '01', right - text_width('MISO', h), .118, .046, w=.095, d=d)
    x0, z = -BW / 2 - BD + .075, .215
    for t, h in SIDE:
        d = lettering(q, t, x0, z, h, gap=.36, w=.092, d=d)
        z -= .050 if h > .03 else .032
    return d


def bx_lid(q):
    x, y = eye_uv(q)
    return G.smax(np.hypot(x, y) - ER - .012, .030 - y, .010)


def bx_lash(q):
    x, y = eye_uv(q)
    return G.smax(np.abs(y - .036) - .0125, np.abs(x) - ER - .010, .012)


def bx_mark(q):
    k = .78
    line, soup = G.ladle_mark((q[:, 0] - .365) / k, (q[:, 1] - BH - .052) / k)
    return np.minimum(line, soup) * k


m_base = vinyl('PACK_Olive_Board', 'olive', [('map:PRINT_SleeveA:0', 'white', .42), ('map:PRINT_SleeveA:1', 'amber', .42), ('map:PRINT_SleeveA:2', 'ink', .36),
                                             ('map:PRINT_SleeveB:0', 'cream', .46), ('map:PRINT_SleeveB:1', 'orange', .46), ('map:PRINT_SleeveB:2', 'ink', .36)], rough=.58, sss=0)
m_lid = vinyl('PACK_Cream_Board', 'cream', [('map:PRINT_Lid:0', 'olive', .50)], rough=.60, sss=0)
m_core = vinyl('PACK_Board_Core', 'bean', rough=.85, sss=0)
box_e = bpy.data.objects.new('PACK_Carton', None)
C_BOX.objects.link(box_e)
box_e.empty_display_size = .2
e_ = .0016                                           # creased, not machined, edges
Z0L, WL, DL = BH - .040, BW + 2 * (GAP + BOARD), BD + 2 * (GAP + BOARD)
sleeve, PER = board('PACK_Base', BW, BD, [(0, .0062, 0), (.0062, 0, 0), (.30, 0, 0), (.60, 0, 0), (BH - e_, 0, 0), (BH, e_, 1), (BH, BOARD - e_, 1), (BH - e_, BOARD, 1),
                                         (BOARD, BOARD, 0)], m_base, m_core)               # open at the top: real walls and a floor
lid, PERL = board('PACK_Lid', WL, DL, [(BH + LID - BOARD, BOARD, 1), (Z0L, BOARD, 1), (Z0L, 0, 0), (Z0L + .08, 0, 0), (BH + LID - e_, 0, 0), (BH + LID, e_, 0)], m_lid, m_core)
pk = hashlib.sha1((open(os.path.join(ROOT, 'scripts', 'miso_pack.py'), encoding='utf8').read()
                   + repr(sorted(dep_key(G.ladle_mark).items()))).encode()).hexdigest()[:16]
for nm_, per_, z0_, z1_, fns_ in (('PRINT_SleeveA', PER, 0, BH, (bx_white, bx_iris, bx_pupil)), ('PRINT_SleeveB', PER, 0, BH, (bx_cream, bx_lid, bx_lash)),
                                  ('PRINT_Lid', PERL, Z0L, BH + LID, (bx_mark,))):
    W_ = 4096
    H_ = int(round(W_ * (z1_ - z0_) / per_))
    fn_ = os.path.join(CACHE, f'{nm_}_{pk}.npz')
    if os.path.exists(fn_):
        ch_ = list(np.load(fn_)['c'])
    else:
        gx, gy = np.meshgrid(((np.arange(W_) + .5) / W_ - .5) * per_, z0_ + (np.arange(H_) + .5) / H_ * (z1_ - z0_))
        q_ = np.stack([gx.ravel(), gy.ravel()], 1)
        with ThreadPoolExecutor(6) as ex:
            ch_ = [np.clip(np.concatenate(list(ex.map(f, np.array_split(q_, 24)))), -PR, PR).reshape(H_, W_).astype(np.float32) for f in fns_]
        np.savez_compressed(fn_, c=np.stack(ch_))
    write_image(nm_, W_, H_, ch_)
for o in (sleeve, lid):
    o.parent = box_e
box_e.parent = studio
box_e.location = (-1.06 * S, .98 * S, 0)
box_e.rotation_euler = (0, 0, math.radians(33))
