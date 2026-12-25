"""Poses the exported model in plain numpy, without Blender: every clip, every frame, every part, in the axes of Blender (x to his left hand, y to the back, z up)."""
import json, struct, numpy as np
TYPE = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; N = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)
B = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])                                        # glTF to Blender
def trs(t, q, s):
    x, y, z, w = q; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]); m = np.eye(4); m[:3, :3] = R * np.asarray(s); m[:3, 3] = t; return m
class Model:
    def __init__(m, path):
        b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; m.g = g = json.loads(b[20:20 + n]); m.bin = b[28 + n:]; m.nodes = g['nodes']; m.name = {x.get('name'): i for i, x in enumerate(m.nodes)}; m.up = {c: i for i, x in enumerate(m.nodes) for c in x.get('children', [])}
        sk = g['skins'][0]; m.joints = sk['joints']; m.ibm = m.read(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float); m.index = {m.nodes[j]['name']: i for i, j in enumerate(m.joints)}; m.parts = {}
        for x in m.nodes:
            if 'mesh' not in x: continue
            P = [], [], [], []; base = 0
            for p in g['meshes'][x['mesh']]['primitives']:
                a = p['attributes']; v = m.read(a['POSITION']).astype(float); w = m.read(a['WEIGHTS_0']).astype(float); w /= w.sum(1, keepdims=True); P[0].append(v); P[1].append(m.read(a['JOINTS_0']).astype(int)); P[2].append(w); P[3].append(m.read(p['indices']).reshape(-1, 3).astype(int) + base); base += len(v)
            m.parts[x['name']] = [np.concatenate(q) for q in P]
        m.clips = {}
        for a in g['animations']: m.clips[a['name']] = [(c['target']['node'], c['target']['path'], m.read(a['samplers'][c['sampler']]['input']).ravel(), m.read(a['samplers'][c['sampler']]['output']).astype(float), a['samplers'][c['sampler']].get('interpolation', 'LINEAR')) for c in a['channels']]
    def read(m, i):
        a = m.g['accessors'][i]; v = m.g['bufferViews'][a['bufferView']]; t = TYPE[a['componentType']]; n = N[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0); sz = np.dtype(t).itemsize * n
        r = np.frombuffer(m.bin, t, a['count'] * n, o).reshape(-1, n) if st in (0, sz) else np.stack([np.frombuffer(m.bin, t, n, o + k * st) for k in range(a['count'])])
        return r / np.iinfo(t).max if a.get('normalized') else r
    def pose(m, clip, frame, fps=24):
        loc = [[np.array(x.get('translation', (0, 0, 0)), float), np.array(x.get('rotation', (0, 0, 0, 1)), float), np.array(x.get('scale', (1, 1, 1)), float)] for x in m.nodes]; t = frame / fps
        for node, path, T, V, how in m.clips[clip]:
            i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 1)); j = min(i + 1, len(T) - 1); k = 0 if how == 'STEP' or T[j] == T[i] else min(max((t - T[i]) / (T[j] - T[i]), 0), 1); a, b = V[i], V[j]
            if path == 'rotation': b = -b if a @ b < 0 else b; q = a + (b - a) * k; loc[node][1] = q / np.linalg.norm(q)
            elif path in ('translation', 'scale'): loc[node][0 if path == 'translation' else 2] = a + (b - a) * k
        W = {}
        def world(i):
            if i not in W: x = trs(*loc[i]); W[i] = world(m.up[i]) @ x if i in m.up else x
            return W[i]
        m.W = np.stack([world(j) for j in m.joints]); m.D = m.W @ m.ibm; return m
    def mesh(m, part):
        v, j, w, _ = m.parts[part]; h = np.c_[v, np.ones(len(v))]; return np.einsum('vk,vkab,vb->va', w, m.D[j], h)[:, :3] @ B[:3, :3].T
    def local(m, P, bone): return (np.c_[P @ B[:3, :3], np.ones(len(P))] @ np.linalg.inv(m.D[m.index[bone]]).T)[:, :3] @ B[:3, :3].T
    def joint(m, bone): return B[:3, :3] @ m.W[m.index[bone]][:3, 3]
    def share(m, part, names): v, j, w, _ = m.parts[part]; k = np.isin(j, [i for n, i in m.index.items() if any(q in n for q in names)]); return (w * k).sum(1)
