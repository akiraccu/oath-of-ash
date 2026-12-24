"""Extended control rig for the phase-2 / cinematic library (own copy of animkit's solver idea, vectorised).
Extra over animkit.Act: body proportions of the real boss, vertical `lift` (flight), body-space feet, `spin`, hand spaces
(actor / chest / head / world / hilt / reverse hilt), a weapon that can live in world space (planted, dropped), finger curls, per-frame elbow bias,
breathing + shake layers, swing generator, wing channels, own viewer (true boss, close-ups)."""
import sys, os, json, pickle; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import animkit as ak
from animkit import Track, ypr, unit, frame, R, RQ, SCRATCH, Clip, FINGERS, load_skeleton, load_clips, ual, common, SK
from scipy.ndimage import gaussian_filter1d as gf, maximum_filter1d
ROOTDIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = SCRATCH+'/out/anim-boss2/'; os.makedirs(OUT, exist_ok=True)
def eul(ax, a, degrees=False):
    a = np.asarray(a, float); return R.from_euler(ax, a[..., None] if a.ndim else a, degrees=degrees)
IX = ak.IX; FOOT_H = {t: ak.REST[f'foot_{t}'][1] for t in 'lr'}; BALL_H = {t: ak.REST[f'ball_{t}'][1] for t in 'lr'}; MS = 1.; BOSS = None; OFFY = -.20
CANON = ak.SK.copy()
def use_body(path):
    """solve on the true limb lengths of the character (canonical orientations, lengths / motion_scale)"""
    global MS, BOSS
    b = load_skeleton(path); BOSS = b; PB, QB = b.fk(); MS = PB[b.ix['pelvis'], 1]/.917; s = CANON.copy()
    for n, i in s.ix.items():
        if n in b.ix and i > 0: s.t[i] = b.t[b.ix[n]]/MS
        if n in b.ix and n.startswith('weapon'): s.r[i] = b.r[b.ix[n]]
    ak.SK.t[:] = s.t; ak.SK.r[:] = s.r; ak.P0, ak.Q0 = ak.SK.fk(); ak.REST.update({n: ak.P0[i] for n, i in IX.items()}); ak.R0.update({n: RQ(ak.Q0[i]) for n, i in IX.items()})
    for t in 'lr': FOOT_H[t] = PB[b.ix[f'foot_{t}'], 1]/MS; BALL_H[t] = PB[b.ix[f'ball_{t}'], 1]/MS
    return b
REST, R0 = ak.REST, ak.R0
def hand(fingers, thumb):
    """global orientation of a hand bone from finger direction and thumb direction"""
    y = unit(fingers); z = np.asarray(thumb, float); z = unit(z-y*(z@y)); return R.from_matrix(np.stack([np.cross(y, z), y, z], 1))

# ---------------------------------------------------------------- arm
_SW = np.radians(np.arange(-153, 154, 18)); _RO = np.radians([-160, -130, -100, -72, -36, -18, 0, 18, 36, 72, 100, 130, 160]); _TI = np.radians([0, 17, 34])
def _solve2(sh, ch, sw, hqM, T, side):
    """sh (F,3), ch (F,3,3), sw (F,K), hqM (F,K,3,3), T (F,K,3) wrist targets"""
    up, lo, hd = f'upperarm_{side}', f'lowerarm_{side}', f'hand_{side}'; l1 = np.linalg.norm(REST[lo]-REST[up]); l2 = np.linalg.norm(REST[hd]-REST[lo]); reach = l1+l2; out = 1. if side == 'l' else -1.
    d = T-sh[:, None]; D = np.linalg.norm(d, axis=2); over = np.maximum(0, D-reach*.985); Dc = np.clip(D, abs(l1-l2)+.02, reach*.985); u = d/np.maximum(D, 1e-6)[..., None]; T2 = sh[:, None]+u*Dc[..., None]
    ref = np.einsum('fij,j->fi', ch, unit([out*.45, -1., -.35]))[:, None]; ref = unit(ref-u*(u*ref).sum(-1, keepdims=True)); sv = np.cross(u, ref)
    h = ref*np.cos(sw)[..., None]+sv*np.sin(sw)[..., None]; ca = np.clip((l1*l1+Dc*Dc-l2*l2)/(2*l1*Dc), -1, 1); e = sh[:, None]+u*(l1*ca)[..., None]+h*(l1*np.sqrt(1-ca*ca))[..., None]
    du = unit(e-sh[:, None]); df = unit(T2-e); x = np.cross(du, df); n = np.linalg.norm(x, axis=-1, keepdims=True); w = np.clip(n/.12, 0, 1); X = unit(unit(x)*w+unit(np.cross(du, -h))*(1-w))
    M = np.stack([X, df, np.cross(X, df)], -1); rel = np.einsum('fkji,fkjl->fkil', M, hqM); q = R.from_matrix(rel.reshape(-1, 3, 3)).as_quat().reshape(rel.shape[:2]+(4,))
    tw = 2*np.arctan2(q[..., 1], q[..., 3]); tw = (tw+np.pi) % (2*np.pi)-np.pi; ax = rel[..., 1]; dev = np.degrees(np.arcsin(np.clip(ax[..., 2], -1, 1))); fx = np.degrees(np.arctan2(ax[..., 0], ax[..., 1]))
    return dict(e=e, T=T2, over=over, du=du, df=df, X=X, M=M, tw=tw, dev=dev, flex=fx)
def solve_arm(sh, chR, side, wq=None, wp=None, gy=0., rev=False, free=None, bias=None, anchor=(), wf=None, loop=False):
    """grip mode (wq, wp Rotation/array of the weapon) or free=(pos, Rotation). DP over elbow swivel + grip roll/tilt at 20 Hz, then exact at 60 Hz."""
    F = len(sh); ch = chR.as_matrix(); sock = IX[f'weapon_{side}']; st = ak.SK.t[sock]; sri = RQ(ak.SK.r[sock]).inv(); bias = np.zeros(F) if bias is None else np.radians(bias); wf = np.zeros(F) if wf is None else wf
    flip = R.from_euler('x', 180, degrees=True) if rev else R.identity(); out = 1. if side == 'l' else -1.
    ros = _RO if wf.max() > 0 else _RO[np.abs(_RO) < .64]
    S = np.array([(a, b, c) for a in _SW for b in ros for c in _TI]) if free is None else np.array([(a, 0, 0) for a in _SW]); K = len(S)
    def hands(ro, ti, fr):
        """(n,K) grip roll/tilt -> hand matrices, wrist targets"""
        n = len(fr); L = (eul('y', ro.ravel())*flip*sri*eul('x', ti.ravel())).as_matrix().reshape(ro.shape[0], -1, 3, 3); w = wq[fr]
        H = np.einsum('fij,fkjl->fkil', w.as_matrix(), np.broadcast_to(L, (n,)+L.shape[1:])); gp = wp[fr]+w.apply([0, gy, 0]); return H, gp[:, None]-np.einsum('fkij,j->fki', H, st)
    fr = np.unique(np.r_[np.arange(0, F, 3), F-1, [min(F-1, f) for f, _ in anchor]]).astype(int); n = len(fr)
    if free is None: g = S[:len(ros)*len(_TI), 1:]; H, T = hands(g[None, :, 0], g[None, :, 1], fr); H = np.tile(H, (1, len(_SW), 1, 1)); T = np.tile(T, (1, len(_SW), 1))
    else: H = np.broadcast_to(free[1].as_matrix()[fr][:, None], (n, K, 3, 3)); T = np.broadcast_to(np.asarray(free[0])[fr][:, None], (n, K, 3))
    o = _solve2(sh[fr], ch[fr], np.broadcast_to(S[None, :, 0], (n, K)), H, T, side); wv = wf[fr]
    el = np.einsum('fji,fkj->fki', ch[fr], o['e']-sh[fr][:, None]); behind = np.maximum(0, -el[..., 2]-.16)*6; cross = np.maximum(0, -el[..., 0]*out-.10)*7; twd = np.degrees(o['tw'])
    C = (o['flex']/52)**2+np.abs(o['flex']/70)**6+(o['dev']/28)**2+np.abs(o['dev']/36)**6+(twd/80)**2+np.abs(twd/92)**6+((S[None, :, 0]-bias[fr][:, None])/1.25)**2*.55+(S[None, :, 1]/.6)**2*(.4*(1-wv)+.012*wv)[:, None]+np.where(np.abs(S[None, :, 1]) > .64, 40*(1-wv)[:, None], 0)+(S[None, :, 2]/.5)**2*.2+behind+cross+o['over']*60
    C = np.minimum(C, 400.)*3
    for f, pr in anchor: C[np.searchsorted(fr, min(F-1, f))] += (np.abs(S[:, :len(pr)]-np.asarray(pr)[None]) @ np.array([3., 1.5, 1.5][:len(pr)]))**2*200
    solve_arm.dbg[side] = dict(fr=fr, S=S, C=C, flex=o['flex'], dev=o['dev'], tw=twd, over=o['over'], sh=sh, tip=None)
    C = C.astype('f4'); dS = np.abs(S[:, None]-S[None]) @ np.array([1.6, 1.2, 1.2]); dA = np.abs(S[:, None]-S[None]); tr = (dS**2*.9+dS*.18+400*(np.maximum(0, dA[..., 0]-.66)+np.maximum(0, dA[..., 1]-.68))**2).astype('f4'); tw0 = o['tw'].astype('f4'); B = np.zeros((n, K), int); c = C[0].copy(); ix = np.arange(K)
    for f in range(1, n):
        d = np.abs(tw0[f][:, None]-tw0[f-1][None]); m = c[None]+tr+np.where(d > .8, (d-.8)**2*500+(d-.8)*60, 0); B[f] = m.argmin(1); c = m[ix, B[f]]+C[f]
    p = np.zeros(n, int); p[-1] = c.argmin()
    for f in range(n-1, 0, -1): p[f-1] = B[f][p[f]]
    solve_arm.dbg[side]['path'] = p
    par = np.stack([np.interp(np.arange(F), fr, S[p, j]) for j in range(3)], 1); al = np.arange(F)
    if loop: par = par-np.linspace(-.5, .5, F)[:, None]*(par[-1]-par[0]); par = gf(par[:-1], 3., axis=0, mode='wrap'); par = np.vstack([par, par[:1]])
    else: par = gf(par, 3., axis=0, mode='nearest')
    if free is None: H, T = hands(par[:, 1:2], par[:, 2:3], al)
    else: H, T = free[1].as_matrix()[:, None], np.asarray(free[0])[:, None]
    o = _solve2(sh, ch, par[:, :1], H, T, side); o = {k: v[:, 0] for k, v in o.items()}; tw = o['tw']
    tw = np.unwrap(tw) if np.abs(tw).max() > 2.6 else tw; tw = tw-2*np.pi*np.round(np.median(tw)/(2*np.pi))
    y = np.array([0, 1., 0]); lower = R.from_matrix(o['M'])*R.from_rotvec(tw[:, None]*.5*y); upper = R.from_matrix(np.stack([o['X'], o['du'], np.cross(o['X'], o['du'])], -1))*R.from_rotvec(tw[:, None]*.08*y)
    return dict(e=o['e'], wrist=o['T'], hand=R.from_matrix(H[:, 0]), upper=upper, lower=lower, info=np.stack([o['flex'], o['dev'], np.degrees(tw), o['over']], 1), par=par)

solve_arm.dbg = {}
def path(t0, t1, side='r'):
    d = solve_arm.dbg[side]
    for i, f in enumerate(d['fr']):
        if t0 <= f/60 <= t1: j = d['path'][i]; print(f"{f/60:.2f} c{d['C'][i, j]:.0f} min{d['C'][i].min():.0f} S{d['S'][j].round(1).tolist()} fx{d['flex'][i, j]:.0f} dv{d['dev'][i, j]:.0f} tw{d['tw'][i, j]:.0f}", end=chr(10) if i % 3 == 2 else ' | ')
def probe(t0, t1, side='r', k=2, step=1):
    """print the best grip states per time (cost, swivel, roll, tilt, flex, dev, twist): high cost = the keyed pose itself is not humanly possible"""
    d = solve_arm.dbg[side]
    for i, f in enumerate(d['fr']):
        if not t0 <= f/60 <= t1 or i % step: continue
        o = np.argsort(d['C'][i]); ch = []
        for j in o:
            if all(abs(d['S'][j, 0]-d['S'][q, 0]) > .7 or abs(d['S'][j, 1]-d['S'][q, 1]) > 1.2 for q in ch): ch.append(j)
            if len(ch) == k: break
        print(f'{f/60:.2f} '+' || '.join(f"c{d['C'][i, j]:.1f} sw{d['S'][j, 0]:.1f} ro{d['S'][j, 1]:.1f} ti{d['S'][j, 2]:.1f} fx{d['flex'][i, j]:.0f} dv{d['dev'][i, j]:.0f} tw{d['tw'][i, j]:.0f}" for j in ch))

# ---------------------------------------------------------------- fingers
_FL = {'index': 0, 'middle': 1, 'ring': 2, 'pinky': 3}
def finger_rot(side, c):
    """c: (F,7) = index, middle, ring, pinky curl 0..1.2 | hook (extra distal curl -1..1) | thumb 0..1 | spread deg -> {bone: Rotation}"""
    o = {}; sg = 1 if side == 'l' else -1
    for fn, k in _FL.items():
        cu = c[:, k]; hk = c[:, 4]
        for j, (g0, g1) in enumerate((('01', 78), ('02', 77), ('03', 72))):
            ang = cu*g1 if j == 0 else np.clip(cu+hk, -.05, 1.15)*g1; n = f'{fn}_{g0}_{side}'; rv = np.zeros((len(c), 3)); rv[:, 0] = np.radians(ang); r = R.from_rotvec(rv)
            if j == 0: s = (1.5-k)*c[:, 6]/1.5; z = np.zeros((len(c), 3)); z[:, 2] = np.radians(s)*sg; r = R.from_rotvec(z)*r
            o[n] = RQ(ak.SK.r[IX[n]])*r
    for j, rv in (('01', (11, 0, 5)), ('02', (25, 3, -1)), ('03', (60, 0, 0))):
        n = f'thumb_{j}_{side}'; o[n] = RQ(ak.SK.r[IX[n]])*R.from_rotvec(np.radians(np.array(rv, float))*np.array([1, sg, sg])*c[:, 5:6])
    return o
FING = dict(grip=(1, 1, 1, 1, 0, 1, 0), loose=(.75, .8, .82, .85, -.05, .7, 0), relax=(.22, .3, .36, .42, .05, .25, 3), open=(.02, .02, .04, .06, 0, 0, 12), claw=(.05, .10, .12, .10, .55, .3, 14), reach=(-.05, .02, .08, .14, .12, 0, 10), fist=(1.05, 1.05, 1.05, 1.05, 0, 1, 0), clutch=(.35, .38, .4, .42, .35, .5, 8), limp=(.3, .36, .42, .46, .12, .3, 2))

# ---------------------------------------------------------------- the act
DEF = dict(gpL=(0,), gpR=(0,), root=(0, 0, 0), spin=(0,), lift=(0,), pelvis=(0, 0, 0), prot=(0, 0, 0), chest=(0, 0, 0), head=(0, 0, 0), airL=(0,), airR=(0,), aL=(.10, -.78, -.10, 0, 40), aR=(-.10, -.78, -.10, 0, 40),
    clL=(0, 0), clR=(0, 0), elL=(0,), elR=(0,), knL=(0,), knR=(0,), breath=(0,), shake=(0,), wL=(0, 0, .5, 0, 0), wR=(0, 0, .5, 0, 0), fnL=FING['relax'], fnR=FING['grip'])
LEAD = dict(pelvis=.045, prot=.045, chest=.015, head=.0, clL=0, clR=0)
SPACES = ('grip', 'rev', 'actor', 'chest', 'head', 'world', 'sh')
def smooth_loop(sg=1.6):
    """post pass for a loop built on stretched mocap: every joint gets a gaussian that wraps round the seam, so the source's linear in-betweens (foot chatter, a velocity step at the seam) go. Grips survive: the weapon is a child of the hand"""
    def go(c):
        q = np.array(c.rot, float); n = len(q)-1; q = q[:n]
        for b in range(q.shape[1]):
            v = q[:, b]*np.where(np.cumprod(np.r_[1, np.sign((q[1:, b]*q[:-1, b]).sum(1))]) < 0, -1, 1)[:, None]; k = 1. if v[0]@v[-1] >= 0 else -1.
            e = np.vstack([v*k, v, v*k]); e = gf(e, sg, axis=0, mode='nearest')[n:2*n]; q[:, b] = e/np.linalg.norm(e, axis=1, keepdims=True)
        c.rot = np.concatenate([q, q[:1]])
        for k, p in list(c.pos.items()):
            p = np.asarray(p, float)
            if len(p) == n+1 and np.allclose(p[0], p[-1], atol=1e-3): p = gf(p[:n], sg, axis=0, mode='wrap'); c.pos[k] = np.vstack([p, p[:1]])
    return go

class B2:
    """a.key(t, stop=False, **channels).
    root=(x,z,yaw) spin=deg lift=m | pelvis=(dx,dy,dz) prot/chest/head=(yaw,pitch,roll) | fL/fR=(x,z,yaw,lift,pitch) world | airL/airR 0..1 -> body-space foot aL/aR=(x,y,z,yaw,pitch) in the pelvis frame
    sword=dict(pos,dir,edge[,sp='actor'|'world'|'chest'|'handR'])  | L/R = 'grip' | 'rev' | dict(pos, f=fingers dir, t=thumb dir[, sp='actor'|'chest'|'head'|'world']) (wrist position)
    fnL/fnR = name in FING or 7-tuple | wings=(flap,sweep,open,twist,curl) both, wL/wR single"""
    def __init__(s, name, dur, loop=False, fps=60, offy=None, lead=None): s.name, s.dur, s.loop, s.fps = name, dur, loop, fps; s.oy = OFFY if offy is None else offy; s.tr = {}; s.md = {'L': [], 'R': [], 'W': []}; s.meta = {}; s.lead = LEAD if lead is None else lead; s.br = (1.8, 0.); s.post = []; s.anchor = []; s.cuts = []; s.fix = []; s.soft = []; s.legs = []; s.warp = None
    def key(s, t, stop=False, **c):
        if s.warp: t = float(np.interp(t, [a for a, _ in s.warp], [b for _, b in s.warp]))
        def add(k, v, rot=False):
            tk = s.tr.setdefault(k, Track(rot)); t1 = max(0, t-(s.lead.get(k, 0) if 0 < t < s.dur else 0)); tk.k = [a for a in tk.k if abs(a[0]-t1) > .006]; tk.add(t1, v, stop)
        for k, v in c.items():
            if k == 'sword':
                sp = v.get('sp', 'actor'); s.md['W'].append((t, sp)); add('W'+sp+'p', v['pos']); add('W'+sp+'q', v['q'] if 'q' in v else frame(v['dir'], v['edge']), True)
            elif k in ('L', 'R'):
                if isinstance(v, str): s.md[k].append((t, v)); continue
                sp = v.get('sp', 'actor'); s.md[k].append((t, sp)); add(k+sp+'p', v['pos']); add(k+sp+'q', v['q'] if 'q' in v else hand(v['f'], v['t']), True)
            elif k == 'wings': add('wL', np.asarray(v, float)); add('wR', np.asarray(v, float))
            elif k in ('fnL', 'fnR'): add(k, FING[v] if isinstance(v, str) else v)
            elif k in DEF or k in ('fL', 'fR'): add(k, np.atleast_1d(np.asarray(v, float)))
            else: raise KeyError(k)
        return s
    def mark(s, **m): s.meta.update(m); return s
    def swing(s, t0, t1, c, u, v, a0, a1, r=(.52, .58, .5), lag=(75, 10, -25), n=8, ease=1.6, slam=False, sp='actor'):
        """cut in the plane spanned by u (0 deg) and v (90 deg) around the chest-side centre c. a0->a1 hand angle; r = hand radius start/mid/end;
        lag = how far the blade trails the hands start/mid/end (whip). Speed rises then falls. Edge = tangent, always leading."""
        s.cuts.append((t0, t1)); u = unit(u); V = [unit(x-u*(u@x)) for x in np.atleast_2d(np.asarray(v, float))]; sg = np.sign(a1-a0); C_ = np.atleast_2d(np.asarray(c, float))          # c and v may be (start, end) pairs
        for i in range(n+1):
            x = i/n; t = t0+(t1-t0)*x; e = (x**ease if slam else x**ease/(x**ease+(1-x)**ease)) if 0 < x < 1 else x          # slam: still accelerating when it meets the ground
            c = C_[0]*(1-e)+C_[-1]*e; v = unit(V[0]*(1-e)+V[-1]*e)
            q3 = lambda k: k[0]*(1-e)*(1-2*e)+4*k[1]*e*(1-e)+k[2]*e*(2*e-1) if len(k) == 3 else np.interp(e, np.linspace(0, 1, len(k)), k)
            ah = np.radians(a0+(a1-a0)*e); ab = ah-np.radians(q3(lag))*sg; rr = q3(r); pos = c+rr*(np.cos(ah)*u+np.sin(ah)*v); d = np.cos(ab)*u+np.sin(ab)*v; ed = (-np.sin(ab)*u+np.cos(ab)*v)*sg
            s.key(t, sword=dict(pos=pos, dir=d, edge=ed, sp=sp))
        return s
    def through(s, keys, t_next, sp='sh', way=0):
        """follow-through: the blade keeps its momentum along (t, pos, dir) keys between two cuts. The edge is carried along without rolling; what roll is left up to the key at t_next is spread evenly. way = +1 / -1 forces the side it rolls to (0 = the shorter one): near 180 deg the short side is a coin toss and only one of the two is a forearm"""
        w = (lambda t: float(np.interp(t, [a for a, _ in s.warp], [b for _, b in s.warp]))) if s.warp else float; K = s.tr['W'+sp+'q'].k; q = [k[1] for k in K if k[0] < w(keys[0][0])-.004][-1]; nx = [k for k in K if k[0] > w(t_next)-.01][0]; qs = []
        for t, p, d in keys: a = q.apply([0, 1, 0]); b = unit(d); x = np.cross(a, b); n = np.linalg.norm(x); q = R.from_rotvec(x/max(n, 1e-9)*np.arctan2(n, a@b))*q; qs.append(q)
        a = q.apply([0, 1, 0]); b = nx[1].apply([0, 1, 0]); x = np.cross(a, b); n = np.linalg.norm(x); e = R.from_rotvec(x/max(n, 1e-9)*np.arctan2(n, a@b))*q; r = (e.inv()*nx[1]).as_rotvec()[1]; r += 2*np.pi*way if way and r*way < 0 else 0
        for i, ((t, p, d), q) in enumerate(zip(keys, qs)): s.key(t, sword=dict(pos=p, q=q*R.from_rotvec([0, r*(i+1)/(len(keys)+1), 0]), sp=sp))
        return s
    @staticmethod
    def into(u, pose, r, lag):
        """end of a cut that has to arrive exactly in `pose` (a planted / buried blade): -> (end angle, end plane v, end centre) for swing()"""
        u = unit(u); d = unit(pose['dir']); v = unit(d-u*(u@d)); a1 = np.degrees(np.arctan2(d@v, d@u))+lag; ah = np.radians(a1); return a1, v, np.asarray(pose['pos'], float)-r*(np.cos(ah)*u+np.sin(ah)*v)
    def arc(s, t, c, u, v, ang, r, lag, sg=1, stop=False, sp='actor', **kw):
        """single key on the same cut plane as swing(): wind-ups and follow-throughs flow into the cut without rolling the blade"""
        u = unit(u); v = np.asarray(v, float); v = unit(v-u*(u@v)); ah = np.radians(ang); ab = ah-np.radians(lag)*sg
        return s.key(t, stop=stop, sword=dict(pos=np.asarray(c, float)+r*(np.cos(ah)*u+np.sin(ah)*v), dir=np.cos(ab)*u+np.sin(ab)*v, edge=(-np.sin(ab)*u+np.cos(ab)*v)*sg, sp=sp), **kw)
    def cuts_(s): return [(x+.05, y) for x, y in s.cuts]     # the edge is locked once the cut is really moving; before that the forearm may stay comfortable
    def step(s, foot, t0, t1, to, h=.08, toe=24, heel=-10, drag=False):
        """foot leaves at t0 (heel first), lands at t1 (heel first unless heel=0) on to=(x,z,yaw)"""
        k = 'f'+foot; cur = np.array(s.tr[k].k[-1][1], float); to = np.array([*to, 0, 0], float); d = t1-t0; cur[3:] = 0
        s.key(t0, **{k: cur}); m = cur*.97+to*.03; m[3:] = (.022, toe); s.key(t0+d*.20, **{k: m}); m = cur*.42+to*.58; m[3:] = (h, toe*.45); s.key(t0+d*.58, **{k: m}); m = cur*.06+to*.94; m[3:] = (h*.55+.01, (toe*.3+heel)*.5); s.key(t0+d*.80, **{k: m}); m = to.copy(); m[3:] = (.014, heel); s.key(t0+d*.95, **{k: m}); s.key(t1+.03, **{k: to}); return s
    def plant(s, t, foot, pitch=None):
        """re-key the current foot place at t (optionally with the heel up)"""
        k = 'f'+foot; cur = np.array(s.tr[k].k[-1][1], float)
        if pitch is not None: cur[4] = pitch
        return s.key(t, **{k: cur})
    def body(s, t, P=None, PR=None, C=None, H=None, stop=False, **kw):
        d = {k: v for k, v in (('pelvis', P), ('prot', PR), ('chest', C), ('head', H)) if v is not None}; return s.key(t, stop=stop, **d, **kw)
    def _w(s, m, ts, names):
        ks = sorted(m, key=lambda a: a[0]); o = {}
        for n in names: w = np.interp(ts, [k[0] for k in ks], [1. if k[1] == n else 0. for k in ks]); o[n] = w*w*(3-2*w)
        tot = sum(o.values()); return {n: w/tot for n, w in o.items() if w.max() > 0}
    def solve(s, verbose=True, fast=False):
        F = int(round(s.dur*s.fps))+1; ts = np.arange(F)/s.fps; ev = lambda k: s.tr[k].eval(ts, s.loop) if k in s.tr else np.tile(np.asarray(DEF[k], float), (F, 1))
        D = {k: ev(k) for k in DEF}; rng = np.random.default_rng(abs(hash(s.name)) % 1000 if False else sum(map(ord, s.name)))
        # --- layers: breathing (period, phase) and shake (amplitude 1 = strong tremble)
        per, ph0 = s.br; per = s.dur/max(1, round(s.dur/per))
        w0 = 2*np.pi*(ts/per+ph0); br = D['breath'][:, 0]; ins = np.sin(w0)+.22*np.sin(2*w0+.9); insl = np.sin(w0-.45)+.22*np.sin(2*w0+.4)
        D['chest'][:, 1] -= 2.6*br*ins; D['clL'][:, 1] += 5.5*br*insl; D['clR'][:, 1] += 5.0*br*insl; D['clL'][:, 0] -= 2*br*insl; D['clR'][:, 0] -= 2*br*insl; D['head'][:, 1] += 1.7*br*insl; D['pelvis'][:, 1] += .005*br*np.sin(w0-.2); hb = .012*br*insl
        sk = D['shake'][:, 0]
        def nz(f0, seed):
            r = np.random.default_rng(seed); return sum(np.sin(2*np.pi*(f0*k*ts)+r.uniform(0, 6.28))*a for k, a in ((1, .5), (1.37, .35), (1.93, .3), (.43, .4)))
        if sk.max() > 0:
            for k, a in (('chest', (1.1, 1.3, 1.0)), ('head', (1.8, 1.5, 1.8)), ('prot', (.35, .4, .35))):
                for j in range(3): D[k][:, j] += sk*a[j]*nz(7.5+j*.7, 10*j+len(k))
            D['pelvis'][:, 1] += sk*.0022*nz(7, 77)
        root = D['root']; Rr = eul('y', root[:, 2], degrees=True); A = eul('y', root[:, 2]+D['spin'][:, 0], degrees=True); Rp = np.stack([root[:, 0], np.zeros(F), root[:, 1]], 1); lift = np.stack([np.zeros(F), D['lift'][:, 0], np.zeros(F)], 1)
        N = len(ak.SK.names); G = [None]*N; X = np.zeros((F, N, 3)); Yp = lambda e: eul('y', e[:, 0], degrees=True)*eul('x', e[:, 1], degrees=True)*eul('z', e[:, 2], degrees=True); rv = lambda v: R.from_rotvec(v)
        b = getattr(s, 'base', None); PD = Yp(D['prot']); bpos = 0
        if b is not None:
            bc, kc, kp = b; bi = np.minimum(np.arange(F), bc.frames-1); bX, bQ = fkraw(bc); b0 = load_skeleton(); bP0, bQ0 = b0.fk(); bd = lambda n: bQ[b0.ix[n]][bi]*RQ(bQ0[b0.ix[n]]).inv(); bPD = bd('pelvis'); bCD = bPD.inv()*bd('spine_03'); PD = PD*bPD; bpos = (bX[bi, b0.ix['pelvis']]-bX[bi, 0]-bP0[b0.ix['pelvis']])*kp
        CV = (Yp(D['chest'])*(rv(bCD.as_rotvec()*kc) if b is not None else R.identity(F))).as_rotvec(); HV = Yp(D['head']).as_rotvec(); Dl = [PD*rv(CV*k) for k in (.28, .62, 1.)]; CD = Dl[2]; HD = [CD*rv(HV*.42), CD*rv(HV)]
        pelvis0 = Rp+A.apply(REST['pelvis']+D['pelvis']+bpos)+lift
        # --- feet targets (needed first: the pelvis may have to drop)
        l1 = np.linalg.norm(REST['calf_l']-REST['thigh_l']); l2 = np.linalg.norm(REST['foot_l']-REST['calf_l']); ank = {}; drop = np.zeros(F); APD = A*PD
        for t, T in (('l', 'L'), ('r', 'R')):
            f = ev('f'+T) if 'f'+T in s.tr else np.tile([REST[f'foot_{t}'][0], REST[f'foot_{t}'][2], 0, 0, 0], (F, 1)); aw = np.clip(D['air'+T][:, 0], 0, 1); aw = aw*aw*(3-2*aw)
            Y = eul('y', f[:, 2], degrees=True); pit = eul('x', f[:, 4], degrees=True); q = Y*pit; a0 = np.stack([f[:, 0], np.full(F, FOOT_H[t]), f[:, 1]], 1); ballrel = np.array([0, BALL_H[t]-FOOT_H[t], np.hypot(*(REST[f'ball_{t}']-REST[f'foot_{t}'])[[0, 2]])])
            piv = np.where((f[:, 4] > 0)[:, None], ballrel, [0, -FOOT_H[t], -.05]); pos = a0+Y.apply(piv)+q.apply(-piv)+np.stack([np.zeros(F), f[:, 3], np.zeros(F)], 1)
            ap = D['a'+T]; bp = pelvis0+APD.apply(ap[:, :3]); bq = APD*eul('y', ap[:, 3], degrees=True)*eul('x', ap[:, 4], degrees=True)
            pos = pos*(1-aw)[:, None]+bp*aw[:, None]; q2 = q*rv((q.inv()*bq).as_rotvec()*aw[:, None]); by = (pos+q2.apply(ballrel))[:, 1]-BALL_H[t]; hy = (pos+q2.apply([0, -FOOT_H[t], -.05]))[:, 1]; low = np.minimum(np.minimum(by, hy), 0); pos = pos-np.stack([0*low, np.where(aw > 0, low, 0), 0*low], 1)
            toe = np.where(f[:, 4] > 0, 1-np.clip(f[:, 3]/.07, 0, 1), 0)*(1-aw)
            if b is not None:
                j = b0.ix[f'foot_{t}']; lk = (l1+l2)/.828; h = bX[bi, j, 1]-bP0[j, 1]; pos = Rp+A.apply((bX[bi, j]-bX[bi, 0])*[1.6, 0, lk]+np.stack([0*h, FOOT_H[t]+h*lk, 0*h], 1)); q2 = A*bd(f'foot_{t}'); tq = A*bd(f'ball_{t}'); ank[t] = (pos, q2, tq, A, aw); th = pelvis0+APD.apply(REST[f'thigh_{t}']-REST['pelvis']); v = pos-th; hz = np.hypot(v[:, 0], v[:, 2]); drop = np.maximum(drop, -v[:, 1]-np.sqrt(np.maximum(((l1+l2)*.992)**2-hz*hz, .01))); continue
            flat = Y; tq = q2*rv((q2.inv()*flat).as_rotvec()*toe[:, None]); ank[t] = (pos, q2, tq, Y, aw)
            th = pelvis0+APD.apply(REST[f'thigh_{t}']-REST['pelvis']); v = pos-th; hz = np.hypot(v[:, 0], v[:, 2]); mx = (l1+l2)*.992; need = -v[:, 1]-np.sqrt(np.maximum(mx*mx-hz*hz, .01)); drop = np.maximum(drop, need*(1-aw))
        rep = {'pelvis_drop_cm': round(float(drop.max()*100), 1), 'drop_t': round(float(ts[drop.argmax()]), 2)}; md = 'wrap' if s.loop else 'nearest'; dd = gf(maximum_filter1d(np.maximum(drop, 0), 7, mode=md), 3, mode=md) if drop.max() > 0 else np.zeros(F); pel = pelvis0-np.stack([0*dd, dd, 0*dd], 1)
        X[:, 0] = Rp; G[0] = Rr*R0['root']; i = IX['pelvis']; X[:, i] = pel; G[i] = APD*R0['pelvis']; par, pd = 'pelvis', PD
        for n, d in zip(('spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head'), Dl+HD): X[:, IX[n]] = X[:, IX[par]]+(A*pd).apply(REST[n]-REST[par]); G[IX[n]] = A*d*R0[n]; par, pd = n, d
        ACD = A*CD; AHD = A*HD[1]; dvec = np.stack([0*dd, dd, 0*dd], 1)
        toW = {'actor': (lambda p: Rp+A.apply(p)+lift-dvec*.6+np.stack([0*hb, hb, 0*hb], 1), A), 'world': (lambda p: p, None), 'sh': (lambda p: X[:, IX['spine_03']]+ACD.apply((REST['upperarm_l']+REST['upperarm_r'])/2-REST['spine_03'])+A.apply(p), A), 'chest': (lambda p: X[:, IX['spine_03']]+ACD.apply(p-REST['spine_03']), ACD), 'head': (lambda p: X[:, IX['Head']]+AHD.apply(p-REST['Head']), AHD)}
        def blend(w, poses):
            """weighted chain of (pos, Rotation)"""
            it = [k for k in poses if k in w]; P, Q, tot = poses[it[0]][0].copy(), poses[it[0]][1], w[it[0]].copy()
            for k in it[1:]:
                tot = tot+w[k]; x = np.where(tot > 1e-6, w[k]/np.maximum(tot, 1e-6), 0)[:, None]; P = P+(poses[k][0]-P)*x; Q = Q*rv((Q.inv()*poses[k][1]).as_rotvec()*x)
            return P, Q
        # --- weapon
        def spaced(pre, sp): p, q = s.tr[pre+sp+'p'].eval(ts, s.loop), s.tr[pre+sp+'q'].eval(ts, s.loop); f, B = toW[sp]; return f(p), (q if B is None else B*q)
        ww = s._w(s.md['W'], ts, ('actor', 'chest', 'head', 'world', 'sh')) if s.md['W'] else {}
        W = blend(ww, {k: spaced('W', k) for k in ww}) if ww else None
        def window(t0, t1, r=.07): m = np.clip(np.minimum(ts-t0, t1-ts)/r, 0, 1); return m*m*(3-2*m)
        def gq(q, sg): v = q.as_quat(); v = v*np.where(np.cumprod(np.r_[1, np.sign((v[1:]*v[:-1]).sum(1))]) < 0, -1, 1)[:, None]; return R.from_quat(gf(v, sg, axis=0, mode='nearest'))
        for t0, t1, sg in s.soft:          # final seconds, sigma in frames
            m = window(t0, t1)[:, None]; Q2 = gq(W[1], sg); W = (W[0]+(gf(W[0], sg, axis=0, mode='nearest')-W[0])*m, W[1]*rv((W[1].inv()*Q2).as_rotvec()*m))
        # --- edge freedom: outside the cuts the wrist decides how the hilt is rolled, inside them the edge leads
        wf = np.ones(F); 
        wp_ = (lambda t: float(np.interp(t, [a for a, _ in s.warp], [b for _, b in s.warp]))) if s.warp else float
        for q0, q1 in [(wp_(x), wp_(y)) for x, y in s.cuts_()]+s.fix: wf = np.minimum(wf, np.clip(np.maximum(q0-ts, ts-q1)/.085, 0, 1))
        wf = wf*wf*(3-2*wf); s.wf = wf
        # --- arms
        for t, T in (('r', 'R'), ('l', 'L')):
            sgn = 1 if t == 'l' else -1; m = s.md[T] or ([(0, 'grip')] if T == 'R' and W is not None else [(0, 'actor')]); w = s._w(m, ts, SPACES); gy = 0. if t == 'r' else s.oy
            free = {k: spaced(T, k) for k in w if k not in ('grip', 'rev')}
            tgt = np.zeros((F, 3))
            for k, x in w.items(): tgt += x[:, None]*(W[0]+W[1].apply([0, gy, 0]) if k in ('grip', 'rev') else free[k][0])
            c0 = X[:, IX['spine_03']]+ACD.apply(REST[f'clavicle_{t}']-REST['spine_03']); v = ACD.inv().apply(tgt-c0); n = np.linalg.norm(v, axis=1); el = np.degrees(np.arcsin(np.clip(v[:, 1]/n, -1, 1))); az = np.degrees(np.arctan2(v[:, 2], np.abs(v[:, 0])+.12)); rch = np.clip((n-.45)/.25, 0, 1); cl = D['cl'+T]
            c2 = eul('z', (np.clip(el*.24+4, -4, 26)+cl[:, 1])*sgn, degrees=True)*eul('y', -(np.clip(az*.2*rch, -10, 20)+cl[:, 0])*sgn, degrees=True); d = CD*rv(gf(c2.as_rotvec(), 3, axis=0, mode=md))
            X[:, IX[f'clavicle_{t}']] = c0; G[IX[f'clavicle_{t}']] = A*d*R0[f'clavicle_{t}']; sh = c0+(A*d).apply(REST[f'upperarm_{t}']-REST[f'clavicle_{t}']); X[:, IX[f'upperarm_{t}']] = sh; bias = D['el'+T][:, 0]
            pos = dict(free); roll = np.zeros(F); wr = w.get('rev', np.zeros(F)); wl = np.ones(F)
            gerr = np.zeros((F, 3))
            for k in ('grip', 'rev'):
                if k in w: act = np.flatnonzero(w[k] > 1e-4); al = np.arange(F); j = np.searchsorted(act, al); j0 = act[np.clip(j-1, 0, len(act)-1)]; j1 = act[np.clip(j, 0, len(act)-1)]; ni = np.where(np.abs(al-j0) < np.abs(j1-al), j0, j1); g = solve_arm(sh[ni], ACD[ni], t, W[1][ni], W[0][ni], gy, k == 'rev', None, bias, [(int(round(q*s.fps)), pr) for q, sd, pr in s.anchor if sd == T], (np.ones(F) if k == 'rev' else wf) if t == 'r' else (wl if k == 'rev' else None), s.loop and len(act) == F); pos[k] = (g['wrist'], g['hand']); roll = roll+g['par'][:, 1]*wf*w[k]; gerr += (g['wrist']+g['hand'].apply(ak.SK.t[IX[f'weapon_{t}']])-W[0])*(np.clip((w[k]-.7)/.3, 0, 1)**2)[:, None]*(t == 'r')
            if len(w) == 1 and 'grip' in w or len(w) == 1 and 'rev' in w: r = g
            else: r = solve_arm(sh, ACD, t, free=blend(w, {k: pos[k] for k in SPACES if k in pos}), bias=bias, anchor=[(int(round(q*s.fps)), tuple(pr)[:1]) for q, sd, pr in s.anchor if sd == T], loop=s.loop)
            if t == 'r' and len(w) > 1:          # the hilt turns over inside a LOOSE hand: spread that roll out, but only there (a closed grip must not slip)
                m = gf(maximum_filter1d((w.get('grip', 0)+w.get('rev', 0) < .999).astype(float), 9), 2.); roll = roll+(gf(roll, 3., mode='nearest')-roll)*m
            if t == 'r' and ('grip' in w or 'rev' in w): W = (W[0], W[1]*rv(np.outer(roll, [0, 1, 0])))
            if fast: return
            gr = w.get('grip', np.zeros(F))+w.get('rev', np.zeros(F)); s_ = 'wrist_'+t; I = r['info']; k = int(np.argmax(np.abs(I[:, 0])/70+np.abs(I[:, 1])/32+np.maximum(0, I[:, 3])*10)); rep[s_] = dict(flex=round(float(np.abs(I[:, 0]).max()), 1), dev=round(float(np.abs(I[:, 1]).max()), 1), twist=round(float(np.abs(I[:, 2]).max()), 1), over_cm=round(float(I[:, 3].max()*100), 1), t=round(float(ts[k]), 2))
            s.info = getattr(s, 'info', {}); s.info[t] = I; s.par = getattr(s, 'par', {}); s.par[t] = r['par']
            X[:, IX[f'lowerarm_{t}']] = r['e']; X[:, IX[f'hand_{t}']] = r['wrist']; G[IX[f'hand_{t}']] = r['hand']; G[IX[f'upperarm_{t}']] = r['upper']; G[IX[f'lowerarm_{t}']] = r['lower']
            if t == 'r' and W is not None:
                i = IX['weapon_r']; X[:, i] = W[0]+gerr; G[i] = W[1]          # the sword keeps its own path; only the grip's reach error moves it, never the hand that is leaving
            if t == 'l' and W is not None:
                gap = np.linalg.norm(X[:, IX['hand_l']]+r['hand'].apply(ak.SK.t[IX['weapon_l']])-(X[:, IX['weapon_r']] if t == 'x' else W[0]+W[1].apply([0, gy, 0])), axis=1)*(gr > .999); rep['gap_l_cm'] = round(float(gap.max()*100), 1)
            s.grw = getattr(s, 'grw', {}); s.grw[t] = gr
        # --- legs
        for t, T in (('l', 'L'), ('r', 'R')):
            pos, q, tq, Y, aw = ank[t]; sf = np.zeros(F)
            for t0, t1, sg in s.legs: m = window(t0, t1, .05); pos = pos+(gf(pos, sg, axis=0, mode='nearest')-pos)*m[:, None]; q = q*rv((q.inv()*gq(q, sg)).as_rotvec()*m[:, None]); tq = tq*rv((tq.inv()*gq(tq, sg)).as_rotvec()*m[:, None]); sf = np.maximum(sf, m)
            th = pel+APD.apply(REST[f'thigh_{t}']-REST['pelvis']); fw = Y.apply([0, 0, 1.]); pf = APD.apply([0, 0, 1.]); pf[:, 1] *= .3+.7*aw; mid = (th+pos)/2; ow = np.zeros((F, 3)); ow[:, 0] = (.12 if t == 'l' else -.12)
            d = unit(unit(fw)*(.65*(1-aw))[:, None]+unit(pf)*(.35+.65*aw)[:, None]+A.apply(ow)); ax = unit(pos-th); d = unit(d-ax*(d*ax).sum(1, keepdims=True)); sgn = 1 if t == 'l' else -1; d = rv(ax*np.radians(-D['kn'+T][:, :1]*sgn)).apply(d)
            L = np.linalg.norm(pos-th, axis=1); k_ = .06*(l1+l2); L1 = (l1+l2)*.9995-k_; L = np.where(L > L1, L*(1-sf)+(L1+k_*(1-np.exp(-np.maximum(L-L1, 0)/k_)))*sf, L); L = np.clip(L, abs(l1-l2)+1e-3, (l1+l2)*.9995); ca = np.clip((l1*l1+L*L-l2*l2)/(2*l1*L), -1, 1); kn = th+ax*(l1*ca)[:, None]+d*(l1*np.sqrt(1-ca*ca))[:, None]; an = th+ax*L[:, None]
            du, df = unit(kn-th), unit(an-kn); xh = unit(np.cross(d, ax)); xh = np.where((np.cross(du, df)*xh).sum(1, keepdims=True) < -1e-4, -xh, xh)
            for n, dr in (('thigh', du), ('calf', df)): x = unit(xh-dr*(xh*dr).sum(1, keepdims=True)); G[IX[f'{n}_{t}']] = R.from_matrix(np.stack([x, dr, np.cross(x, dr)], -1))
            X[:, IX[f'thigh_{t}']] = th; X[:, IX[f'calf_{t}']] = kn; X[:, IX[f'foot_{t}']] = an; G[IX[f'foot_{t}']] = q*R0[f'foot_{t}']; G[IX[f'ball_{t}']] = tq*R0[f'ball_{t}']
        # --- local
        rot = np.repeat(ak.SK.r[None], F, 0)
        for i, p in enumerate(ak.SK.parent):
            if G[i] is not None and (p < 0 or G[p] is not None): rot[:, i] = (G[i] if p < 0 else G[p].inv()*G[i]).as_quat()
        for t, T in (('l', 'L'), ('r', 'R')):
            c = D['fn'+T].copy(); g = s.grw[t]; g = np.r_[(lambda z: np.r_[z, z[:1]])(gf(g[:-1], 1.8, mode='wrap'))] if s.loop else gf(g, 1.8, mode='nearest')          # fingers take ~5 frames to open or close, never one
            lo_ = np.clip(D['gp'+T], -.3, 1); c = c*(1-g)[:, None]+(np.asarray(FING['grip'])*(1-lo_)+np.asarray(FING['loose'])*lo_)*g[:, None]
            if T == 'R' and W is None: pass
            if sk.max() > 0:
                for j in range(4): c[:, j] += sk*.05*nz(8+j*.6, 200+j)*(1-g)
            for n, q in finger_rot(t, c).items():
                if n in GRIPQ: q = q*rv((q.inv()*GRIPQ[n]).as_rotvec()*(g[:, None]*(1-np.clip(lo_, 0, 1))))
                rot[:, IX[n]] = q.as_quat()
        g0 = G[0]; pos = {'root': Rp, 'pelvis': g0.inv().apply(X[:, IX['pelvis']]-Rp)}
        if W is not None and s.grw['r'].min() < .999: hq = G[IX['hand_r']]; pos['weapon_r'] = hq.inv().apply(X[:, IX['weapon_r']]-X[:, IX['hand_r']])
        c = Clip(s.name, ak.SK, rot, pos, s.fps, s.loop, s.meta); c.wing = dict(L=D['wL'], R=D['wR'], shake=sk, br=insl*br); c.two = s.grw['l']; c.meta = s.meta; c.info = s.info; c.par = s.par; c.lift = D['lift'][:, 0]+0; c.body_yaw = root[:, 2]+D['spin'][:, 0]
        for f in s.post: f(c)
        c.report = {**rep, **qa2(c)}
        if verbose: print(s.name, json.dumps(c.report)); diag(c)
        return c
def diag(c, lim=(72, 36, 96, 2.)):
    """list the time windows where a wrist or reach limit is broken"""
    for t in 'rl':
        I = np.abs(c.info[t]); o = []
        for j, (n, l) in enumerate(zip(('flex', 'dev', 'twist', 'over'), lim)):
            v = I[:, j]*(100 if n == 'over' else 1); on = v > l; ed = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); o += [f'{n} {a/60:.2f}-{(b-1)/60:.2f}:{(c.info[t][a:b, j][v[a:b].argmax()]*(100 if n=="over" else 1)):.0f}' for a, b in zip(ed[::2], ed[1::2])]
        print('  diag', t, ' | '.join(o) or 'clean')
def fkraw(c):
    P = np.zeros((c.frames, len(c.skel.names), 3)); Q = [None]*len(c.skel.names)
    for i, p in enumerate(c.skel.parent):
        t = c.pos.get(c.skel.names[i]); t = np.tile(c.skel.t[i], (c.frames, 1)) if t is None else t; r = RQ(c.rot[:, i])
        if p < 0: P[:, i] = t; Q[i] = r
        else: P[:, i] = P[:, p]+Q[p].apply(t); Q[i] = Q[p]*r
    return P, Q
def fkall(c):
    F = c.frames; P = np.zeros((F, len(c.skel.names), 3)); Q = [None]*len(c.skel.names)
    for i, p in enumerate(c.skel.parent):
        t = c.pos.get(c.skel.names[i]); t = np.tile(c.skel.t[i], (F, 1)) if t is None else t; r = RQ(c.rot[:, i])
        if p < 0: P[:, i] = t; Q[i] = r
        else: P[:, i] = P[:, p]+Q[p].apply(t); Q[i] = Q[p]*r
    return P, Q
BL = 1.22
def qa2(c):
    P, Q = fkall(c); r = {}; dt = 1/c.fps; sl = {}
    for t in 'lr':
        a = P[:, IX[f'ball_{t}']]; v = np.linalg.norm(np.diff(a[:, [0, 2]], axis=0), axis=1); on = (a[1:, 1] < BALL_H[t]+.012)&(a[:-1, 1] < BALL_H[t]+.012); sl[t] = round(float(np.sum(v[on])*100), 1)
    r['slide_cm'] = sl
    for t in 'lr':
        if sl[t] > 4: a = P[:, IX[f'ball_{t}']]; v = np.linalg.norm(np.diff(a[:, [0, 2]], axis=0), axis=1)*60; on = (a[1:, 1] < BALL_H[t]+.012)&(a[:-1, 1] < BALL_H[t]+.012)&(v > .15); ed = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); r['slide_t_'+t] = [(round(x/60, 2), round(y/60, 2), round(float(v[x:y].sum()/.6), 1)) for x, y in zip(ed[::2], ed[1::2])]
    r['min_ball_cm'] = round(float(min((P[:, IX[f'ball_{t}'], 1]-BALL_H[t]).min() for t in 'lr')*100), 1); r['min_knee_cm'] = round(float(P[:, [IX['calf_l'], IX['calf_r']], 1].min()*100), 1)
    w = IX['weapon_r']; tp = P[:, w]+Q[w].apply([0, BL, 0]); v = np.gradient(tp, dt, axis=0); sp = np.linalg.norm(v, axis=1); k = int(sp.argmax()); r['tip_mps'] = round(float(sp[k]), 1); r['tip_t'] = round(k*dt, 2); r['tip_min_y'] = round(float(tp[:, 1].min()), 2); r['tip_min_t'] = round(float(tp[:, 1].argmin()*dt), 2)
    y = Q[w].apply([0, 1, 0]); vv = unit(v-y*(v*y).sum(1, keepdims=True)); e = Q[w].apply([1, 0, 0]); ang = np.degrees(np.arccos(np.clip((e*vv).sum(1), -1, 1))); fast = sp > max(5., .45*sp.max()); 
    if fast.any(): r['edge_max'] = int(ang[fast].max()); r['edge_t'] = round(float(np.where(fast)[0][ang[fast].argmax()]*dt), 2)
    # fast windows
    on = sp > max(6., .4*sp.max()); ed = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); r['fast'] = [(round(a*dt, 2), round((b-1)*dt, 2), round(float(sp[a:b].max()), 1)) for a, b in zip(ed[::2], ed[1::2])]
    r['root'] = [round(float(x), 2) for x in (P[-1, 0]-P[0, 0])[[0, 2]]]
    # blade through body: distance blade axis - head / torso / thighs
    b0 = P[:, w]+Q[w].apply([0, .16, 0]); m = {}
    segs = (('Head', 'Head', .13), ('spine_02', 'neck_01', .17), ('pelvis', 'spine_02', .16), ('thigh_l', 'calf_l', .08), ('thigh_r', 'calf_r', .08), ('calf_l', 'foot_l', .06), ('calf_r', 'foot_r', .06))
    for a, b, rad in segs:
        pa, pb = P[:, IX[a]].copy(), P[:, IX[b]].copy()
        if a == 'Head': pb = pa+Q[IX['Head']].apply(R0['Head'].inv().apply([0, .24, .02])); pa = pa+Q[IX['Head']].apply(R0['Head'].inv().apply([0, .06, .03]))
        s = np.linspace(0, 1, 24)[None, :, None]; u = np.linspace(0, 1, 6)[None, :, None]; A_ = b0[:, None]+(tp-b0)[:, None]*s; B_ = pa[:, None]+(pb-pa)[:, None]*u; d = np.linalg.norm(A_[:, :, None]-B_[:, None], axis=3).min((1, 2))-rad; k = int(d.argmin())
        if d[k] < .0: m[a+'-'+b] = (round(float(d[k]*100), 1), round(k*dt, 2))
    r['blade_hits_body_cm'] = m; return r
# ---------------------------------------------------------------- viewer (own: real boss, weapon_r tracks, close-ups, perspective-free contact sheets)
_B = {}
def _body(char):
    import view3d as v3
    if char not in _B:
        from gltf_kit import Glb
        b, bs = v3.load_body(char or ak.UAL2); g = Glb(char or ak.UAL2); sk_ = g.j['skins'][0]; m = np.asarray(g.acc(sk_['inverseBindMatrices']), float).reshape(-1, 4, 4).transpose(0, 2, 1); IB = np.tile(np.eye(4), (len(bs.names), 1, 1))
        for k, i in enumerate(sk_['joints']): IB[bs.ix[g.j['nodes'][i]['name']]] = m[k]
        bs.ibm = IB; _B[char] = (b, bs)
    return _B[char]
def look(clips, out, char=None, weapon=None, n=12, frames=None, views=('q', 'front'), size=230, half=None, focus='body', trail=True, blade=None, t=None, rows=None, hide_wings=False):
    """focus: 'body' (follows pelvis), 'head', 'handL', 'handR', 'world' (static camera)"""
    import view3d as v3
    from PIL import Image, ImageDraw
    blade = BL if blade is None else blade; import anim_boss2_wings as aw; clips = [aw.extend(WG, c) if WG and hasattr(c, 'wing') else c for c in (clips if isinstance(clips, (list, tuple)) else [clips])]
    for c in clips: hasattr(c, 'wrep') and print('  wings', c.name, json.dumps(c.wrep))
    body, bs = _body(char); PB = bs.fk()[0]; ms = PB[bs.ix['pelvis'], 1]/.917; wp = v3.load_static(weapon) if weapon else None; tiles_all = []; clips = clips if isinstance(clips, (list, tuple)) else [clips]
    for c in clips:
        fr = [int(round(x*c.fps)) for x in t] if t is not None else frames or [int(round((c.frames-1)*k/(n-1))) for k in range(n)]; fr = [min(f, c.frames-1) for f in fr]
        cs = c.skel; rot = np.array([c.rot[:, cs.ix[nm]] if nm in cs.ix else np.tile(bs.r[i], (c.frames, 1)) for i, nm in enumerate(bs.names)]).transpose(1, 0, 2); tiles = []; tips = []
        for f in range(c.frames):
            if not (trail or f in fr): continue
            tt = bs.t.copy()
            for b, v in c.pos.items():
                if b in bs.ix: tt[bs.ix[b]] = v[f]*ms
            if f in fr:
                P, Q = bs.fk(rot[f], tt); G4 = np.tile(np.eye(4), (len(P), 1, 1)); G4[:, :3, :3] = RQ(Q).as_matrix(); G4[:, :3, 3] = P; M = (G4@bs.ibm)[:, :3]; pw = [(*v3.skin(p, M), p['UV'], p['I'], p['color'], p['tex']) for p in body]
            else: P, Q = bs.fk(rot[f], tt)
            if 'weapon_r' in bs.ix: wq, wx = RQ(Q[bs.ix['weapon_r']]), P[bs.ix['weapon_r']]
            else:
                i = IX['weapon_r']; hq = RQ(Q[bs.ix['hand_r']]); lt = c.pos['weapon_r'][f] if 'weapon_r' in c.pos else ak.SK.t[i]; wq = hq*RQ(c.rot[f, i]); wx = P[bs.ix['hand_r']]+hq.apply(lt*ms)
            tips.append(wx+wq.apply([0, blade*ms, 0]))
            if f in fr:
                if wp: pw += [(wq.apply(a)+wx, wq.apply(b), u, i, col, tx) for a, b, u, i, col, tx in wp]
                else:
                    for a, b, w, d_, col, ox in ((.10, blade, .045, .010, (.7, .78, .9), 0), (-.30, .10, .016, .016, (.25, .15, .08), 0), (.12, blade*.97, .010, .013, (1, .08, .05), .042), (.09, .13, .15, .018, (.5, .45, .3), 0)):
                        vv, I = v3._tube(a*ms, b*ms, w*ms, d_*ms); vv = vv+[ox*ms, 0, 0]; pw.append((wq.apply(vv)+wx, v3._vn(wq.apply(vv), I), np.zeros((36, 2)), I, col, None))
                pv = P[bs.ix['pelvis']]; hd = P[bs.ix['Head']]
                ce = {'body': np.array([pv[0], max(ms*1.0, pv[1]*1.0), pv[2]]), 'head': hd+[0, .02*ms, 0], 'chest': (hd+P[bs.ix['spine_02']])/2, 'handL': P[bs.ix['hand_l']], 'handR': P[bs.ix['hand_r']], 'world': np.array([0, ms, 0])}[focus]
                tiles.append((f, pw, ce, len(tips)))
        tiles_all.append((c, tiles, np.array(tips)))
    H = (half or dict(body=2.2, head=.42, chest=.7, handL=.3, handR=.3, world=2.2)[focus])*ms; W = Image.new('RGB', (size*max(len(x[1]) for x in tiles_all), (size+14)*len(clips)*len(views))); dr = ImageDraw.Draw(W); row = 0
    for c, tiles, tips in tiles_all:
        for vw in views:
            y0 = row*(size+14); dr.text((4, y0+1), f'{c.name} [{vw}] {c.length:.2f}s', fill=(255, 220, 90))
            for k, (f, pw, ce, nt) in enumerate(tiles):
                im, (r_, u_) = v3.draw(pw, vw, ce, H, size); q = ImageDraw.Draw(im)
                if trail and nt > 1: q.line([(size/2+float((p-ce)@r_)*size/2/H, size/2-float((p-ce)@u_)*size/2/H) for p in tips[max(0, nt-20):nt]], fill=(255, 150, 60), width=2)
                q.text((3, 3), f'{f/c.fps:.2f}', fill=(255, 255, 255)); W.paste(im, (k*size, y0+14))
            row += 1
    W.save(out, quality=86); return out
def proxy_body():
    """limb lengths of the boss before its rig exists (landmarks from rig_boss.py), so authoring is already on the right proportions"""
    from gltf_kit import fit_skeleton, add_sockets
    K, OFF = 2.25, np.array([0, .9452, -.06]); m = lambda p: (np.asarray(p, float)+OFF)*K; g = {n: m(p) for n, p in dict(pelvis=(0, -.09, .020), spine_01=(0, .03, .045), spine_02=(0, .14, .055), spine_03=(0, .26, .045), neck_01=(0, .43, .020), Head=(0, .515, .045)).items()}
    L = dict(upperarm=(.215, .350, .030), lowerarm=(.308, .105, .042), hand=(.374, -.108, .078), thigh=(.100, -.085, .055), calf=(.143, -.425, .062), foot=(.188, -.815, .005), ball=(.222, -.930, .140))
    for n, p in L.items(): g[n+'_l'] = m(p); g[n+'_r'] = m(p)*[-1, 1, 1]
    g['_scale'] = 2.0; s = add_sockets(fit_skeleton(g), 2.0); return s
def use_skel(b, offy=None):
    """solve on this skeleton's own rest pose (canonical units); feet are un-splayed so that foot yaw 0 = toes straight ahead"""
    global MS, OFFY, BL
    PB, QB = b.fk(); MS = PB[b.ix['pelvis'], 1]/.917
    for n, i in IX.items():
        if n in b.ix and i > 0: ak.SK.t[i] = b.t[b.ix[n]]/MS; ak.SK.r[i] = b.r[b.ix[n]]
    ak.P0, ak.Q0 = ak.SK.fk(); ak.REST.update({n: ak.P0[i].copy() for n, i in IX.items()}); ak.R0.update({n: RQ(ak.Q0[i]) for n, i in IX.items()})
    for t in 'lr':
        f, q = ak.REST[f'foot_{t}'], ak.REST[f'ball_{t}']; Y = R.from_euler('y', -np.arctan2(q[0]-f[0], q[2]-f[2])); ak.REST[f'ball_{t}'] = f+Y.apply(q-f)
        for n in (f'foot_{t}', f'ball_{t}'): ak.R0[n] = Y*ak.R0[n]
        FOOT_H[t] = f[1]; BALL_H[t] = q[1]
    if offy is not None: OFFY = offy/MS
BOSSGLB = ROOTDIR+'/game/char/boss.glb'
GRIPQ = {}; WG = None
def setup():
    """boss.glb if it exists (rest pose, sockets, published finger grip, wings, Requiem's real length), else a proxy with his limb lengths"""
    global BL, WG
    if not os.path.exists(BOSSGLB): use_skel(proxy_body()); return None
    import importlib, anim_boss2_wings as aw; importlib.reload(aw)
    b = load_skeleton(BOSSGLB); doc = json.load(open(BOSSGLB.replace('.glb', '.json'))); w = json.load(open(ROOTDIR+'/game/weapons/weapons.json')).get('requiem', {})
    use_skel(b, w.get('offhand_y', -.27)); BL = w.get('trail', {}).get('tip_y', 2.46)/MS; GRIPQ.update({n: RQ(np.array(q)) for n, q in doc['grip']['rotations'].items()}); WG = aw.Wings(b, doc); return BOSSGLB
