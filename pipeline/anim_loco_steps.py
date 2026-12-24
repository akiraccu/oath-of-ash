"""Footwork for one-shots: exact plants (nothing slides), heel-off / swing / heel-strike, plus small pose tools."""
from anim_loco_gait import *
from scipy.interpolate import PchipInterpolator, CubicSpline
def ease(t, a, b): return smooth(np.clip((np.asarray(t, float)-a)/max(b-a, 1e-6), 0, 1))
def track(ts, keys):
    """monotone smooth curve through (t, value) keys; value may be a vector. holds outside"""
    k = sorted(keys, key=lambda x: x[0]); t = np.array([a for a, _ in k], float); v = np.array([np.atleast_1d(b) for _, b in k], float); return PchipInterpolator(t, v, axis=0)(np.clip(ts, t[0], t[-1])) if len(t) > 1 else np.repeat(v, len(ts), 0)
def flat_pose(x, z, yaw, pitch, lift=0., roll=0.):
    """ankle position + rotation of a foot whose flat ankle sits over (x,z): + pitch pivots on the ball, - pitch on the heel"""
    Y = ry(np.array([yaw]))[0]; q = Y@rx(np.array([pitch]))[0]@rz(np.array([roll]))[0]; piv = RB if pitch > 0 else HEEL; return np.array([x, ANK+lift, z])+Y@piv-q@piv, q
class Steps:
    """feet as (x, z, yaw). step(foot, t0, t1, to) leaves the ground at t0 and touches down at t1. pitch(foot, [(t, deg)]) = heel height while planted (kneeling, on the toes)."""
    def __init__(s, dur, l, r, fps=60): s.F = int(round(dur*fps))+1; s.ts = np.arange(s.F)/fps; s.p = {'l': [(-9., tuple(l))], 'r': [(-9., tuple(r))]}; s.sw = {'l': [], 'r': []}; s.pk = {'l': [], 'r': []}; s.rk = {'l': [], 'r': []}
    def step(s, foot, t0, t1, to, lift=.09, off=34, land=-13, pre=.17, post=.10, side=0., peak=.42, rel=None):
        """rel = root path (F,) in z: an airborne foot travels with the body (hops)"""
        s.sw[foot].append(dict(rel=rel, t0=t0, t1=t1, to=tuple(to), lift=lift, off=off, land=land, pre=pre, post=post, side=side, peak=peak)); return s
    def pitch(s, foot, keys): s.pk[foot] += keys; return s
    def roll(s, foot, keys): s.rk[foot] += keys; return s
    def contacts(s): return sorted(round(w['t1'], 3) for f in 'lr' for w in s.sw[f])
    def build(s):
        """-> feet dict for Act2.feet"""
        o = {}; s.on = {}
        for f in 'lr':
            sw = sorted(s.sw[f], key=lambda w: w['t0']); cur = s.p[f][0][1]; pk = list(s.pk[f]); P = np.zeros((s.F, 3)); M = np.zeros((s.F, 3, 3)); toe = np.zeros(s.F); on = np.ones(s.F, bool)
            keys = [] if pk and min(k[0] for k in pk) <= 0 else [(-1., 0.)]
            for w in sw: keys += [(w['t0']-w['pre'], None), (w['t0'], w['off']), (w['t0']+(w['t1']-w['t0'])*.22, w['off']*1.25+6 if w['off'] > 0 else w['off']), (w['t0']+(w['t1']-w['t0'])*.62, w['off']*.25), (w['t0']+(w['t1']-w['t0'])*.88, w['land']), (w['t1'], w['land'])]+([(w['t1']+w['post'], 0.)] if w['post'] is not None else [])
            keys += pk; keys = sorted([k for k in keys if k[1] is not None or True], key=lambda k: k[0]); kk = []
            for t, v in keys:   # None = keep whatever it was
                v = (kk[-1][1] if kk else 0.) if v is None else v
                if kk and t-kk[-1][0] < 1e-3: kk[-1] = (kk[-1][0], v)
                else: kk.append((t, v))
            pit = track(s.ts, kk)[:, 0]; rl = track(s.ts, s.rk[f])[:, 0] if s.rk[f] else np.zeros(s.F); pt = lambda t: float(np.interp(t, s.ts, pit)); 
            seg = []; t_ = -9.
            for w in sw: seg.append((t_, w['t0'], cur, None)); seg.append((w['t0'], w['t1'], cur, w)); cur = w['to']; t_ = w['t1']
            seg.append((t_, 1e9, cur, None))
            for a, b, c, w in seg:
                m = np.where((s.ts >= a-1e-9) & (s.ts < b-1e-9 if w or b < 1e8 else True))[0]
                for i in m:
                    if w is None: P[i], M[i] = flat_pose(*c, pit[i], roll=rl[i]); toe[i] = max(pit[i], 0) if pit[i] > 0 else 0
                    else:
                        A, _ = flat_pose(*c, pt(a)); B, _ = flat_pose(*w['to'], pt(b)); u = (s.ts[i]-a)/(b-a); h = u*u*(3-2*u)*.6+(u**3*(10-15*u+6*u*u))*.4; bump = np.sin(np.pi*u**(np.log(.5)/np.log(w['peak']))) if 0 < u < 1 else 0.
                        y = c[2]+(w['to'][2]-c[2])*smooth(u); e = np.array([np.cos(np.radians(y)), 0, -np.sin(np.radians(y))])*(1 if f == 'l' else -1); P[i] = A+(B-A)*[h, u*u*(3-2*u), h]+[0, w['lift']*bump, 0]+e*w['side']*bump
                        if w['rel'] is not None:
                            rz_ = lambda t: float(np.interp(t, s.ts, w['rel'])); q = rz_(s.ts[i])+(B[2]-rz_(b)); g1, g2 = smooth(min(1, u/.55)), smooth(np.clip((u-.62)/.38, 0, 1)); q = q*(1-g2)+B[2]*g2; P[i, 2] = A[2]*(1-g1)+q*g1
                        M[i] = ry(np.array([y]))[0]@rx(np.array([pit[i]]))[0]; on[i] = False
                        toe[i] = max(pt(a), 0)*(1-smooth(min(1, u/.45)))+8*np.sin(np.pi*u)+max(pt(b), 0)*smooth(np.clip((u-.45)/.5, 0, 1))
            o[f] = (P, M, M@rx(-toe)); s.on[f] = on
        return o
def foot_keys(ts, keys, stops=()):
    """one foot through free space: [(t, (x, y, z) of the ankle, (yaw, pitch, roll), toe bend)] -> (pos, rot, ball) for Act2.feet. Keys that repeat a position are a real plant."""
    import animkit as AK_; p = track(ts, [(k[0], k[1]) for k in keys]); q = AK_.Track(True)
    for k in keys: q.add(k[0], R.from_matrix(k[2] if np.ndim(k[2]) == 2 else yprM(np.array([k[2]], float))[0]), k[0] in stops)
    m = q.eval(ts).as_matrix(); toe = track(ts, [(k[0], k[3]) for k in keys])[:, 0]; return p, m, m@rx(-toe)
def stitch(ts, a, b, t0, t1):
    """one foot: track a until t0, then b from t1 on"""
    w = ease(ts, t0, t1); return (a[0]*(1-w)[:, None]+b[0]*w[:, None],)+tuple(a[j]@Rv(rv_(a[j].transpose(0, 2, 1)@b[j])*w[:, None]) for j in (1, 2))
CORE = ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head')
def pose_of(c, f=-1, y=None, x=None, z=None):
    """the trunk of one frame of any clip as a key for keyed(); y/x/z replace the pelvis position"""
    c = common(c); f = f % c.frames; P, M = fkb(Clip('p', SK, c.rot[f:f+1], {k: v[f:f+1] for k, v in c.pos.items()})); Y = M[0, 0]@R0M['root'].T; D = [Y.T@M[0, IX[n]]@R0M[n].T for n in CORE]; pp = Y.T@(P[0, IX['pelvis']]-P[0, 0]*[1, 0, 1]); pp = np.array([a if b is None else b for a, b in zip(pp, (x, y, z))])
    return pp, [D[0]]+[D[i].T@D[i+1] for i in range(5)]
def pose_key(y, z, rot, chest, head, x=0.):
    """same from animkit's euler channels (absolute pelvis height)"""
    m = lambda e: yprM(np.array([e], float))[0]; cv, hv = rv_(m(chest)[None])[0], rv_(m(head)[None])[0]; C = [Rv(cv[None]*k)[0] for k in (.28, .62, 1.)]; H = [Rv(hv[None]*k)[0] for k in (.4, 1.)]
    return np.array([x, y, z], float), [m(rot), C[0], C[0].T@C[1], C[1].T@C[2], H[0], H[0].T@H[1]]
def tilt(pose, chest=(0, 0, 0), head=(0, 0, 0), dy=0.):
    """a key pose with the ribcage and the head turned a little further (yaw, pitch, roll)"""
    m = lambda e, k: yprM(np.array([e], float)*k)[0]; r = list(pose[1]); r[1] = r[1]@m(chest, .5); r[2] = r[2]@m(chest, .5); r[4] = r[4]@m(head, .4); r[5] = r[5]@m(head, .6); return pose[0]+[0, dy, 0], r
def keyed(name, ts, keys):
    """trunk interpolated joint by joint between keys [(t, pose_of/pose_key)] -> base clip (arms and legs are rest pose: give them channels)"""
    import animkit as AK_; keys = sorted(keys, key=lambda k: k[0]); F = len(ts); pp = track(ts, [(t, k[0]) for t, k in keys]); rot = np.repeat(SK.r[None], F, 0); G = R0M['root']
    pr = np.repeat(G[None], F, 0); D = np.repeat(np.eye(3)[None], F, 0)
    for i, n in enumerate(CORE):
        q = AK_.Track(True); [q.add(t, R.from_matrix(k[1][i])) for t, k in keys]; D = D@q.eval(ts).as_matrix(); g = D@R0M[n]; rot[:, IX[n]] = R.from_matrix(pr.transpose(0, 2, 1)@g).as_quat(); pr = g
    return Clip(name, SK, rot, {'root': np.zeros((F, 3)), 'pelvis': np.einsum('ji,fj->fi', G, pp)}, 60)
# ---------- clip surgery ----------
def rebase(c, ts_src):
    """sample a clip at the given source times (s)"""
    return sample(common(c), np.asarray(ts_src)*c.fps)
def mirror2(c, name=None):
    """left-right mirrored clip (animkit.mirror trips over the one-sided shield socket)"""
    c = common(c); S = np.diag([-1., 1, 1]); P, M = fkb(c); sw = lambda n: n[:-1]+('r' if n.endswith('_l') else 'l') if n.endswith(('_l', '_r')) and n != 'shield_l' else n; G = np.zeros_like(M); rot = c.rot.copy()
    for n, i in IX.items(): m = sw(n); G[:, IX[m]] = S@(M[:, i]@R0M[n].T)@S@R0M[m]
    for i, p in enumerate(SK.parent): rot[:, i] = R.from_matrix(G[:, i] if p < 0 else G[:, p].transpose(0, 2, 1)@G[:, i]).as_quat()
    rot[:, IX['shield_l']] = SK.r[IX['shield_l']]; return Clip(name or c.name, SK, rot, {k: v*np.array([-1., 1, 1]) for k, v in c.pos.items()}, c.fps, c.loop, c.events)
def static(c, f=0): return Clip(c.name, SK, common(c).rot[f:f+1], {k: v[f:f+1] for k, v in c.pos.items() if k != 'root'}, c.fps)
def blend_to(c, pose, w, bones=None):
    """blend towards a (static or equally long) pose clip with per-frame weight; root motion untouched"""
    return mix(c, pose, w, bones)
def add_rot(c, bone, eul, w=1.):
    """extra rotation (yaw,pitch,roll deg, actor space, applied about the bone's joint) for a bone and everything below it; eul (3,) or (F,3)"""
    F = c.frames; e = np.broadcast_to(np.asarray(eul, float), (F, 3))*np.broadcast_to(np.asarray(w, float), (F,))[:, None]; P, M = fkb(c); i = IX[bone]; p = SK.parent[i]; Ry = M[:, 0]@R0M['root'].T; D = Ry@yprM(e)@Ry.transpose(0, 2, 1); rot = c.rot.copy(); rot[:, i] = R.from_matrix(M[:, p].transpose(0, 2, 1)@D@M[:, i]).as_quat(); return Clip(c.name, SK, rot, dict(c.pos), c.fps, c.loop, c.events)
def move_pelvis(c, d):
    """add an actor-space offset (F,3) to the pelvis"""
    d = np.broadcast_to(np.asarray(d, float), (c.frames, 3)); p = c.pos['pelvis']+np.stack([d[:, 0], -d[:, 2], d[:, 1]], 1); return Clip(c.name, SK, c.rot, {**c.pos, 'pelvis': p}, c.fps, c.loop, c.events)
def set_root(c, x=None, z=None):
    r = np.zeros((c.frames, 3)); r[:, 0] = 0 if x is None else x; r[:, 2] = 0 if z is None else z; return Clip(c.name, SK, c.rot, {**c.pos, 'root': r}, c.fps, c.loop, c.events)
def feet_of(c):
    P, M = fkb(c); return {t: (P[:, IX[f'foot_{t}']], M[:, IX[f'foot_{t}']]@R0M[f'foot_{t}'].T, M[:, IX[f'ball_{t}']]@R0M[f'ball_{t}'].T) for t in 'lr'}
def mixfeet(a, b, w):
    """a -> b with weights per foot {'l': w(F), 'r': w(F)}"""
    o = {}
    for t in 'lr': x, y, k = a[t], b[t], np.asarray(w[t], float); o[t] = (x[0]*(1-k)[:, None]+y[0]*k[:, None],)+tuple(x[j]@Rv(rv_(x[j].transpose(0, 2, 1)@y[j])*k[:, None]) for j in (1, 2))
    return o
def clampfeet(f, sig=1.2):
    """no toe or heel below the floor"""
    o = {}
    for t in 'lr':
        p, m, b = f[t]; low = np.min([(p+ap(m, RB+np.array([x, 0, 0])))[:, 1]-.015 for x in (-.045, .045)]+[(p+ap(m, HEEL+np.array([x, 0, zz])))[:, 1] for x in (-.035, .035) for zz in (0, -.035)]+[(p+ap(m, RB)+ap(b, [x, 0, .08]))[:, 1]-.012 for x in (-.04, .04)], 0); d = np.maximum(0, -low); d = np.maximum(gf(d, sig, mode='nearest'), d); o[t] = (p+np.outer(d, [0, 1., 0]), m, b)
    return o
def grip_of(c):
    """where a pro clip's right fist would hold a hilt: (F,3) world, plus the weapon rotation"""
    P, M = fkb(c); return P[:, IX['weapon_r']], M[:, IX['weapon_r']]
def ground(b, sig=1.2, press=None, spheres=None):
    """lift (and optionally press) a tumbling body so that it really lies on the floor. press = weight(F) with which it is pulled down when it hovers"""
    P, M = fkb(b); low = np.full(b.frames, 9.)
    for bn, o, r in spheres or (('Head', (0, .09, .02), .115), ('spine_03', (0, .06, -.05), .125), ('spine_03', (0, .06, .06), .12), ('spine_02', (0, 0, -.045), .125), ('spine_01', (0, 0, -.04), .125), ('pelvis', (0, .0, -.035), .125), ('pelvis', (0, .0, .03), .115), ('upperarm_l', (0, 0, 0), .105), ('upperarm_r', (0, 0, 0), .105)): low = np.minimum(low, P[:, IX[bn], 1]+ap(M[:, IX[bn]]@R0M[bn].T, np.array(o))[:, 1]-r)
    d = gf(np.maximum(0, -low), sig, mode='nearest')
    if press is not None: d = d-gf(np.maximum(0, low)*press, sig*1.6, mode='nearest')
    return move_pelvis(b, np.stack([0*d, d, 0*d], 1))
def prone(f, w, pitch=158., y=.085, toe_in=14., dz=-.03):
    """tucked-under feet of a kneeling man unfold until the insteps lie on the floor"""
    o = {}
    for t in 'lr':
        p, m, b = f[t]; yaw = np.degrees(np.arctan2(m[-1, 0, 2], m[-1, 2, 2]))*0; g = 1 if t == 'l' else -1; q = (ry(np.array([-toe_in*g]))@rx(np.array([pitch])))[0]; e = np.repeat(p[-1:], len(p), 0)*[1, 0, 1]+[.02*g, y, dz]; W = np.asarray(w, float)[:, None]; lift = np.outer(np.sin(np.pi*W[:, 0])*.03, [0, 1., 0]); T = np.repeat(q[None], len(p), 0); o[t] = (p*(1-W)+e*W+lift,)+tuple(x@Rv(rv_(x.transpose(0, 2, 1)@T)*W) for x in (m, b))
    return o
