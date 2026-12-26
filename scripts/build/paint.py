"""MISO v4, what is painted on him, as fields over the rest form: the dipped glaze with its drips, blush, warmth, the inside of the mouth."""
import math
import numpy as np
import form
from form import A, unit, EYES, ARM_A
from fields import sstep, smin, sellip
RANGE = .024                                                    # the picture of the edge stores -RANGE .. RANGE
def around(P):
    """Bearing (degrees), length on the axis and radius there for points of bulb and stalk."""
    s = P[:, 2].copy(); hi = np.where(s > .37)[0]; C, L = form._c[::5], form._l[::5]
    for i in range(0, len(hi), 40000): k = hi[i:i + 40000]; s[k] = L[((P[k][:, None] - C[None]) ** 2).sum(2).argmin(1)]
    for _ in range(3): c = form.at(form._c, s[hi]); T = unit(form.at(form._T, s[hi])); s[hi] += ((P[hi] - c) * T).sum(1) * .9
    w = sstep(.38, .60, P[:, 2]); s = np.where(P[:, 2] < .62, P[:, 2] + (s - P[:, 2]) * w, s)                # the axis starts to lean here: from heights to lengths without a step
    d = P - form.at(form._c, s); return np.degrees(np.arctan2((d * unit(form.at(form._X, s))).sum(1), (d * unit(form.at(form._F, s))).sum(1))), s, np.linalg.norm(d, axis=1)
DRIPS = [(-17.5, .425, .0315), (60, .500, .0205), (100, .548, .0160), (137, .470, .0215), (176, .530, .0170), (-146, .440, .0230), (-104, .535, .0165), (-68, .492, .0190), (24, .572, .0130)]      # bearing, how far down, half width
def glaze(P):
    """Distance to the edge of the red glaze, positive inside. He was dipped head first: a cap that ran down in drips. The longest drip met his right eye and went round it."""
    az, s, r = around(P); top = s - (.590 + form.UP + .010 * np.sin(np.radians(3 * az + 20))); d = top
    for a, z, w in DRIPS: x = np.radians((az - a + 180) % 360 - 180) * r; y = np.maximum(z + form.UP - s, 0); d = -smin(-d, -(w * (1 + .30 * sstep(.02, .0, s - z - form.UP)) - np.hypot(x, y)), .034)
    e = EYES[-1]; q = e.local(P); ring = -sellip(np.c_[q[:, 0] + .0060, np.zeros(len(q)), q[:, 2] - .0060], (0, 0, 0), (.0690, 1., .0800), 2.1); d = np.where(P[:, 1] < 0, -smin(-d, -np.where(np.abs(q[:, 1]) < .10, ring, -9.), .030), d); return d
def spots(P, pts): return np.max([np.exp(-(np.linalg.norm((P - A(p)) / A(k), axis=1)) ** 2) * v for p, k, v in pts], 0)
def blush(P, arm=None):
    pts = []
    for s in (1, -1):
        c = form.surf(A(44. * s), A(form.u_at(.325 + form.UP))); pts.append((c, (.036, .050, .026), 1.))
        w = (form.WRI) * A([s, 1, 1]); M = form.HAND * A([s, 1, 1])[:, None]
        for q, v in (((.0840, .0415, 0), .75), ((.0930, -.0005, 0), .75), ((.0800, -.0430, 0), .75), ((.0370, .0600, -.0105), .7)): pts.append((w + M @ A(q), (.017, .017, .017), v))
        o_ = unit(form.ELB - (form.SHO + form.WRI) / 2); pts.append(((form.bent(form.SHO, unit(form.ELB - form.SHO), unit(form.WRI - form.ELB), form.UL, form.FL, .5)[0] + o_ * .034) * A([s, 1, 1]), (.026, .026, .026), .32))
        for x, y, h in form.TOES: q = form.FOOT_C + form.rot('Z', form.FOOT_TURN) @ A([x, y * 1.10, h]); pts.append((q * A([s, 1, 1]), (.018, .018, .017), .70))
    return np.clip(spots(P, pts), 0, 1)
def warmth(P):
    """Deeper and warmer where the light does not get and between the cloves."""
    az, s, r = around(P); return np.clip(.55 * (1 - sstep(.07, .24, s)) + 9. * form.cloves(az, s) * (np.hypot(P[:, 0], P[:, 1]) < .30) + .18 * sstep(.42, .56, s) * (s < .75), 0, 1)
def fibre(P):
    """Fine lines that run down from the neck, as on the skin of garlic."""
    az, s, r = around(P); a = np.radians(az); w = np.zeros(len(P))
    for k, p, v in ((23, .4, .5), (41, 1.9, .35), (67, 4.1, .25), (97, 2.2, .2)): w += v * np.sin(k * a + p + 1.3 * np.sin(s * 9 + p) + 2.1 * np.sin(2 * a + p))
    return w * sstep(.30, .52, s) * (.4 + .6 * sstep(.36, .60, s))
