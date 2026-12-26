"""MISO v4, everything he does. Each clip has a reason, an anticipation, the action, what it does to the broth, the ladle and the bean, and a way back to rest.
Read beside puppet.py. Frames are 1/24 s. bath: he stands in the bowl; table: he stands beside it; bed: he sleeps on the edge of the bowl."""
import math
import numpy as np
from puppet import Clip, HOME, TABLE, FOOT0, rimhold, at_, face_of, rz, rad, A
import form
from puppet import onbody
CLIPS = {}
def clip(name, n, cat, line, start='bath', end=None, loop=False):
    def deco(fn):
        def make(): c = Clip(name, n, start, end, loop, cat, line); fn(c); return c
        CLIPS[name] = make; make.info = dict(name=name, n=n, cat=cat, line=line, start=start, end=end or start, loop=loop); return make
    return deco
def beat(c, f, a=.05, t=5): return c.k('sq', f - t, 1, f, 1 - a, f + t, 1 + a * .5, f + 2 * t, 1)
def jump(c, f, T, to=None, dip=.13, tuck=.6, ant=7, land=1., wet=0.):
    """Crouch, push off the toes, fly, land and give. ant: frames of crouching before."""
    c.k('sq', f - ant, 1, f - 2, 1 - dip, f + 1, 1 + dip * .75, f + T * .5, 1.01, f + T - 1, 1 + dip * .45, f + T + 2, 1 - dip * land, f + T + 6, 1 + dip * .22, f + T + 10, 1).k('pz', f - ant, 0, f - 3, -.012, f, .024, f + T * .5, 0).k('tuck', f, 0, f + T * .45, tuck, f + T, 0)
    for S in 'LR': c.k(S + 'p', f - 2, 0, f, 26, f + 3, 30, f + T - 1, 0)
    c.move(f, f + T, c.pos if to is None else to, 'jump'); c.event(f + T, 'land', power=T / 12)
    if wet: c.splash(f, wet * .5, (0, -.27)); c.splash(f + T, wet, (0, -.27))
    return c
def walk(c, f, n, path, T=9, first='L', h=.034, sway=5.5, bob=.012):
    """n steps along path(share) -> x, y, yaw. The foot lands ahead of him, then his weight goes over it before the other one lifts."""
    hx, hy = c.pos[0], c.pos[1]; go = lambda k: .5 * k * k if k < 1 else k - .5 if k < n - 1 else n - 1 - .5 * (n - k) ** 2      # he gathers way with the first step and loses it with the last
    pt = lambda k: path(go(min(float(n), max(0., k))) / (n - 1))
    for k in range(2 * n + 1): x, y, w = pt(k / 2); c.k('X', f + k * T / 2, x - hx).k('Y', f + k * T / 2, y - hy).k('yaw', f + k * T / 2, w)
    S = first
    for k in range(n):
        s = 1 if S == 'L' else -1; a = f + k * T; x, y, w = pt(k + 1); x2, y2, w2 = pt(k + 1.55); d = rz(rad(w)).T @ A([x2 - x, y2 - y, 0]); c.step(S, a, T, d[0], d[1], (w + w2) / 2, h); c.k('side', a + T * .4, -s * sway).k('px', a + T * .4, -s * .012).k('pz', a, -bob * .6, a + T * .5, bob).k('ct', a + T * .5, s * 4); S = 'R' if S == 'L' else 'L'
    e = f + n * T; x, y, w = path(1.); c.step(S, e, T, 0, 0, w, h * .8); c.k('side', e + 3, 0).k('px', e + 3, 0).k('pz', e, -bob * .8, e + 5, 0).k('ct', e + 3, 0); return e + T
def turn_to(c, f, w0, w1, n=4, T=7, first=None):
    """Turns on the spot with small steps."""
    x, y = c.pos[0], c.pos[1]; first = first or ('L' if w1 > w0 else 'R'); return walk(c, f, n, lambda u: (x, y, w0 + (w1 - w0) * u), T, first, h=.024, sway=3.5, bob=.006)
def swing(c, f0, f1, T=9, first='L', amp=.05):
    """Arms that swing against the legs."""
    s = 1 if first == 'L' else -1; k = 0
    for f in range(f0, f1, T): c.arm('L', f, 'side', T, p=A([.290, -.105 + s * amp, .165])); c.arm('R', f, 'side', T, p=A([.290, -.105 - s * amp, .165])); s = -s
    return c
PALM = dict(side='L', o=(.041, 0, -.0632))
def bean_to_hand(c, f, then='hold'):
    """The stalk bows, the ladle tips and the bean rolls into his left palm."""
    c.arm('L', f, 'offer', 9, p=A([.200, -.258, .270])); c.ladle(f, (.282, -.262, .416), 11, 'chest', (-.05, 0, 1.)); c.ladle(f + 11, (.276, -.272, .406), 5, 'chest', (-.62, -.35, .70)); c.bean(f + 14, 'fly', spin=5.).bean(f + 18, 'hand', **PALM); c.look(f + 2, 24, -16, 4); c.ladle(f + 18, None, 14); c.arm('L', f + 18, then, 9); return f + 18
def lift(c, f):
    """The ladle rises in front of him, past the arm that he holds aside, and only then goes home."""
    c.ladle(f, (.262, -.268, .560), 9, 'chest').ladle(f + 9, None, 11); return c
def bean_to_right(c, f):
    """The ladle comes round to the front and tips the bean into his right hand; he holds the left arm out to the side, where the ladle has room."""
    c.arm('R', f, 'offer', 10, p=A([.110, -.284, .254])); c.ladle(f, (.006, -.342, .386), 12, 'chest', (-.05, 0, 1.)); c.ladle(f + 12, (.000, -.344, .377), 5, 'chest', (-.62, -.20, .74)); c.bean(f + 15, 'fly', spin=5.).bean(f + 19, 'hand', side='R', o=(.041, 0, -.0632)); c.look(f + 2, -4, -20, 4); c.ladle(f + 19, (.060, -.336, .470), 9, 'chest'); c.arm('R', f + 19, 'hold', 9); c.arm('L', f + 6, at_('chest', (.340, -.018, .306), (.96, -.02, -.06), (.06, .02, .99), 'relax'), 14); return f + 19
def bean_to_ladle(c, f):
    """He holds the bean up, the ladle comes and takes it."""
    c.arm('L', f, 'offer', 8, p=A([.205, -.262, .290])); c.ladle(f - 2, (.336, -.296, .322), 11, 'chest', (-.10, -.05, 1.)); c.look(f, 26, -12, 4); c.arm('L', f + 7, 'offer', 6, p=A([.206, -.258, .372]), f=A([.40, -.84, .10]), b=A([-.55, -.20, -.80])); c.bean(f + 12, 'fly', spin=6.).bean(f + 19, 'ladle').arm('L', f + 14, 'offer', 7, p=A([.180, -.262, .306])); c.ladle(f + 27, None, 14); return f + 27
def dip(c, f, x, y, z=.255, t=10): c.ladle(f, (x, y, z), t, 'bowl'); return c
def back(c, *f, x=0., y=.062, low=-.022):
    """Makes room in the bowl for the ladle: he moves a little back."""
    a, b = f; c.k('py', a, 0, a + 9, y, b, y, b + 10, 0).k('px', a, 0, a + 9, x, b, x, b + 10, 0).k('pz', a, 0, a + 11, low, b, low, b + 9, 0); return c
def bean_back(c, f):
    """He tosses the bean from his left hand up into the resting ladle."""
    c.arm('L', f, 'offer', 8, p=A([.205, -.262, .290])).arm('L', f + 10, 'catch', 5, 'out', p=A([.225, -.240, .350])); c.bean(f + 12, 'fly', spin=8.).bean(f + 23, 'ladle'); c.arm('L', f + 16, 'rim', 13); return c
def bean_over(c, f):
    """He tosses the bean from his right hand, past his own face, up into the resting ladle."""
    c.arm('R', f, 'offer', 8, p=A([.194, -.262, .300])).arm('R', f + 10, 'catch', 5, 'out', p=A([.215, -.246, .350])); c.bean(f + 12, 'fly', spin=9.).bean(f + 26, 'ladle').look(f + 4, -22, -8, 5).look(f + 12, 26, 20, 9); c.arm('R', f + 17, 'rim_front', 14); return c
DIP = lambda th=44., z=.295, r=.224: (r * math.sin(rad(th)), -r * math.cos(rad(th)), z)      # where the ladle fits between him and the wall
# ================================================================== everyday
@clip('Soak', 144, 'everyday', 'Nothing to do, and he does it well.', loop=True)
def _(c): c.k('cs', 0, 0, 36, 2.2, 108, -2.2, 144, 0).k('ct', 0, 0, 40, 3, 100, -2, 144, 0).look(14, 14, -16, 6).look(62, -18, -8, 6).look(112, 0, 0, 7).blink(15, 63, 67, 113).face(30, 'soft', 14).face(104, 'calm', 10)
@clip('LookAround', 116, 'everyday', 'Left, right, and up: the bean is still there.')
def _(c): c.look(6, 30, 2, 4).k('tw', 6, 0, 18, 13, 36, 13, 50, -14, 68, -14, 84, 7, 100, 7, 113, 0).k('cs', 8, 0, 20, 4, 38, 4, 52, -4, 68, -4, 84, 6).blink(6, 38, 72, 104).look(38, -32, 3, 5).look(72, 28, 26, 5).k('cf', 70, 0, 86, -9, 98, -9, 110, 0).face(8, 'open', 5).face(80, 'smile', 5).face(100, 'soft', 6).look(102, 0, 0, 5).face(110, 'calm', 5)
@clip('Poke', 126, 'everyday', 'A ring of leek drifts past. He has to touch it.')
def _(c):
    c.kick(2, 1, -.10, .05).look(8, -6, -30, 5).blink(8).face(10, 'open', 5).k('cf', 10, 0, 26, 9, 84, 8, 104, 0).k('ct', 10, 0, 24, -6, 84, -4, 104, 0); over = at_('bowl', (.168, -.262, .402), (-.30, -.30, -.90), (.10, -.95, .15), 'point', (.7, .2, .5)); c.arm('R', 20, over, 12).arm('R', 40, over, 4, 'in', p=A([.162, -.268, .376])).arm('R', 45, over, 6, p=A([.178, -.272, .398])).event(44, 'ripple', power=.35, at=(-.058, -.285)).kick(44, 1, .30, -.16)
    c.face(45, 'surprise', 3).look(47, 12, -30, 6).face(56, 'joy', 6).arm('R', 60, over, 6, p=A([.152, -.280, .400])).arm('R', 68, over, 4, 'in', p=A([.144, -.278, .384])).event(72, 'ripple', power=.4, at=(.0, -.292)).kick(72, 1, .35, .10).arm('R', 73, over, 7, p=A([.186, -.276, .424])).arm('R', 81, 'rim_front', 13).look(76, 26, -24, 5).face(88, 'soft', 8).look(104, 0, 0, 6).blink(104).face(112, 'calm', 8)
@clip('Itch', 104, 'everyday', 'A long ladle reaches places arms do not.')
def _(c):
    c.look(4, 26, 24, 4).face(6, 'confused', 5).k('cs', 6, 0, 16, -7, 74, -7, 90, 0); w = lambda i: A([.030 * math.sin(i * 1.05), .010 * math.cos(i * 1.05), .006 * abs(math.cos(i * 1.05))]) * min(1, max(0, i - 11) / 5) * min(1, max(0, 62 - i) / 6)
    c.ladle(14, (.142, -.042, .633), 12, 'chest', wag=w).ladle(78, None, 16).face(28, 'content', 5).k('sq', 26, 1, 32, .97, 38, 1.02, 44, .98, 50, 1.02, 56, .98, 62, 1.01, 70, 1).k('ct', 28, 0, 34, 4, 42, -4, 50, 4, 58, -4, 68, 0).k('Rtoe', 30, 0, 34, 20, 38, 0, 42, 20, 46, 0).face(74, 'relief', 6).look(76, 0, 0, 5).face(88, 'calm', 8).blink(90)
@clip('Relax', 132, 'everyday', 'Both arms out, one long breath.')
def _(c): c.arm('L', 6, 'rim_wide', 12).arm('R', 10, 'rim_wide', 12).k('fwd', 0, 3, 8, 4, 30, -7, 98, -7, 116, 3).k('py', 8, 0, 30, .030, 98, .030, 116, 0).k('pz', 18, 0, 44, -.022, 96, -.026, 114, 0).k('sq', 26, 1, 40, 1.045, 60, .965, 92, .975, 108, 1).face(24, 'content', 8).face(44, 'relief', 7).event(50, 'steam', power=1., at=(0, -.30)).face(70, 'content', 9).k('cs', 50, 0, 72, 4, 92, 4, 112, 0).event(34, 'ripple', power=.5, at=(0, -.28)).face(104, 'soft', 6).face(120, 'calm', 6).arm('L', 100, 'rim', 12).arm('R', 103, 'rim_front', 12).look(104, 0, 0, 4)
@clip('SettleIn', 92, 'everyday', 'A good bath needs a little wiggling.')
def _(c):
    c.look(2, 0, -26, 5).face(6, 'focus', 5)
    for i, f in enumerate((10, 18, 26, 34, 42)): c.k('side', f, (7, -8, 6, -5, 3)[i]).k('ct', f + 1, (-6, 7, -5, 4, -2)[i]).k('px', f, (.012, -.014, .010, -.008, .004)[i]).event(f, 'ripple', power=.55 - .07 * i, at=((.25, -.25)[i % 2], -.10))
    c.k('pz', 6, 0, 14, .010, 22, -.012, 30, -.014, 46, -.030, 70, -.030, 86, 0).k('sq', 6, 1, 12, 1.03, 46, .95, 54, .975, 70, .97, 84, 1).face(40, 'content', 7).event(48, 'steam', power=.6, at=(.1, -.3)).face(66, 'smile', 6).face(80, 'calm', 6).look(74, 0, 0, 4)
@clip('Stand', 144, 'everyday', 'On his own two roots.', 'table', loop=True)
def _(c): c.k('side', 0, 0, 34, 2.6, 62, 2.2, 104, -2.8, 128, -2.0, 144, 0).k('px', 0, 0, 34, .011, 62, .010, 104, -.012, 128, -.009, 144, 0).k('ct', 0, 0, 40, -3, 104, 4, 144, 0).look(16, 22, 6, 5).look(58, 6, -10, 5).look(84, -24, 4, 5).look(124, 0, 0, 6).blink(16, 57, 85, 124).k('Rp', 40, 0, 43, -16, 47, 0, 51, -16, 55, 0, 59, -16, 63, 0).face(30, 'soft', 10).face(110, 'calm', 10).arm('L', 86, 'side', 12, p=A([.283, -.120, .160])).arm('L', 118, 'side', 14)
# ================================================================== sleep
@clip('Drowsy', 138, 'sleep', 'He is not sleeping. He is resting his eyes.')
def _(c):
    c.face(4, 'sleepy', 16).k('cf', 6, 0, 40, 15, 44, 16, 49, -5, 58, 0, 66, 1, 98, 13, 102, 14, 107, -4, 116, 0).k('cs', 10, 0, 42, 5, 49, -2, 66, 0, 98, -9, 107, 2, 116, 0).k('sq', 6, 1, 42, .955, 48, 1.05, 56, 1, 66, 1, 100, .955, 106, 1.055, 114, 1).face(30, 'asleep', 12).face(44, 'surprise', 3).blink(53, 57).face(56, 'open', 5).look(48, 0, 4, 3).look(53, -14, 0, 4)
    c.face(68, 'sleepy', 12).face(88, 'asleep', 10).look(76, 0, -8, 8).face(102, 'gasp', 3).look(104, 0, 6, 3).k('ct', 108, 0, 112, 9, 117, -9, 122, 6, 127, -2, 131, 0).face(110, 'squeeze', 3).face(122, 'open', 4).face(130, 'calm', 6).look(124, 0, 0, 4)
@clip('Yawn', 92, 'sleep', 'It starts small and takes all of him.')
def _(c): c.face(2, 'sleepy', 9).k('cf', 4, 0, 14, 4, 34, -11, 52, -9, 62, 6, 78, 0).k('sq', 8, 1, 16, .97, 36, 1.085, 52, 1.07, 60, .95, 70, 1.01, 78, 1).face(18, 'yawn', 12).arm('R', 14, 'whisper', 14).arm('L', 20, 'balance', 14).arm('L', 54, 'rim', 14).face(52, 'relief', 6).event(54, 'steam', power=.7, at=(0, -.32)).face(64, 'sleepy', 6).arm('R', 56, 'rim_front', 14).blink(74).face(78, 'calm', 9).k('stf', 16, 0, 36, -.05, 54, -.04, 68, 0)
@clip('FallAsleep', 156, 'sleep', 'Two nods, and the warm wall does the rest.', end='bed')
def _(c): c.face(4, 'sleepy', 14).look(6, -14, -14, 8).k('cf', 6, 0, 34, 9, 40, 3, 56, 5, 76, 0).face(26, 'yawn', 9).face(44, 'sleepy', 8).k('sq', 20, 1, 32, 1.05, 46, .96, 60, 1).arm('R', 84, 'rim_rest', 16).arm('L', 58, 'rim_low', 14).k('side', 0, -2.5, 60, -2, 74, -4, 104, -6.6, 116, -6, 156, -6).k('fwd', 0, 3, 60, 4, 82, 9, 108, -5.6, 118, -5, 156, -5).k('pz', 60, 0, 106, -.016, 118, -.012, 156, -.012).k('cs', 70, 0, 106, -7, 156, -6).face(72, 'soft', 8, up=(4, 2), lo=(-30, -30)).face(92, 'asleep', 12).look(96, 0, 0, 8).event(108, 'ripple', power=.4, at=(-.24, -.15)).k('breath', 100, 1, 130, 1.8, 156, 2.2).k('stf', 80, 0, 112, .06, 156, .05).event(124, 'puff', power=.5)
@clip('Sleep', 144, 'sleep', 'Dreams of a very large bean.', 'bed', loop=True)
def _(c):
    c.k('breath', 0, 2.2).k('stf', 0, .05, 144, .05).k('cf', 0, 0, 36, -1.6, 72, 1.2, 108, -1.6, 144, 0).face(20, 'snore', 14).face(40, 'asleep', 12).face(92, 'snore', 14).face(112, 'asleep', 12).event(44, 'puff', power=.6).event(116, 'puff', power=.6).k('Ltoe', 60, 0, 64, 16, 68, 0)
@clip('SleepTalk', 132, 'sleep', 'He says something about tofu.', 'bed')
def _(c):
    c.k('breath', 0, 2.2, 132, 2.2).k('stf', 0, .05, 132, .05); m = lambda **k: dict(face_of('asleep'), **k)
    for f, o, w in ((22, .013, .8), (26, .004, .9), (30, .016, .7), (35, .005, .85), (39, .012, .9), (43, 0., .7)): c.face(f, m(o=o, w=w, u=.3, tongue=.4), 3)
    c.k('ct', 18, 0, 30, -4, 44, 2, 56, 0).face(48, m(c=.010, w=1.05), 6).arm('L', 56, 'cheek', 14, hand='soft', wag=((0, .3, 1), .010, 2.6, 34)).k('cs', 0, -6, 60, -6, 74, -3, 96, -8, 112, -6).arm('L', 94, 'rim_low', 14).k('sq', 92, 1, 100, 1.03, 112, .97, 124, 1).face(98, 'snore', 8).face(114, 'asleep', 10).event(114, 'puff', power=.6).event(104, 'ripple', power=.35, at=(.24, -.12))
@clip('WakeUp', 138, 'sleep', 'One eye first, to see if it is worth it.', 'bed', 'bath')
def _(c):
    c.k('breath', 0, 2.2, 40, 1).k('stf', 0, .05, 60, 0); c.face(12, dict(face_of('asleep'), up=(18, -34), lo=(-34, -35), pup=.9), 7).look(16, 20, 4, 5).look(26, -12, 4, 5).face(36, 'asleep', 6).k('cs', 0, -6, 38, -8, 58, -7, 80, 0).face(54, 'sleepy', 7).k('side', 0, -6, 56, -6, 62, -7, 82, 0, 100, -2.5).k('fwd', 0, -5, 56, -5, 64, -6, 82, 5, 100, 3).k('pz', 0, -.012, 56, -.016, 80, .006, 92, 0).arm('L', 62, 'rim', 12).arm('R', 60, 'rim_front', 12).k('sq', 56, 1, 62, .96, 78, 1.05, 90, 1).blink(78, 84)
    c.look(60, 0, 0, 6).face(80, 'open', 6).k('ct', 90, 0, 97, 8, 104, -8, 111, 5, 118, 0).face(92, 'squeeze', 4).face(106, 'happy', 6).face(124, 'calm', 8).event(80, 'ripple', power=.6, at=(-.2, -.18))
@clip('MorningStretch', 122, 'sleep', 'Up to the ladle, then once to each side.')
def _(c):
    c.face(4, 'sleepy', 6).k('sq', 6, 1, 16, .93, 34, 1.10, 74, 1.07, 84, .95, 94, 1.02, 102, 1).k('pz', 6, 0, 16, -.012, 34, .012, 74, .010, 86, 0).arm('LR', 12, 'cheer', 16).face(20, 'squeeze', 8).k('cs', 34, 0, 46, 13, 52, 13, 64, -13, 70, -13, 80, 0).k('cf', 12, 0, 34, -5, 74, -4, 84, 6, 96, 0).k('tw', 34, 0, 48, 6, 66, -6, 80, 0).face(48, 'relief', 6).face(62, 'squeeze', 5).arm('L', 76, 'rim', 13).arm('R', 78, 'rim_front', 13).face(80, 'relief', 5).event(84, 'steam', power=.6, at=(0, -.32)).face(94, 'beam', 6).face(110, 'calm', 8).blink(108).k('stf', 14, 0, 34, -.06, 74, -.05, 88, 0)
# ================================================================== feelings
@clip('Happy', 96, 'feelings', 'There is a tune in his head.')
def _(c):
    c.face(4, 'happy', 5)
    for i in range(6): f = 10 + i * 12; s = 1 if i % 2 == 0 else -1; c.k('cs', f + 6, 7 * s).k('ct', f + 6, -5 * s).k('sq', f, .965, f + 6, 1.03).k('px', f + 6, .008 * s); c.event(f, 'ripple', power=.25, at=(.2 * s, -.2))
    c.k('cs', 86, 0).k('ct', 86, 0).k('sq', 84, 1).k('px', 86, 0).face(18, 'smile', 5).arm('L', 16, 'rim', 5, lift=.0).arm('L', 22, rimhold(50, lift=.034, dip=12), 5).arm('L', 28, 'rim', 4, 'in').arm('L', 46, rimhold(50, lift=.034, dip=12), 5).arm('L', 52, 'rim', 4, 'in').arm('R', 34, rimhold(43, twist=10, lift=.034, dip=12), 5).arm('R', 40, 'rim_front', 4, 'in').arm('R', 58, rimhold(43, twist=10, lift=.034, dip=12), 5).arm('R', 64, 'rim_front', 4, 'in').face(66, 'joy', 5).face(80, 'soft', 6).face(88, 'calm', 6)
@clip('Excited', 92, 'feelings', 'Is it for him? It is for him!')
def _(c):
    c.face(3, 'surprise', 3).look(3, 0, 6, 3).k('cf', 2, 0, 7, -5, 14, 4, 60, 3, 76, 0).face(17, 'beam', 4).arm('LR', 5, 'poise', 6).arm('LR', 10, 'clasp', 9, d=(.012, .002, .012), wag=((0, 0, 1), .012, 5., 42))
    for i in range(5): f = 16 + i * 6; c.k('pz', f, 0, f + 3, .018).k('sq', f, .97, f + 3, 1.03); c.event(f, 'ripple', power=.3, at=(.15 * (-1) ** i, -.25))
    c.k('pz', 46, 0); jump(c, 54, 9, dip=.12, wet=.9); c.arm('LR', 52, 'cheer', 7).face(53, 'laugh', 4).arm('L', 68, 'rim', 11).arm('R', 70, 'rim_front', 11).face(72, 'happy', 5).face(84, 'calm', 7)
@clip('Surprised', 96, 'feelings', 'A drop falls from the ladle. Plop.')
def _(c):
    c.look(0, 0, 0, 1).event(5, 'drip', at=(.150, -.250), power=.5, high=.32).event(12, 'ripple', power=.7, at=(.150, -.250)).look(13, 26, -26, 3); jump(c, 20, 8, dip=.10, ant=5, wet=.7, tuck=.8); c.face(14, 'gasp', 3).arm('LR', 16, 'stop', 8).k('fwd', 0, 3, 16, 2, 22, -8, 40, -7, 58, 9, 72, 9, 84, 3).look(30, 24, -18, 4).face(38, 'worry', 6).arm('L', 39, 'rim', 14).arm('R', 41, rimhold(35, dip=26, twist=6), 14).arm('R', 76, 'rim_front', 12).blink(46).look(48, 28, -28, 5).k('ct', 44, 0, 58, 8, 72, 8, 86, 0).face(56, 'focus', 6).face(68, 'relief', 5).look(76, 0, 0, 5).face(84, 'calm', 7)
@clip('Shy', 126, 'feelings', 'You looked at him.')
def _(c): c.look(4, 0, 4, 3).face(6, 'surprise', 4).face(14, 'shy', 5).look(14, -28, -16, 4).k('ct', 10, 0, 24, -13, 60, -12, 74, -4, 90, -13, 112, 0).k('cs', 10, 0, 26, 7, 60, 7, 76, 2, 92, 8, 112, 0).k('pz', 10, 0, 28, -.020, 90, -.022, 112, 0).k('cf', 12, 0, 28, 6, 90, 7, 112, 0).arm('L', 14, 'cheek', 11).arm('R', 17, 'cheek', 11).look(62, 10, 6, 5).blink(61, 82).face(64, 'soft', 5, br=(18, 18)).look(80, -30, -18, 3).face(80, 'shy', 4).k('sq', 28, 1, 40, .97, 48, 1.0, 82, 1, 90, .955, 104, 1).arm('L', 98, 'rim', 13).arm('R', 101, 'rim_front', 13).look(106, 0, 0, 5).face(112, 'calm', 8).k('side', 0, -2.5, 34, -5, 44, 0, 54, -5, 64, -2.5)
@clip('Sad', 144, 'feelings', 'The last ring of leek sank.')
def _(c): c.look(4, 10, -28, 7).face(10, 'worry', 8).k('cf', 8, 0, 36, 13, 104, 14, 128, 0).k('sq', 10, 1, 40, .945, 66, .95, 72, .985, 84, .94, 104, .95, 126, 1).k('stf', 12, 0, 44, .13, 104, .13, 128, 0).face(26, 'sad', 9).k('pz', 14, 0, 40, -.014, 104, -.014, 126, 0).look(34, 0, -22, 8).arm('L', 20, 'rim_low', 16).face(56, 'cry', 8).event(66, 'tear', side='L').event(80, 'ripple', power=.22, at=(.085, -.262)).face(78, 'sad', 6).arm('R', 84, onbody(31, .340, 58, 'soft', .006, 6), 12, wag=((.2, 0, 1), .008, 2.4, 22)).face(88, 'squeeze', 5, br=(22, 22), bz=.004).arm('R', 112, 'rim_front', 14).arm('L', 114, 'rim', 12).look(112, 0, 0, 6).face(112, 'soft', 8, br=(16, 16)).face(132, 'calm', 8).event(70, 'puff', power=.4)
@clip('Confused', 112, 'feelings', 'His own stalk asks the question.')
def _(c): c.look(4, 18, 14, 5).face(6, 'confused', 6).k('cs', 6, 0, 20, 14, 46, 13, 60, -13, 78, -12, 94, 0).k('ct', 8, 0, 22, 5, 46, 5, 60, -5, 80, 0).arm('R', 14, 'chin', 12, wag=((0, 0, 1), .010, 2.2, 28)).blink(32, 48).look(48, -20, 16, 5).face(50, 'confused', 6, up=(24, 52), lo=(-30, -46), br=(-14, 14), bz2=-.020, bz=.024, a=-.005, s=-.004).k('sts', 10, 0, 24, .05, 48, .05, 62, -.05, 80, 0).arm('LR', 72, 'shrug', 9).k('sq', 70, 1, 76, .97, 82, 1.035, 92, 1).face(74, 'dizzy', 5, pup=1., up=(40, 40), lo=(-46, -46)).look(74, 0, 4, 4).arm('L', 92, 'rim', 12).arm('R', 94, 'rim_front', 12).face(100, 'calm', 8)
@clip('Worried', 108, 'feelings', 'What if the broth gets cold.')
def _(c):
    c.face(4, 'worry', 7).arm('LR', 8, 'clasp', 13, wag=((1, 0, 0), .003, 8., 60)).k('cf', 6, 0, 24, 6, 78, 6, 96, 0).k('pz', 6, 0, 24, -.016, 78, -.016, 96, 0).look(18, 28, -4, 3).look(32, -28, -4, 3).look(46, 22, -20, 3).look(60, 0, 4, 4).blink(31, 59)
    for i in range(14): c.k('ct', 22 + i * 3, 1.3 * (-1) ** i)
    c.k('ct', 66, 0).k('sq', 66, 1, 72, 1.03, 82, .97, 92, 1).face(70, 'relief', 6, br=(20, 20)).event(74, 'puff', power=.5).arm('L', 82, 'rim', 13).arm('R', 84, 'rim_front', 13).face(92, 'calm', 9)
@clip('Relieved', 96, 'feelings', 'Everything is still in the bowl.')
def _(c): c.face(2, 'worry', 4).k('sq', 2, 1, 12, 1.045, 20, 1.045, 38, .945, 54, .96, 74, 1.01, 84, 1).k('cf', 2, 0, 12, -3, 22, -3, 40, 9, 56, 7, 74, 0).arm('R', 12, 'brow', 11).arm('R', 26, onbody(38, .448, 64, 'flat', .018, 8), 11).face(26, 'relief', 7).event(30, 'steam', power=.8, at=(0, -.32)).event(46, 'drip', at=(-.300, -.200), power=.3, high=.18).arm('R', 40, 'palm_up', 9, 'out', d=(.030, 0, .040)).arm('R', 56, 'rim_front', 13).face(54, 'content', 7).face(72, 'happy', 6).k('ct', 12, 0, 22, 4, 40, -6, 60, 0).face(86, 'calm', 7)
@clip('Satisfied', 116, 'feelings', 'Two pats, and one small surprise.')
def _(c): c.arm('L', 4, 'belly', 13).arm('R', 7, 'rub', 13, off=.003, wag=((.6, 0, 1), .014, 1.6, 40)).k('fwd', 0, 3, 22, -5, 60, -5, 84, 3).k('py', 4, 0, 22, .018, 60, .018, 84, 0).face(10, 'content', 8).arm('L', 26, 'belly', 5, off=.026).arm('L', 32, 'belly', 3, 'in').arm('L', 38, 'belly', 5, off=.026).arm('L', 44, 'belly', 3, 'in').k('sq', 31, 1, 34, .985, 38, 1, 43, 1, 46, .985, 52, 1, 58, 1, 62, 1.05, 66, .97, 74, 1).face(59, 'blow', 3, up=(-20, -20), lo=(-21, -21)).event(62, 'puff', power=.7).face(66, 'surprise', 4).look(66, 0, 8, 3).blink(76).look(78, -20, -8, 4).face(80, 'shy', 6).arm('L', 86, 'rim', 13).arm('R', 88, 'rim_front', 13).look(96, 0, 0, 5).face(104, 'calm', 7)
@clip('Laugh', 108, 'feelings', 'It was the face you made.')
def _(c):
    c.face(3, 'beam', 4).face(10, 'laugh', 4).k('cf', 6, 0, 16, -9, 34, -7, 44, 12, 62, 11, 80, 0).k('side', 0, -2.5, 20, 2, 44, -4, 80, -2.5)
    for i in range(14): f = 12 + i * 4; c.k('sq', f, 1.03 if i % 2 else .965).k('pz', f, .005 if i % 2 else 0)
    c.k('sq', 70, 1).k('pz', 70, 0).arm('R', 10, 'hug', 10)
    for i in range(3): f = 42 + i * 8; c.arm('L', f, rimhold(50, lift=.060, dip=4, hand='flat'), 4).arm('L', f + 4, rimhold(50, dip=10, hand='flat'), 3, 'in'); c.event(f + 7, 'ripple', power=.35, at=(.26, -.16))
    c.arm('L', 68, 'rim', 8).face(68, 'happy', 6).arm('R', 70, 'eyes', 9, hand='one').face(74, 'relief', 6, c=.008).event(78, 'puff', power=.4).arm('R', 86, 'rim_front', 13).face(96, 'calm', 8)
@clip('Grumpy', 124, 'feelings', 'Somebody said it was only a bean.')
def _(c): c.face(3, 'cross', 5).arm('L', 4, onbody(15, .288, 2, 'soft'), 15).arm('R', 7, onbody(14, .275, 8, 'soft'), 14).arm('R', 21, onbody(14, .228, 8, 'soft'), 9).k('cf', 4, 0, 12, 7, 26, 2, 60, 0).k('sq', 4, 1, 12, .95, 22, 1.03, 32, 1, 84, 1, 92, 1.03, 102, 1).k('ct', 22, 0, 34, -32, 60, -32, 70, -25, 80, -28, 96, 0).look(22, -26, 4, 4).face(24, 'pout', 6, up=(12, 12), roll=(-8, -11), bz=-.006, br=(-24, -24)).k('cs', 24, 0, 36, 6, 78, 5, 96, 0).event(44, 'puff', power=.7).face(62, 'cross', 5, up=(26, 6)).look(62, 30, 4, 4).look(72, -26, 4, 3).face(72, 'pout', 4, up=(4, 4), roll=(-7, -10), bz=-.006, br=(-20, -20)).look(82, 24, 2, 4).face(84, 'smug', 6).look(92, 0, 0, 5).face(96, 'smile', 6).arm('L', 94, 'rim', 13).arm('R', 97, 'rim_front', 13).face(112, 'calm', 8)
# ================================================================== movement
RIMSPOT = (-.345, -.130, .3492)
@clip('JumpOut', 138, 'movement', 'One big push, one small wobble, one hop.', end='table')
def _(c):
    c.look(2, -34, -8, 4).face(5, 'focus', 5).k('yaw', 0, 0, 6, 0, 20, -34, 32, -69, 92, -69, 118, 0).step('R', 8, 7, 0, 0, -30, .02).step('L', 14, 7, 0, 0, -30, .02); Y = lambda i: float(np.interp(i, (6, 20, 32), (0, -34, -69))); c.arm('L', 5, {**rimhold(50, dip=20), 'at': lambda i: rimhold(50 + Y(i), dip=20)}, 8).arm('R', 7, {**rimhold(52, dip=20), 'at': lambda i: rimhold(52 - Y(i), dip=20)}, 8).k('ride', 0, 1, 27, 1, 44, 0)
    c.k('sq', 12, 1, 24, .84, 29, 1.11, 33, 1.02, 37, .90, 42, 1.03, 47, 1, 74, 1, 81, .88, 85, 1.09, 90, 1.02, 95, .92, 100, 1.03, 106, 1).face(24, 'effort', 3); c.move(28, 36, RIMSPOT, 'jump').k('tuck', 28, 0, 32, .7, 35, .1, 37, 0); c.arm('L', 23, 'up', 9).arm('R', 25, 'up', 8).splash(28, .9, (-.12, -.10)).event(36, 'land', power=.5)
    c.arm('L', 36, 'balance', 5).arm('R', 37, 'poise', 5).face(37, 'surprise', 4).k('fwd', 36, 2, 42, 14, 50, -9, 58, 7, 66, 0, 76, 3).k('side', 36, 0, 44, 6, 53, -5, 61, 2, 68, 0).k('Lp', 38, 0, 43, -14, 50, 12, 58, 0).k('Rp', 38, 0, 43, -14, 50, 12, 58, 0).arm('L', 43, 'balance', 7, p=A([.312, -.176, .372])).arm('R', 44, 'balance', 7, p=A([.316, -.168, .222])).arm('L', 51, 'balance', 7, p=A([.318, -.166, .226])).arm('R', 53, 'balance', 7, p=A([.312, -.176, .358])).arm('L', 60, 'low', 9).arm('R', 62, 'out', 8).k('bside', 36, 0, 41, -3.2, 49, 2.2, 57, -1.2, 66, 0, 84, 0, 87, 1.2, 91, 0)
    c.face(62, 'relief', 6).look(66, 8, -30, 5).face(76, 'open', 5); c.move(84, 93, (*TABLE[:2], 0), 'jump').k('tuck', 84, 0, 88, .45, 92, 0); c.arm('LR', 82, 'cheer', 6, 'out').arm('L', 93, 'out', 6).arm('R', 94, 'poise', 6).event(93, 'land', power=.8); c.look(98, 0, 0, 6).face(98, 'joy', 5)
    for k, (S, f, w) in enumerate((('L', 98, -46), ('R', 104, -20), ('L', 110, 0), ('R', 116, 0))): c.step(S, f, 6, 0, 0, w, .022)
    c.arm('LR', 104, 'side', 12).k('side', 101, 3, 107, -3, 113, 2, 120, 0).event(106, 'drip', at=(-.66, -.36), power=.5, high=.1).event(114, 'drip', at=(-.58, -.32), power=.4, high=.1).face(124, 'calm', 8)
@clip('DiveIn', 128, 'movement', 'He has practised this dive in his head all day.', 'table', 'bath')
def _(c):
    c.look(3, 40, 4, 4).face(6, 'open', 5); e = turn_to(c, 8, 0, 111, 4, 7); c.arm('LR', 12, 'pocket', 10).face(30, 'focus', 5).k('sq', 43, 1, 54, .84, 59, 1.12, 64, .98, 70, .98, 73, 1.03, 76, .84, 82, 1.08, 90, .98, 98, 1).k('fwd', 43, 1.5, 54, 12, 59, -4, 65, -6, 74, 5, 84, 3)
    c.arm('LR', 42, 'side', 10, d=(.014, .046, .010)).arm('LR', 53, 'up', 9).arm('LR', 63, 'clasp', 8).face(57, 'effort', 3).face(62, 'joy', 4); c.move(58, 73, (0, 0, form.BATH), 'jump').k('tuck', 58, 0, 64, 1, 70, .8, 73, 0).k('yaw', 48, 111, 58, 111, 73, 0).k('ride', 0, 0, 71, 0, 78, 1); c.splash(73, 1.7, (0, -.05), 'dive').event(73, 'land', power=1.4)
    c.k('bZ', 73, 0).k('bside', 73, 0, 78, 3.6, 85, -2.6, 93, 1.5, 102, 0).arm('LR', 72, 'cheer', 10).face(75, 'squeeze', 3).face(84, 'laugh', 5).arm('L', 92, 'rim', 13).arm('R', 95, 'rim_front', 13).face(104, 'happy', 6).face(118, 'calm', 7).look(74, 0, 0, 4).k('ct', 84, 0, 88, 10, 93, -10, 98, 7, 103, 0)
@clip('Stroll', 150, 'movement', 'Once round nothing, hands behind his back.', 'table')
def _(c):
    x, y = TABLE[:2]; r = .205; path = lambda u: (x - r + r * math.cos(2 * math.pi * u), y - r * math.sin(2 * math.pi * u), -360 * u); e = walk(c, 5, 14, path, 9, 'R'); c.k('yaw', c.n, -360); c.arm('LR', 3, 'back', 12).face(8, 'smile', 6).face(40, 'soft', 6).look(30, 24, 14, 5).look(64, -20, 6, 5).look(100, 0, 0, 5).face(84, 'happy', 6).blink(64, 100).k('fwd', 5, 1.5, 14, 4, 126, 4, 138, 1.5).arm('LR', 130, 'side', 12).face(138, 'calm', 6).k('sts', 10, 0, 40, .03, 100, -.03, 130, 0)
@clip('Hop', 92, 'movement', 'Three little ones, because one is never enough.', 'table')
def _(c):
    c.face(3, 'happy', 5).arm('LR', 2, 'low', 8)
    for i, (f, T) in enumerate(((12, 8), (30, 8), (48, 11))): jump(c, f, T, dip=(.09, .10, .15)[i], tuck=(.3, .35, .6)[i], ant=6); a, b = 'LR' if i % 2 else 'RL'; c.arm(a, f - 1, ('poise', 'up', 'cheer')[i], 5, 'out').arm(b, f, ('out', 'poise', 'cheer')[i], 5, 'out').arm(a, f + T - 1, ('low', 'side', 'out')[i], 7).arm(b, f + T + 1, ('side', 'low', 'poise')[i], 7)
    c.face(46, 'beam', 5).face(60, 'joy', 4).k('ct', 12, 0, 20, 8, 38, -8, 56, 0).arm('LR', 68, 'side', 12).face(80, 'calm', 7)
@clip('BigJump', 96, 'movement', 'Higher than the spoon. He checked.', 'table')
def _(c): c.look(4, 0, 18, 5).face(6, 'focus', 6).arm('LR', 10, 'side', 11, d=(.014, .046, .010)).k('fwd', 8, 1.5, 26, 14, 31, -5, 44, -2, 50, 8, 60, 1.5); jump(c, 30, 17, dip=.20, tuck=.95, ant=15, land=1.05); c.arm('LR', 24, 'up', 13).face(28, 'beam', 4).face(36, 'laugh', 4).arm('L', 45, 'balance', 5).arm('R', 47, 'poise', 6).event(47, 'dust', power=1.).face(47, 'squeeze', 2).face(54, 'surprise', 4).look(30, 0, 0, 4).k('stf', 24, 0, 30, .06, 47, 0).face(62, 'beam', 5).arm('LR', 64, 'side', 13).face(84, 'calm', 7).k('ct', 56, 0, 61, 7, 67, -5, 74, 0)
@clip('ChaseSpoon', 128, 'movement', 'It is always just behind him.', 'table')
def _(c):
    c.look(4, 30, 26, 4).face(7, 'open', 5).face(24, 'focus', 5); x, y = TABLE[:2]; path = lambda u: (x, y, 360 * u); walk(c, 16, 9, path, 7, 'L', h=.028, sway=6); c.k('yaw', c.n, 360); c.look(16, 23, 24, 3).arm('L', 16, 'stop', 9, p=A([.265, -.205, .405])).arm('R', 16, 'side', 9).k('cs', 14, 0, 26, 9, 76, 9, 86, 0).k('tw', 14, 0, 26, 12, 74, 12, 84, 0).k('sts', 16, 0, 30, .10, 78, .10, 90, -.06, 104, 0)
    c.face(80, 'dizzy', 5).k('side', 84, 0, 90, 8, 97, -7, 104, 4, 111, 0).k('ct', 84, 0, 92, -9, 100, 8, 108, 0).look(80, 0, 0, 4).arm('L', 82, 'poise', 9).arm('R', 86, 'balance', 9).step('L', 92, 6, .02, 0, 360).step('R', 99, 6, 0, 0, 360).step('L', 106, 6, 0, 0, 360).face(106, 'soft', 6).arm('LR', 106, 'side', 12).face(119, 'calm', 6)
@clip('BathSpin', 96, 'movement', 'A slow turn, to see the whole bowl.')
def _(c):
    c.face(4, 'happy', 6).arm('LR', 4, 'out', 13, p=A([.340, -.150, .318])).k('yaw', 10, 0, 18, 14, 70, 348, 80, 360).k('yaw', c.n, 360).k('side', 10, -2.5, 24, 6, 60, 6, 74, -4, 86, -2.5)
    for i in range(8): c.step('LR'[i % 2], 13 + i * 7, 6, 0, 0, 45 * (i + 1), .016); c.event(16 + i * 7, 'ripple', power=.45, at=(.28 * math.sin(i * .8), -.28 * math.cos(i * .8)))
    c.step('L', 69, 5, 0, 0, 360, .01).face(30, 'joy', 6).face(64, 'smile', 6).arm('L', 72, 'rim', 13).arm('R', 74, 'rim_front', 13).face(84, 'calm', 7).k('sts', 10, 0, 30, -.07, 62, -.07, 76, .04, 88, 0)
@clip('PeekIn', 168, 'movement', 'On tiptoe: is his bath still warm?', 'table')
def _(c):
    x, y = TABLE[:2]; gx, gy, gw = -.648, -.249, 111.; c.look(4, 36, 4, 5).face(8, 'open', 6); walk(c, 10, 5, lambda u: (x + (gx - x) * u, y + (gy - y) * u, gw * u), 9, 'L'); c.arm('LR', 12, 'side', 8); f = 66
    c.k('Lp', f, 0, f + 9, 26, 112, 26, 120, 0).k('Rp', f, 0, f + 9, 26, 112, 26, 120, 0).k('pz', f, 0, f + 9, .034, 112, .034, 120, 0).k('fwd', f, 1.5, f + 10, 13, 108, 14, 121, 1.5).arm('LR', f - 11, 'stop', 11).arm('L', f + 1, rimhold(-93, dip=10, inward=True, hand='open'), 10).arm('R', f + 2, rimhold(45, dip=10, inward=True, hand='open'), 10).k('cf', f, 0, f + 11, 13, 108, 13, 120, 0)
    c.look(f, 0, -18, 5).face(f + 10, 'smell', 6).event(f + 14, 'steam', power=.8, at=(-.20, -.08)).face(94, 'happy', 5).k('ct', 90, 0, 97, 6, 104, -5, 111, 0).look(110, 0, 0, 5); walk(c, 122, 4, lambda u: (gx + (x - gx) * u, gy + (y - gy) * u, gw * (1 - u)), 9, 'R'); c.arm('LR', 108, 'stop', 10).arm('LR', 119, 'side', 11).face(150, 'calm', 8)
@clip('RockBowl', 122, 'movement', 'If the bath will not move, he will move the bath.')
def _(c):
    c.arm('L', 4, 'rim_wide', 9).arm('R', 6, 'rim_wide', 9).face(6, 'smug', 5); b = [(0, 0), (14, 0)]
    for i in range(5): b.append((23 + i * 13, (6.5, -8.5, 9.5, -8, 5)[i]))
    b += [(88, -2.6), (97, 1.1), (106, 0)]; c.k('bside', *[v for q in b for v in q]).k('side', 0, -2.5, 12, -6, *[v for i in range(5) for v in (18 + i * 13, (5, -7, 6, -6, 3)[i])], 84, -4, 96, -2.5).k('px', 10, 0, *[v for i in range(5) for v in (19 + i * 13, (.010, -.012, .012, -.010, .005)[i])], 86, 0)
    for i in range(5): c.splash(23 + i * 13, .35 + .1 * i, ((.30, -.30)[i % 2], -.08), 'slosh'); c.event(24 + i * 13, 'knock', power=.5)
    c.face(34, 'joy', 6).face(60, 'laugh', 5).face(84, 'surprise', 4).face(96, 'relief', 6).arm('L', 98, 'rim', 11).arm('R', 100, 'rim_front', 11).face(112, 'calm', 7)
@clip('Row', 148, 'movement', 'The table is a sea if you squint.')
def _(c):
    c.look(4, 20, 10, 5).face(6, 'smug', 6).face(24, 'effort', 6).arm('L', 6, 'rim_wide', 10).arm('R', 8, 'rim_wide', 10)
    for i in range(3):
        f = 14 + i * 34; c.ladle(f, (.300, -.340, .470), 11, 'chest', (0, -.25, .97)).ladle(f + 12, (.346, -.238, .354), 5, 'chest', (0, -.4, .92)).ladle(f + 17, (.378, .046, .391), 11, 'chest', (0, .35, .94)); c.k('fwd', f, 3, f + 11, 11, f + 27, -8, f + 33, 3).k('tw', f + 4, 0, f + 12, 7, f + 27, -6, f + 33, 0).k('bfwd', f + 14, 0, f + 19, -2.2, f + 27, 1.0, f + 33, 0)
    x = (0, -.115, -.23, 0) if False else (0, -.12, -.24, 0); c.k('bX', 0, 0, 30, 0, 42, x[1] * .85, 62, x[1], 76, x[1] + (x[2] - x[1]) * .85, 96, x[2], 112, -.04, 132, 0).ladle(118, None, 14).face(88, 'joy', 6).face(112, 'content', 7).arm('L', 118, 'rim', 12).arm('R', 120, 'rim_front', 12).face(138, 'calm', 7)
    for f in (30, 64, 98): c.event(f, 'slide', power=.6); c.event(f + 4, 'ripple', power=.7, at=(.28, .05))
# ================================================================== balance
@clip('OneLeg', 138, 'balance', 'Left is easy. Nobody asked about right.', 'table')
def _(c):
    c.face(4, 'focus', 6).arm('L', 5, 'out', 11, p=A([.306, -.186, .214])).arm('R', 9, 'balance', 12, p=A([.306, -.176, .372])).k('px', 6, 0, 18, .070, 88, .070, 98, 0).k('side', 6, 0, 18, 6, 36, 9, 44, 6, 54, 10, 62, 4, 71, 9, 78, 3, 88, 0).step('R', 18, 12, -.020, -.030, 0, .02, dz=.112).k('Rp', 18, 0, 30, -16, 82, -12, 92, 0).k('sq', 16, 1, 28, 1.03, 84, 1.02, 92, .95, 100, 1)
    c.look(32, 0, 8, 5).face(36, 'smug', 6).k('ct', 30, 0, 40, -4, 52, 5, 62, -7, 74, 7, 86, 0).k('Lp', 34, 0, 40, 5, 48, -4, 56, 6, 62, -8, 70, 10, 78, -6, 86, 0).face(52, 'worry', 5).face(62, 'gasp', 4)
    for i, f in enumerate((54, 62, 70, 78)): s = 1 if i % 2 else -1; c.arm('L', f, 'balance', 7, p=A([.322, -.166, .296 + s * .066])).arm('R', f + 2, 'balance', 7, p=A([.326, -.160, .300 - s * .062]))
    c.step('R', 84, 7, 0, 0, 0, 0).event(91, 'land', power=.4).arm('LR', 90, 'low', 7).face(90, 'surprise', 4).face(100, 'relief', 5).arm('R', 99, 'belly', 9).arm('L', 104, 'side', 12).arm('R', 118, 'side', 12).face(114, 'smile', 6).face(130, 'calm', 6)
@clip('Tiptoe', 124, 'balance', 'Carrying a full spoon asks for quiet feet.', 'table')
def _(c):
    c.look(2, 26, 24, 4).face(5, 'focus', 6).arm('L', 5, 'clasp', 12, p=A([.076, -.284, .226])).arm('R', 7, 'clasp', 12, p=A([.076, -.284, .226])); x, y = TABLE[:2]; path = lambda u: (x - .16 * math.sin(math.pi * u), y - .07 * math.sin(2 * math.pi * u), 0.)
    walk(c, 14, 13, path, 6, 'R', h=.026, sway=3, bob=.004); c.k('Lp', 8, 0, 16, 35, 92, 35, 101, 0).k('Rp', 8, 0, 16, 35, 92, 35, 101, 0).k('pz', 6, 0, 16, .034).k('sq', 6, 1, 14, 1.055, 94, 1.05, 101, .97, 107, 1).look(50, 0, -14, 4).look(64, 25, 22, 4).face(50, 'worry', 5).face(64, 'focus', 6).face(98, 'relief', 6).look(98, 0, 0, 5).arm('L', 97, 'low', 9).arm('R', 99, 'low', 9).arm('LR', 109, 'side', 11).face(115, 'calm', 7)
@clip('Trip', 150, 'balance', 'The table was perfectly flat. Suspicious.', 'table')
def _(c):
    x, y = TABLE[:2]; c.face(4, 'happy', 5).look(4, -20, 12, 5); hx = c.pos[0]
    c.k('Y', 0, 0, 6, 0, 24, -.09, 30, -.12, 38, -.19, 46, -.20, 92, -.20, 104, -.10, 116, 0).step('L', 6, 8, 0, -.05).step('R', 15, 8, 0, -.05).step('L', 24, 5, 0, -.015).k('Ltoe', 26, 0, 29, 24, 34, 0)
    c.arm('LR', 8, 'side', 8).arm('LR', 26, 'up', 9).face(28, 'gasp', 3).look(27, 0, -10, 3).k('fwd', 0, 1.5, 24, 4, 28, 10, 34, 40, 40, 72, 43, 66, 47, 70, 72, 70, 84, 38, 94, 10, 104, 1.5).k('pz', 27, 0, 34, .020, 40, .087, 72, .087, 84, .034, 94, 0).k('py', 27, 0, 40, -.05, 72, -.05, 94, 0).limp(30, 92, 5).k('Lp', 31, 0, 46, 42, 74, 42, 90, 0).k('Rp', 31, 0, 46, 42, 74, 42, 90, 0)
    c.arm('LR', 38, 'up', 5).event(40, 'land', power=.9).event(40, 'dust', power=.7).k('sq', 38, 1, 41, .90, 46, 1.04, 52, 1).face(40, 'squeeze', 2).k('cf', 40, 0, 48, -10, 74, -12, 88, 0).face(56, 'dizzy', 6).look(56, -14, 8, 4).look(66, 14, 8, 4).face(70, 'effort', 5).arm('L', 74, 'out', 12, p=A([.322, -.146, .262])).arm('R', 78, 'out', 12, p=A([.312, -.166, .300])).step('L', 92, 6, 0, .03).step('R', 98, 6, 0, .04).step('L', 104, 6, 0, .03).step('R', 110, 7, 0, 0).step('L', 117, 6, 0, 0).face(92, 'relief', 5).look(92, 0, 0, 4)
    c.look(108, -8, -34, 5).face(108, 'pout', 5).arm('L', 98, 'side', 10).arm('R', 98, 'low', 10).look(126, 0, 0, 5).face(128, 'shy', 5).arm('R', 126, 'side', 11).face(142, 'calm', 6)
@clip('TipOver', 132, 'balance', 'Leaning is fun until the bowl joins in.')
def _(c):
    c.look(4, 34, -14, 5).face(6, 'open', 5).k('side', 0, -2.5, 10, -2, 30, 9, 38, 11, 47, 13, 56, -9, 66, 5, 76, -5, 90, -2.5).k('px', 8, 0, 30, .016, 44, .018, 56, -.014, 66, .006, 78, 0).arm('L', 35, 'balance', 9, p=A([.356, -.118, .456])).arm('R', 20, 'balance', 12, p=A([.372, -.10, .390])).face(32, 'smile', 5)
    c.k('bside', 28, 0, 40, 9, 47, 15.5, 52, 14, 60, -7.5, 69, 4.5, 78, -2.4, 87, 1, 96, 0).face(42, 'gasp', 3).look(42, 34, -30, 3).arm('R', 44, 'up', 6).splash(47, .8, (.31, -.05), 'slosh').splash(60, .6, (-.31, -.05), 'slosh').event(60, 'knock', power=1.).arm('R', 56, 'rim_front', 8).arm('L', 60, 'rim', 9).face(56, 'effort', 4).look(56, 0, 0, 4).face(74, 'squeeze', 4).face(88, 'relief', 6).event(90, 'puff', power=.6).look(92, 26, -24, 4).look(104, -26, -24, 4).look(116, 0, 0, 5).face(114, 'shy', 5).face(125, 'calm', 6)
@clip('FallBack', 146, 'balance', 'Down he goes, bottom first, spoon last.', 'table')
def _(c):
    c.look(4, 0, 26, 5).face(8, 'open', 6).k('fwd', 0, 1.5, 6, 1.5, 24, -13, 32, -8, 38, -22, 46, -44, 50, -36, 56, -41, 84, -40, 96, -14, 106, 6, 116, 1.5).k('cf', 6, 0, 22, -12, 34, -6, 46, 14, 84, 16, 98, 0).k('Lp', 14, 0, 26, -20, 32, -8, 38, -30).k('Rp', 14, 0, 26, -20, 32, -8, 38, -30).face(26, 'gasp', 4)
    for i, f in enumerate((24, 30, 36)): c.arm('LR', f, 'up' if i != 1 else 'catch', 6)
    c.limp(38, 95, 8).k('pz', 36, 0, 46, .010, 51, .002, 57, .006, 84, .006, 98, 0).k('py', 30, 0, 46, .075, 84, .075, 100, 0).k('sq', 40, 1, 46, .88, 51, 1.05, 57, 1).event(46, 'land', power=1.).event(46, 'dust', power=.8).face(45, 'squeeze', 2).arm('LR', 43, 'stop', 7).face(58, 'dizzy', 5).look(58, 16, 14, 4).look(70, -16, 14, 4).look(82, 0, 0, 4).k('Lp', 46, -34, 58, -26, 64, -38, 70, -26, 82, -34, 94, 0).k('Rp', 46, -34, 55, -26, 61, -38, 67, -26, 82, -34, 94, 0)
    c.face(82, 'effort', 5).arm('LR', 80, 'reach', 9).k('Lp', 102, 0).step('L', 104, 6, 0, 0).step('R', 111, 6, 0, 0).arm('R', 99, 'balance', 8).arm('L', 103, 'poise', 8).face(104, 'surprise', 4).face(114, 'laugh', 5).arm('LR', 118, 'side', 13).face(136, 'calm', 7)
# ================================================================== hands
@clip('Greet', 100, 'hands', 'Hello. Yes, you.')
def _(c): c.look(2, 0, 4, 3).face(4, 'open', 4).face(12, 'happy', 5).arm('R', 8, 'wave', 11, wag=('wave', 17, 1.9, 50)).k('cs', 6, 0, 20, 5, 34, 3, 48, 6, 62, 3, 76, 0).k('sq', 6, 1, 12, .97, 20, 1.03, 28, 1).k('side', 0, -2.5, 20, -5, 60, -5, 76, -2.5).face(36, 'beam', 5).blink(30, 62).arm('R', 66, 'rim_front', 14).face(70, 'smile', 5).face(86, 'calm', 7).k('sts', 8, 0, 20, .05, 30, -.03, 40, .03, 52, -.02, 66, 0)
@clip('Point', 104, 'hands', 'That one. The one over there.')
def _(c): c.look(4, 34, 8, 4).face(6, 'open', 4).k('tw', 6, 0, 16, 14, 60, 14, 78, 0).arm('L', 10, 'point', 11, 'out', p=A([.334, -.158, .400]), f=A([.94, -.28, .18])).k('fwd', 0, 3, 14, 2, 22, 8, 60, 7, 78, 3).face(20, 'joy', 5).look(34, -6, 2, 4).face(34, 'open', 4, br=(8, 8)).arm('L', 38, 'point', 5, p=A([.316, -.156, .410]), f=A([.92, -.24, .30])).arm('L', 44, 'point', 5, p=A([.338, -.160, .400]), f=A([.94, -.28, .16])).look(46, 34, 8, 4).face(48, 'happy', 5).blink(35).arm('L', 64, 'rim', 14).look(70, 0, 0, 5).face(80, 'soft', 6).face(94, 'calm', 6)
@clip('ComeHere', 100, 'hands', 'Closer. The broth does not bite.')
def _(c): c.look(2, 0, 2, 3).face(4, 'soft', 5).arm('R', 6, 'offer', 12, wag=('beckon', 26, 1.7, 48), p=A([.250, -.262, .236])).k('cs', 6, 0, 18, -6, 40, 5, 58, -5, 76, 0).k('fwd', 0, 3, 18, 7, 58, 7, 78, 3).face(22, 'smile', 5).face(38, 'happy', 5).face(56, 'smug', 5).blink(37, 57).arm('R', 62, 'rim_front', 14).face(74, 'soft', 5).face(90, 'calm', 6)
@clip('Applause', 112, 'hands', 'His arms are too short to clap, so his belly helps.')
def _(c):
    c.face(3, 'beam', 5).arm('LR', 4, 'clap_open', 9); P = dict(d=(0, .003, .010)); O = {}
    for f in (15, 26): c.arm('LR', f, 'clap', 5, 'in', **P).arm('LR', f + 5, 'clap_open', 5, 'out', **O)
    c.face(30, 'confused', 5).look(26, -14, -16, 4).look(34, 14, -16, 4).look(42, 0, 0, 4).face(44, 'joy', 5); D = [dict(d=(0, 0, .012)), dict(off=.030, d=(0, 0, .012))]
    for i in range(9): f = 46 + i * 4; c.arm('L', f, 'rub', 3, 'io', **D[i % 2]).arm('R', f, 'rub', 3, 'io', **D[1 - i % 2]).k('sq', f + 3, .982 if i % 2 else 1.012); c.event(f + 3, 'pat', power=.4)
    c.k('sq', 88, 1).face(66, 'laugh', 5).k('cs', 44, 0, 54, 5, 64, -5, 74, 5, 86, 0).arm('L', 86, 'rim', 12).arm('R', 88, 'rim_front', 12).face(88, 'happy', 5).face(102, 'calm', 6)
@clip('Peekaboo', 116, 'hands', 'He is certain you cannot see him.')
def _(c): c.face(3, 'smug', 5).look(3, 0, 2, 3).arm('LR', 8, 'eyes', 11).face(10, 'squeeze', 5).k('pz', 8, 0, 22, .012, 52, .008, 58, .014, 66, 0).k('cf', 8, 0, 22, 4, 52, 5, 58, -6, 70, 0).k('sq', 20, 1, 30, .97, 38, 1, 50, .985, 57, 1.06, 66, .99, 74, 1).k('cs', 24, 0, 32, 4, 42, -4, 50, 0).arm('LR', 54, 'stop', 6, 'out', p=A([.255, -.235, .372])).face(54, 'laugh', 3).event(57, 'ripple', power=.6, at=(0, -.28)).k('stf', 50, 0, 58, -.10, 68, 0).face(74, 'beam', 5).arm('L', 80, 'rim', 13).arm('R', 82, 'rim_front', 13).face(90, 'happy', 5).face(106, 'calm', 6)
@clip('Count', 124, 'hands', 'One, two, three. That is all the fingers he trusts.')
def _(c):
    c.look(4, -20, 6, 4).face(4, 'focus', 5).arm('R', 6, 'count', 12, hand='fist')
    for i, (f, h) in enumerate(((22, 'one'), (40, 'two'), (58, 'three'))): c.arm('R', f, 'count', 6, hand=h).k('sq', f, .98, f + 4, 1.03, f + 10, 1).k('ct', f, 0, f + 5, (-6, 6, -6)[i], f + 14, 0).face(f, 'say', 4).face(f + 10, 'focus', 4)
    c.k('ct', 90, 0).look(72, 0, 4, 4).face(74, 'beam', 5).arm('R', 74, 'count', 7, hand='three', p=A([.310, -.215, .425])).k('cs', 72, 0, 82, 7, 92, 0).arm('R', 94, 'rim_front', 14).face(98, 'smile', 5).face(114, 'calm', 6).blink(73)
@clip('ThumbUp', 92, 'hands', 'Approved by the kitchen.')
def _(c): c.look(2, 0, 2, 3).face(4, 'smug', 5).k('cf', 4, 0, 12, 6, 20, -4, 30, 0).arm('L', 8, 'thumb', 9, 'out', p=A([.212, -.262, .312])); c.k('sq', 8, 1, 14, .96, 20, 1.04, 28, 1).face(20, dict(face_of('happy'), up=(-28, 40), lo=(-29, -14)), 4).face(34, 'beam', 5).arm('L', 40, 'thumb', 5, p=A([.212, -.266, .328])).arm('L', 46, 'thumb', 5, p=A([.212, -.262, .312])).arm('L', 60, 'rim', 13).face(66, 'happy', 5).face(80, 'calm', 7)
@clip('Whisper', 112, 'hands', 'The secret is a little more leek.')
def _(c):
    c.look(2, -34, 2, 3).look(12, 34, 2, 4).face(4, 'smug', 5).look(24, 0, 0, 4).k('fwd', 0, 3, 18, 3, 30, 13, 78, 13, 94, 3).k('ct', 18, 0, 30, -14, 78, -14, 94, 0).arm('R', 18, 'whisper', 12); m = face_of('say')
    for i, (o, w) in enumerate(((.012, .8), (.004, .95), (.015, .7), (.006, .9), (.011, .75), (.003, .9), (.014, .7), (.004, .9))): c.face(34 + i * 5, dict(m, o=o, w=w), 4)
    c.face(76, 'smile', 5).event(40, 'puff', power=.3).look(80, 0, 0, 4).arm('R', 80, 'rim_front', 14).face(88, dict(face_of('happy'), up=(40, -28), lo=(-14, -29)), 4).face(100, 'calm', 6)
# ================================================================== cooking
@clip('Stir', 168, 'cooking', 'Three slow turns, never fast: miso is shy.')
def _(c):
    f = bean_to_right(c, 3); th = lambda i: 33 + 9 * math.sin((i - 46) * 2 * math.pi / 26) * min(1, max(0, i - 46) / 6) * min(1, max(0, 124 - i) / 6); [c.k('px', i, -.092 * math.sin(rad(th(i))) * min(1, max(0, i - 27) / 12) * min(1, (142 - i) / 10)).k('py', i, .092 * math.cos(rad(th(i))) * min(1, max(0, i - 27) / 12) * min(1, (142 - i) / 10)) for i in range(24, 143, 2)]; c.k('pz', 26, 0, 40, -.022, 132, -.022, 142, 0); [c.k('cs', i, -(th(i) - 33) * .55).k('cf', i, 5 * math.cos((i - 46) * 2 * math.pi / 26) * min(1, max(0, i - 46) / 6) * min(1, max(0, 124 - i) / 6)) for i in range(40, 131, 2)]
    c.ladle(32, DIP(31, z=.375, r=.262), 11, 'bowl').ladle(43, DIP(), 6, 'bowl', (.18, -.15, .97), wag=lambda i: A(DIP(th(i + 43))) - A(DIP())).look(30, 24, -26, 5).face(34, 'focus', 6).k('tw', 28, 0, 42, -7, 120, -7, 134, 0).face(70, 'content', 8).face(104, 'happy', 6)
    for a in range(48, 124, 9): c.event(a, 'swirl', power=.5, at=DIP(th(a))[:2])
    c.splash(46, .35, DIP()[:2], 'plop').event(136, 'drip', at=DIP()[:2], power=.4, high=.12); c.ladle(125, DIP(45, z=.405, r=.218), 7, 'bowl'); lift(c, 132); bean_over(c, 132).arm('L', 145, 'rim', 13).face(142, 'open', 4).look(158, 0, 0, 6).face(158, 'calm', 6)
@clip('Serve', 202, 'cooking', 'For you. The first spoon is always for the guest.')
def _(c):
    c.look(2, 0, 2, 3).face(3, 'happy', 5); f = bean_to_right(c, 5); back(c, 26, 60, x=-.062, y=.078)
    c.ladle(34, DIP(36, z=.375, r=.250), 9, 'bowl', (.25, -.10, .96)).ladle(43, DIP(), 6, 'bowl', (.20, -.12, .97)).splash(47, .45, DIP()[:2], 'plop').k('fill', 46, 0, 53, 1).food(48, 0, 'ladle', 8, arc=.090).look(32, 20, -28, 5).face(34, 'focus', 6).k('fwd', 0, 3, 34, 4, 48, 5, 64, 1)
    c.ladle(55, DIP(z=.390), 7, 'bowl').ladle(62, (.200, -.310, .468), 10, 'bowl').event(61, 'drip', at=DIP()[:2], power=.4, high=.10).event(66, 'drip', at=DIP()[:2], power=.3, high=.14).event(64, 'steam', power=.8, src='ladle').look(60, 14, -8, 5).face(66, 'soft', 6)
    c.face(74, 'blow', 6).event(76, 'blow', src='mouth', power=.8).event(84, 'steam', power=.6, src='ladle').face(88, 'happy', 6).look(88, 0, 2, 5)
    c.ladle(92, (.262, -.392, .352), 14, 'chest').k('fwd', 92, 1, 106, 12, 138, 11, 152, 3).k('cf', 92, 0, 106, -6, 138, -6, 152, 0).arm('R', 92, 'offer', 13, p=A([.200, -.258, .276])).face(106, 'beam', 6).k('cs', 104, 0, 116, 5, 128, -4, 140, 0).blink(105, 126).face(124, 'open', 5, br=(10, 10)).event(110, 'steam', power=.7, src='ladle')
    c.look(140, 10, -10, 4).face(142, 'soft', 6).arm('R', 140, 'hold', 12); c.ladle(146, (.170, -.262, .450), 12, 'bowl').ladle(158, (.225, -.205, .420), 6, 'bowl', (-.30, -.42, .85)).k('fill', 159, 1, 166, 0).food(161, 0, 'back', 9, arc=.020).splash(169, .5, (.112, -.270), 'plop').k('py', 146, 0, 156, .05, 168, .05, 178, 0)
    lift(c, 168); bean_over(c, 164).arm('L', 177, 'rim', 13).look(192, 0, 0, 6).face(176, 'happy', 5).face(192, 'calm', 6)
@clip('Smell', 110, 'cooking', 'First the nose he does not have.')
def _(c): c.look(4, 0, -26, 5).k('fwd', 0, 3, 20, 13, 44, 14, 60, -5, 78, -4, 94, 3).k('cf', 4, 0, 20, 7, 44, 8, 60, -7, 78, -6, 94, 0).face(12, 'smell', 8).event(14, 'steam', power=1., at=(-.03, -.29)).event(34, 'steam', power=1., at=(.05, -.30)).k('sq', 20, 1, 26, 1.02, 30, 1.01, 36, 1.035, 40, 1.025, 48, 1.045, 62, .97, 76, 1).arm('L', 50, 'cheek', 12).arm('R', 52, 'cheek', 12).face(50, 'content', 8).face(64, 'relief', 6).look(56, 0, 0, 4).arm('L', 80, 'rim', 13).arm('R', 82, 'rim_front', 13).face(80, 'joy', 5).face(98, 'calm', 7).k('ct', 58, 0, 68, 6, 78, -4, 90, 0)
@clip('Taste', 162, 'cooking', 'Quality control. Somebody has to.')
def _(c):
    c.look(2, 0, 0, 3).face(3, 'smug', 5); f = bean_to_right(c, 3); back(c, 24, 54, x=-.062, y=.076); c.ladle(30, DIP(36, z=.375, r=.250), 9, 'bowl').ladle(39, DIP(), 5, 'bowl', (.18, -.10, .97)).splash(42, .4, DIP()[:2], 'plop').k('fill', 41, 0, 47, .8).look(28, 22, -28, 5).face(32, 'focus', 6)
    c.ladle(49, DIP(38, z=.425), 6, 'bowl').ladle(55, (.150, -.345, .345), 11, 'chest').event(56, 'drip', at=(.16, -.26), power=.4, high=.12).look(52, 12, -14, 5).face(60, 'blow', 6).event(62, 'blow', src='mouth', power=.6).event(60, 'steam', src='ladle', power=.7)
    c.arm('R', 66, 'offer', 11, p=A([.208, -.246, .288])).ladle(74, (.014, -.340, .330), 8, 'chest', (-.04, .16, .98)).face(76, 'slurp', 5).k('cf', 74, 0, 82, -3, 92, -6, 100, 0).k('fill', 82, .8, 92, .05, 96, 0).event(84, 'slurp', power=.6).ladle(93, (.236, -.330, .350), 10, 'chest').face(95, 'pout', 4, up=(-28, -28), lo=(-29, -29))
    for i in range(3): c.k('cs', 96 + i * 5, (3, -3, 2)[i])
    c.k('cs', 112, 0).face(108, 'gasp', 3, pup=1.2).look(106, 0, 6, 3).k('sq', 104, 1, 108, .95, 114, 1.05, 122, 1).face(116, 'joy', 5).k('ct', 114, 0, 122, 9, 132, -6, 142, 0); lift(c, 111); bean_over(c, 122).arm('L', 135, 'rim', 13).look(150, 0, 0, 6).face(152, 'calm', 6)
@clip('Season', 138, 'cooking', 'A pinch of something. He will not say what.')
def _(c):
    c.look(4, -20, 6, 4).face(4, 'cat', 5).arm('R', 8, at_('bowl', (.246, -.176, .500), (-.12, -.20, -.97), (.62, -.76, .06), 'pinch', (.7, .2, .5)), 13, wag=((1, 0, .3), .009, 3.4, 54)).k('cs', 8, 0, 22, 7, 60, 7, 78, 0).k('ct', 8, 0, 22, -8, 60, -8, 78, 0).k('px', 8, 0, 22, .048, 60, .048, 78, 0).k('fwd', 0, 3, 22, 6, 62, 6, 80, 3).look(20, -23, -12, 5).face(22, 'focus', 6)
    for i in range(12): c.event(24 + i * 3, 'salt', power=.4, src='hand_R')
    c.face(62, 'happy', 6).arm('R', 66, 'rim_front', 14).look(66, 0, 0, 5).k('stf', 70, 0, 80, .04, 92, 0).face(80, 'smell', 6).event(82, 'steam', power=.8, at=(0, -.29)).face(100, 'beam', 5).arm('L', 98, 'thumb', 9, p=A([.212, -.262, .312])).arm('L', 116, 'rim', 13).face(124, 'calm', 7).blink(99)
# ================================================================== ingredients
@clip('PickBean', 150, 'ingredients', 'He counts his treasure. One. Still one.')
def _(c): c.look(4, 26, 20, 4).face(5, 'happy', 5); f = bean_to_hand(c, 8); c.look(f, 14, -14, 5).face(f + 2, 'soft', 5).k('cf', f, 0, f + 10, 7, 84, 8, 100, 0).k('cs', f, 0, f + 10, 5, 84, 5, 100, 0).arm('R', f + 6, 'hug', 12, hand='one', p=A([.113, -.252, .318]), f=A([-.72, -.62, .10]), b=A([.10, -.30, .95]), wag=((1, .2, 0), .010, 1.8, 34)).face(48, 'joy', 6).face(66, 'content', 7).arm('L', 62, 'cheek', 13, hand='cup', p=A([.204, -.262, .266])).k('ct', 62, 0, 76, 8, 94, 8, 108, 0).arm('R', 74, 'rim_front', 14); bean_to_ladle(c, 104); c.arm('L', 134, 'rim', 13).face(108, 'happy', 6).look(126, 0, 0, 5).face(138, 'calm', 7)
@clip('CatchBean', 104, 'ingredients', 'Up it goes. He looks very calm about it.')
def _(c): c.look(4, 26, 24, 4).face(6, 'focus', 5).k('sq', 8, 1, 18, .92, 23, 1.07, 32, 1.01, 45, 1.03, 49, .94, 56, 1.02, 64, 1).ladle(8, (.290, -.090, .560), 11, 'chest').ladle(19, (.300, -.090, .690), 5, 'chest', kind='in').bean(24, 'fly', spin=16.).look(24, 22, 30, 3).face(24, 'gasp', 4).ladle(25, (.310, -.085, .640), 12, 'chest').ladle(42, (.296, -.070, .665), 4, 'chest').bean(46, 'ladle').ladle(46, (.300, -.075, .555), 5, 'chest', kind='out').ladle(52, None, 14).look(46, 26, 18, 3).face(46, 'squeeze', 3).event(46, 'tap', power=.5).face(54, 'beam', 5).arm('R', 56, 'cheer', 9).k('cs', 54, 0, 64, 6, 78, 0).look(60, 0, 2, 4).arm('R', 74, 'rim_front', 14).face(78, 'smug', 5).face(94, 'calm', 6).arm('L', 18, 'reach', 9, hand='cup', p=A([.262, -.225, .355])).arm('L', 60, 'rim', 13)
@clip('DropBean', 176, 'ingredients', 'Gone. For almost two seconds.')
def _(c):
    c.face(3, 'smile', 5).look(4, -26, 6, 4).k('cs', 6, 0, 18, -7, 30, 0).ladle(12, (.262, -.215, .560), 10, 'chest', (-.05, -.10, 1.)).ladle(23, (.255, -.225, .550), 6, 'chest', (-.45, -.55, .62)); S = (.125, -.222)
    c.bean(29, 'fly', spin=9.).bean(37, 'soup', p=S).splash(37, .7, S, 'plop').look(33, 24, -28, 3).face(37, 'gasp', 3).k('sq', 36, 1, 40, .95, 45, 1.05, 52, 1).arm('LR', 38, 'cheek', 8, off=.015).ladle(38, None, 14).face(54, 'worry', 6).look(54, 20, -30, 5).k('cf', 50, 0, 62, 9, 110, 9, 124, 0)
    back(c, 60, 98, x=-.048, y=.080); c.ladle(66, DIP(30, z=.375, r=.250), 11, 'bowl', (.1, -.25, .96)).ladle(77, DIP(30, z=.282, r=.228), 6, 'bowl', (.12, -.12, .98)).face(70, 'focus', 6).splash(80, .35, S, 'plop').bean(79, 'fly', spin=1.5).bean(84, 'ladle').arm('L', 50, 'poise', 9).arm('L', 59, 'aside', 12).arm('R', 58, 'rim', 16).ladle(90, DIP(42, z=.470, r=.262), 10, 'bowl').event(94, 'drip', at=DIP(30)[:2], power=.5, high=.12).event(99, 'drip', at=DIP(30)[:2], power=.4, high=.16).event(105, 'drip', at=DIP(30)[:2], power=.3, high=.2)
    c.face(92, 'happy', 5).ladle(102, (.196, -.350, .440), 14, 'chest').look(104, 14, 6, 5).arm('L', 108, 'offer', 12, hand='soft', p=A([.200, -.262, .288])).face(112, 'relief', 6).k('ct', 116, 0, 126, 8, 140, 0).face(126, 'content', 7).ladle(142, None, 14).arm('L', 142, 'rim', 13).arm('R', 146, 'rim_front', 12).look(146, 0, 0, 5).face(150, 'joy', 5).face(166, 'calm', 6)
@clip('TossBean', 126, 'ingredients', 'Hand, ladle, hand. A small circus.')
def _(c):
    c.look(2, 24, 16, 4).face(4, 'focus', 5); f = bean_to_hand(c, 4, 'offer'); c.k('sq', f + 2, 1, f + 8, .95, f + 13, 1.04, f + 22, 1)
    c.arm('L', f + 2, 'offer', 7, p=A([.200, -.275, .262])).arm('L', f + 9, 'catch', 4, 'in', p=A([.212, -.258, .340])).bean(f + 13, 'fly', spin=13.).bean(f + 28, 'hand', **PALM).arm('L', f + 15, 'offer', 11, p=A([.205, -.262, .275])).arm('L', f + 28, 'offer', 4, 'out', p=A([.198, -.276, .276])).look(f + 13, 20, 26, 3).face(f + 13, 'gasp', 4).look(f + 26, 20, -8, 3).face(f + 29, 'beam', 4)
    g = f + 40; c.arm('L', g - 4, 'offer', 5, p=A([.198, -.276, .276])).arm('L', g + 1, 'catch', 4, 'in', p=A([.214, -.254, .345])).bean(g + 5, 'fly', spin=15.).bean(g + 21, 'ladle').look(g + 5, 24, 28, 3).k('sq', g - 4, 1, g + 1, .95, g + 6, 1.04, g + 14, 1).ladle(g + 21, (.302, -.066, .600), 3, 'chest', kind='out').ladle(g + 25, None, 12).event(g + 21, 'tap', power=.5).face(g + 6, 'open', 4).face(g + 22, 'joy', 4).look(g + 24, 0, 2, 4).arm('L', g + 10, 'cheer', 11).arm('R', g + 20, 'cheer', 8).arm('L', g + 36, 'rim', 13).arm('R', g + 38, 'rim_front', 13).face(g + 46, 'calm', 7)
@clip('Nibble', 128, 'ingredients', 'The tofu was right there. It practically asked.')
def _(c):
    c.look(4, -22, -26, 4).look(14, 30, 0, 4).look(24, -30, 0, 4).face(6, 'smug', 6).look(34, -24, -24, 5)
    c.k('fwd', 0, 3, 34, 3, 46, 9, 60, 5, 84, 3).k('tw', 34, 0, 46, -20, 62, 0).k('px', 34, 0, 46, .012, 60, 0).k('py', 34, 0, 46, .014, 60, 0).arm('R', 33, at_('bowl', (.230, -.178, .410), (.05, -.62, -.78), (.10, -.80, .58), 'pinch', (.7, .2, .5)), 12).event(45, 'ripple', power=.4, at=(-.246, -.154)).food(43, 2, 'hand_R', 5, o=(.044, .012, -.061)).face(44, 'focus', 5).look(50, -8, -14, 4)
    c.arm('R', 50, at_('bowl', (.236, -.226, .480), (.05, -.62, -.78), (.10, -.80, .58), 'pinch', (.7, .2, .5)), 6).arm('R', 57, 'mouth', 9, hand='pinch', p=A([.182, -.298, .324])).look(56, -16, 4, 4).face(60, 'gasp', 5, o=.040).arm('R', 66, 'mouth', 4, 'out', hand='open', p=A([.196, -.290, .352])).food(68, 2, 'mouth', 8, arc=.030, kind='lin', out=.045, small=.55).look(70, 0, 0, 4)
    for i in range(5): c.face(77 + i * 5, dict(face_of('pout' if i % 2 else 'content'), up=(-28, -28), lo=(-29, -29), c=.004), 4)
    c.arm('R', 78, 'rim_front', 14).face(103, 'surprise', 4).look(103, 0, 4, 3).face(113, 'shy', 5).look(112, -26, -8, 5).food(104, 2, 'new', 9).event(107, 'ripple', power=.3, at=(-.246, -.154)).look(120, 0, 0, 5).face(120, 'calm', 6)
# ================================================================== play
@clip('Dance', 160, 'playful', 'Four beats, two feet, no plan.', 'table')
def _(c):
    c.face(2, 'smile', 6).face(44, 'joy', 6).face(80, 'happy', 6).face(116, 'laugh', 6).face(142, 'smile', 6).face(152, 'calm', 6); U, D = dict(p=A([.318, -.130, .440])), dict(p=A([.300, -.150, .215]))
    c.k('sq', 2, 1)
    for b in range(11):
        f = 8 + b * 12; s = 1 if b % 2 == 0 else -1; c.k('sq', f, .955, f + 6, 1.035).k('side', f, 0, f + 6, 7 * s).k('px', f + 6, .024 * s, f, 0).k('cs', f, 0, f + 6, -9 * s).k('ct', f + 6, 5 * s, f, 0); S = 'R' if s > 0 else 'L'; c.step(S, f + 1, 9, 0, 0, 0, .030); q = b // 4
        if q == 0: c.arm('L', f, 'stop', 9, hand='soft', **(U if s > 0 else D)).arm('R', f, 'stop', 9, hand='soft', **(D if s > 0 else U))
        elif q == 1: c.arm('L', f, 'belly' if s > 0 else 'out', 9).arm('R', f, 'out' if s > 0 else 'belly', 9)        # drums on his belly
        else: c.arm('L', f, 'hips' if s > 0 else 'wave', 9).arm('R', f, 'wave' if s > 0 else 'hips', 9)
    c.k('sq', 140, .965, 146, 1.02, 153, 1).k('side', 140, 0).k('px', 140, 0).k('cs', 140, 0).k('ct', 140, 0).arm('LR', 141, 'side', 13)
@clip('Celebrate', 116, 'playful', 'Nobody knows what for. It is a good party.', 'table')
def _(c):
    c.face(3, 'surprise', 4).face(10, 'beam', 4).arm('LR', 4, 'pocket', 8); jump(c, 16, 11, dip=.15, tuck=.7); c.arm('LR', 11, 'cheer', 10).face(16, 'laugh', 4).event(18, 'confetti', power=1.).arm('L', 27, 'poise', 5).arm('R', 27, 'balance', 5).arm('LR', 33, 'cheer', 7); jump(c, 40, 11, dip=.13, tuck=.8, ant=6); c.k('yaw', 40, 0, 52, -360).k('yaw', c.n, -360).event(42, 'confetti', power=.8)
    c.step('L', 55, 6, .02, 0, -360).step('R', 62, 6, 0, 0, -360).arm('L', 54, 'cheer', 8, wag=('wave', 14, 2.2, 26)).arm('R', 56, 'hips', 8).k('cs', 54, 0, 62, 7, 72, -6, 82, 5, 92, 0).step('L', 80, 6, 0, 0, -360).face(64, 'joy', 5).arm('LR', 88, 'side', 13).face(94, 'happy', 5).face(108, 'calm', 6)
@clip('Sneeze', 112, 'playful', 'Pepper. It is always the pepper.')
def _(c): c.face(4, 'confused', 5).k('cf', 6, 0, 16, -5, 20, -3, 30, -10, 34, -8, 44, -15, 48, 16, 56, 11, 72, 0).k('sq', 6, 1, 16, 1.03, 20, 1.02, 30, 1.055, 34, 1.045, 44, 1.07, 48, .91, 55, 1.04, 64, 1).face(12, 'gasp', 6, up=(20, 16), lo=(-30, -30), pup=.9).face(24, 'yawn', 6, o=.034).face(38, 'yawn', 5, o=.046).arm('R', 14, 'mouth', 11, hand='flat', off=.017, d=(0, -.010, -.032)).face(47, 'squeeze', 2).event(48, 'sneeze', power=1.).splash(48, .7, (0, -.29), 'slosh').k('stf', 40, 0, 45, -.12, 50, .28, 62, -.05, 74, 0).face(58, 'dizzy', 5).look(60, 14, 0, 4).look(68, 0, 0, 4).arm('R', 62, 'rub', 9, hand='one', p=A([.146, -.244, .306]), f=A([-.72, -.30, .55]), wag=((1, 0, 0), .009, 3., 18)).face(78, 'relief', 5).arm('R', 82, 'rim_front', 13).face(90, 'shy', 5).face(104, 'calm', 6)
@clip('Splash', 116, 'playful', 'This is what baths are for.')
def _(c):
    c.look(2, -26, -24, 4).face(4, 'smug', 5).look(14, 26, -24, 4).look(22, 0, 0, 3).arm('LR', 8, 'cheer', 11, p=A([.330, -.140, .430])).face(18, 'beam', 5); H = [at_('bowl', (.236, -.222, .372 + z), (.20, -.72, -.30 + z * 3), (.05, -.30, .95), 'splay', (.8, .3, .3)) for z in (0., .115)]
    for i in range(6): f = 22 + i * 8; a, b = ('L', 'R') if i % 2 == 0 else ('R', 'L'); c.arm(a, f - 3 * (i == 0), H[0], 6 + 3 * (i == 0), 'in').arm(b, f - 3 * (i == 0), H[1], 7 + 3 * (i == 0)).splash(f + 5, .75 + .05 * i, ((.20, -.20)[i % 2], -.27), 'slap').k('side', f + 4, (5, -5)[i % 2]).k('sq', f + 5, .975, f + 1, 1.015)
    c.face(30, 'laugh', 5).k('side', 74, 0, 84, -2.5).k('sq', 78, 1).arm('LR', 70, 'eyes', 9).face(70, 'squeeze', 4).k('ct', 70, 0, 74, 11, 78, -11, 82, 9, 86, -6, 90, 0).arm('L', 84, 'rim', 12).arm('R', 86, 'rim_front', 12).face(92, 'joy', 5).face(106, 'calm', 7)
@clip('Bubbles', 132, 'playful', 'Chin down, lips closed, very scientific.')
def _(c):
    c.look(3, 0, -10, 4).face(5, 'smug', 6).k('pz', 6, 0, 24, -.032, 84, -.032, 98, .010, 108, 0).k('fwd', 0, 3, 24, 11, 84, 11, 98, 0, 110, 3).k('cf', 6, 0, 24, 15, 84, 15, 98, 0).arm('L', 4, 'rim', 10).arm('R', 4, 'rim', 10).face(22, 'blow', 6, up=(40, 40), lo=(-40, -40))
    for i in range(13): c.event(28 + i * 4, 'bubble', power=.4 + .1 * (i % 3), at=(.02 * math.sin(i * 2.4), -.285)); c.k('sq', 28 + i * 4, .99 if i % 2 else 1.005)
    c.k('sq', 84, 1).look(44, -24, 0, 5).look(60, 24, 0, 5).look(76, 0, 4, 4).face(66, 'pout', 6).face(84, 'gasp', 4).event(92, 'steam', power=.8, at=(0, -.3)).face(98, 'joy', 5).arm('R', 104, 'rim_front', 10).face(118, 'calm', 8)
@clip('Drizzle', 150, 'playful', 'One drop. Two drops. A whole ladle.')
def _(c):
    c.look(3, 0, 26, 4).event(6, 'drip', at=(.10, -.27), power=.4, high=.5).event(13, 'drip', at=(-.15, -.24), power=.4, high=.5).face(8, 'surprise', 4); f = bean_to_hand(c, 14)
    c.ladle(f + 3, (.040, -.165, .735), 15, 'chest').look(f + 8, 2, 24, 5).face(f + 14, 'content', 6).k('fill', f + 18, 0, f + 58, 1)
    for i in range(8): c.event(f + 17 + i * 5, 'tap', power=.25)
    c.k('cs', f + 12, 0, f + 24, 4, f + 38, -4, f + 50, 0).face(f + 30, 'smug', 6).arm('R', f + 26, 'palm_up', 11).look(f + 32, -26, 8, 5).arm('R', f + 46, 'rim_front', 13).look(f + 50, 2, 24, 4).face(f + 52, 'worry', 5)
    g = f + 60; c.ladle(g, (.030, -.225, .705), 6, 'chest', (0., -.96, .28)).k('fill', g + 2, 1, g + 9, 0).splash(g + 9, .8, (.02, -.29), 'plop').face(g + 5, 'squeeze', 3).k('sq', g + 4, 1, g + 9, .94, g + 14, 1.03, g + 20, 1).k('ct', g + 10, 0, g + 14, 10, g + 18, -10, g + 22, 8, g + 26, -5, g + 30, 0).ladle(g + 14, None, 15)
    bean_back(c, g + 24); c.face(g + 24, 'dizzy', 5).look(g + 34, 0, 0, 5).face(g + 36, 'shy', 5).face(g + 46, 'calm', 6)
# ================================================================== presentation
@clip('HeroPose', 110, 'presentation', 'His good side. They are all his good side.', 'table')
def _(c): c.face(3, 'cat', 5).k('sq', 4, 1, 12, .92, 19, 1.05, 28, 1.01, 80, 1.01, 94, 1).arm('L', 8, 'hips', 11).arm('R', 9, 'thumb', 11, 'out', p=A([.235, -.255, .320])).k('ct', 8, 0, 20, 12, 78, 12, 94, 0).k('cs', 8, 0, 20, -7, 78, -7, 94, 0).k('px', 8, 0, 20, .018, 78, .018, 94, 0).k('yaw', 8, 0, 20, -14, 76, -14, 92, 0).step('R', 11, 8, -.018, -.02, -30, .03).step('L', 78, 7, 0, 0, 0, .02).step('R', 85, 7, 0, 0, 0, .02).face(20, 'smile', 5).face(38, dict(face_of('happy'), up=(-28, 40), lo=(-29, -14)), 4).face(52, 'beam', 5).look(20, 10, 4, 4).look(78, 0, 0, 5).k('stf', 10, 0, 20, -.06, 78, -.05, 94, 0).arm('LR', 80, 'side', 14).face(94, 'calm', 8)
@clip('Turntable', 192, 'presentation', 'Every side, no hurry.', loop=True)
def _(c): [c.k('byaw', f, 360 * f / 192) for f in range(0, 193, 6)]; c.face(14, 'soft', 10).blink(40, 104, 158).face(66, 'smile', 10).face(126, 'soft', 10).face(168, 'calm', 12)
@clip('Bow', 100, 'presentation', 'Thank you for eating slowly.', 'table')
def _(c): c.look(2, 0, 0, 3).face(4, 'soft', 6).arm('LR', 4, 'back', 12).k('sq', 6, 1, 14, 1.03, 30, .97, 56, .97, 70, 1.02, 80, 1).k('fwd', 0, 1.5, 12, -2, 30, 32, 54, 33, 72, -1, 82, 1.5).k('cf', 12, 0, 32, 10, 54, 11, 72, 0).k('py', 12, 0, 30, .035, 54, .035, 72, 0).face(22, 'content', 7).face(68, 'happy', 6).arm('LR', 72, 'side', 13).face(88, 'calm', 7)
@clip('Goodbye', 128, 'presentation', 'Come back while it is hot.')
def _(c): c.look(2, 0, 2, 3).face(4, 'happy', 5).arm('L', 6, 'wave', 12, wag=('wave', 19, 1.6, 70)).arm('R', 9, 'wave', 12, wag=('wave', 15, 1.6, 66)).k('cs', 6, 0, 22, 6, 40, -6, 58, 6, 76, -3, 92, 0).face(26, 'laugh', 5).face(46, 'beam', 5).face(66, 'soft', 6, br=(14, 14)).k('pz', 60, 0, 78, -.022, 96, -.018, 112, 0).arm('L', 82, 'rim', 14).arm('R', 85, 'rim_front', 14).event(90, 'puff', power=.4).face(86, 'smile', 6).face(114, 'calm', 8).blink(64, 104)
# ================================================================== links between bath and table: not in the library, the page plays them when a clip starts at the other place
@clip('HopOut', 50, 'link', '', end='table')
def _(c): c.look(1, -30, -6, 3).face(1, 'focus', 4).k('sq', 1, 1, 8, .86, 12, 1.11, 20, 1.01, 27, 1.05, 30, .86, 35, 1.05, 41, 1).k('tuck', 11, 0, 18, .95, 28, 0).k('ride', 0, 1, 10, 1, 15, 0).move(11, 28, (*TABLE[:2], 0), 'jump').splash(11, 1., (0, -.05)).arm('LR', 7, 'up', 12).face(11, 'joy', 4).arm('LR', 25, 'out', 8).event(28, 'land', power=.9).event(33, 'drip', at=(-.66, -.36), power=.4, high=.1).look(28, 0, 0, 5).arm('LR', 34, 'side', 12).face(38, 'calm', 8).k('side', 11, 0, 18, 7, 28, 0).k('bside', 10, 0, 14, 2.2, 19, -1.4, 25, .6, 31, 0)
@clip('HopIn', 52, 'link', '', 'table', 'bath')
def _(c): c.look(1, 30, 0, 3).face(1, 'focus', 4).arm('LR', 1, 'pocket', 7).k('sq', 1, 1, 8, .85, 12, 1.12, 20, 1.01, 28, 1.03, 31, .85, 36, 1.07, 43, 1).k('tuck', 11, 0, 18, 1, 26, .7, 29, 0).k('ride', 0, 0, 27, 0, 31, 1).move(11, 29, (0, 0, form.BATH), 'jump').arm('LR', 8, 'up', 11).face(11, 'joy', 4).splash(29, 1.4, (0, -.05), 'dive').event(29, 'land', power=1.).look(28, 0, 0, 4).arm('L', 33, 'rim', 13).arm('R', 35, 'rim_front', 13).face(30, 'squeeze', 2).face(37, 'happy', 5).face(45, 'calm', 6).k('side', 11, 0, 18, -7, 29, 0).k('bside', 28, 0, 32, -2.6, 37, 1.8, 43, -.8, 49, 0)
