"""Keys, springs and accelerations of the clips. Pure numpy, no Blender."""
import math
import numpy as np
A = np.asarray
SUB, FPS = 8, 24
class Loop(list): """Keys of a clip that repeats."""
def tangents(ks):
    """Slopes of the keys: flat where the value turns or rests, harmonic mean elsewhere, so nothing overshoots by itself."""
    t, v = A([k[0] for k in ks]), A([k[1] for k in ks]); m = np.zeros(len(ks))
    if isinstance(ks, Loop) and len(ks) > 2: a, b = (v[-1] - v[-2]) / (t[-1] - t[-2]), (v[1] - v[0]) / (t[1] - t[0]); m[0] = m[-1] = 0 if a * b <= 0 else 2 * a * b / (a + b)      # a loop passes through its seam
    for i in range(1, len(ks) - 1): a, b = (v[i] - v[i - 1]) / (t[i] - t[i - 1]), (v[i + 1] - v[i]) / (t[i + 1] - t[i]); m[i] = 0 if a * b <= 0 else 2 * a * b / (a + b)
    return t, v, m
def value(ks, f):
    t, v, m = tangents(ks); f = np.clip(np.asarray(f, float), t[0], t[-1]); i = np.clip(np.searchsorted(t, f, 'right') - 1, 0, len(t) - 2); h = t[i + 1] - t[i]; u = (f - t[i]) / h
    return (2 * u ** 3 - 3 * u * u + 1) * v[i] + (u ** 3 - 2 * u * u + u) * h * m[i] + (3 * u * u - 2 * u ** 3) * v[i + 1] + (u ** 3 - u * u) * h * m[i + 1]
def spring(force, hz, damp):
    """Response of a mass on a spring, sampled SUB times a frame. force in units per second squared."""
    w, dt, x, v, out = 2 * math.pi * hz, 1 / FPS / SUB, 0., 0., np.empty(len(force))
    for i, a in enumerate(force): v += (a - w * w * x - 2 * damp * w * v) * dt; x += v * dt; out[i] = x
    return out
def acc(x, lim): a = np.gradient(np.gradient(x)) * (FPS * SUB) ** 2; k = np.hanning(SUB + 1); return np.clip(np.convolve(np.pad(a, SUB // 2, mode='edge'), k / k.sum(), 'valid'), -lim, lim)
