"""LOCO library: locomotion for the three stances + every generic player action -> game/anim/loco.glb + loco.json
  python pipeline/anim_loco.py solve [names|globs...]   solve clips (cached in SCRATCH/out/anim-loco/cache), prints reports
  python pipeline/anim_loco.py sheet out.jpg name [name...] [-v q,side] [-n 12] [-s 230] [-f 0,5,9]
  python pipeline/anim_loco.py build                     solve what is missing/stale, write glb + json
Actor space as in animkit: +Z forward, +X own left, +Y up."""
import sys, os, json, fnmatch, pickle, hashlib, inspect
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from animkit import *
import animkit as AK
from anim_loco_rig import *
from anim_loco_gait import *
from scipy.interpolate import CubicSpline, PchipInterpolator, BPoly
OUT = SCRATCH+'/out/anim-loco'; CACHE = OUT+'/cache'; GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game')
os.makedirs(CACHE, exist_ok=True)
PI2 = 2*np.pi; UP = np.array([0, 1., 0])
OFFH = dict(ls=-.075, gs=-.19, kt=-.135)          # off-hand grip on the hilt, metres below the main hand
CLIPS = {}
def clip(name, **ev):
    def deco(fn): CLIPS[name] = (fn, ev); return fn
    return deco

# ---------- small tools ----------
def lhand(pos, fingers, palm):
    """left hand bone rotation from finger direction and palm direction"""
    y = unit(fingers); x = np.asarray(palm, float); x = unit(x-y*(x@y)); return dict(pos=np.asarray(pos, float), rot=R.from_matrix(np.stack([x, y, np.cross(x, y)], 1)))
def rhand(pos, fingers, palm):
    y = unit(fingers); x = -np.asarray(palm, float); x = unit(x-y*(x@y)); return dict(pos=np.asarray(pos, float), rot=R.from_matrix(np.stack([x, y, np.cross(x, y)], 1)))
def sw(pos, dir, edge): return dict(pos=np.asarray(pos, float), dir=dir, edge=edge)
def wave(ph, amp, lag=0., k=1): return amp*np.cos(PI2*k*(ph-lag))
def solve_loop(name, F, tracks, base=None, lh=0., offhand_y=-.22, pad=None, feet=None, fing=None, relax=None, wchest=None, polefoot=.65):
    """tracks: {channel: periodic (F,k) array | Rotation(F)}. Solves pad+F+pad frames and keeps the middle, so the loop is seamless."""
    pad = pad or min(F, 30); ii = np.arange(-pad, F+pad+1) % F
    a = Act2(name, (len(ii)-1)/60, base=None if base is None else base.take(ii), offhand_y=offhand_y)
    for k, v in tracks.items(): a.tr[k] = DT(v[ii] if not np.isscalar(v) else np.full((len(ii), 1), v))
    if feet: a.feet = {t: tuple(x[ii] for x in f) for t, f in feet.items()}
    if fing: a.fing = fing
    if relax: a.relax = relax
    a.wchest = wchest; a.polefoot = polefoot
    a.lh = [(0, float(lh))] if np.isscalar(lh) else [(i/60, float(lh[j])) for i, j in enumerate(ii)]
    c = a.solve(verbose=False); rep = c.report; arm = {k: v[pad:pad+F+1] for k, v in c.arm.items()}; c = trim(c, pad/60, (pad+F)/60, name); c.arm = arm; c.rot = continuous(c.rot)
    c.rot[-1] = c.rot[0]*np.sign((c.rot[0]*c.rot[-1]).sum(-1, keepdims=True)+1e-12)
    for k in c.pos: c.pos[k][-1] = c.pos[k][0]
    c.loop = True; c.report = {**rep, **qa(c)}; return c

# ---------- idles ----------
def idle_tracks(F, pose, breath=1, bx=.008, by=.007, tip=1.5):
    """A held stance made alive: breathing (chest, shoulders, weapon carried by them, all phase-shifted), a slow weight shift between the feet, a tiny head drift."""
    ph = np.arange(F)/F; o = {}; br = lambda lag: np.sin(PI2*breath*(ph-lag)); sl = lambda lag: np.sin(PI2*(ph-lag)); one = np.ones(F)
    row = lambda *c: np.stack([np.broadcast_to(np.asarray(x, float), (F,)) for x in c], 1)
    px, py, pz = pose['pelvis']; y, p, r = pose['pelvis_rot']; o['pelvis'] = row(px+bx*sl(.1), py+.0035*br(.16)-.003*sl(.1)**2, pz+.004*np.sin(PI2*(ph-.3)))
    o['pelvis_rot'] = row(y+1.0*sl(.18), p-.5*br(.1), r-.9*sl(.1))
    y, p, r = pose['chest']; o['chest'] = row(y+1.0*sl(.28), p-2.0*br(.02), r+.9*sl(.14))
    y, p, r = pose['head']; o['head'] = row(y-1.6*sl(.24)+.8*np.sin(PI2*2*(ph-.4)), p+1.5*br(.06), r*one)
    for k in ('footL', 'footR'): o[k] = np.tile(np.asarray(pose[k], float), (F, 1))
    for k in ('clavL', 'clavR'): c = pose.get(k, (0, 0)); o[k] = row(c[0]*one, c[1]+2.2*br(.03))
    s = pose['sword']; q0 = frame(s['dir'], s['edge']); o['sp'] = np.asarray(s['pos'])+row(bx*.6*sl(.16), by*br(.07), .004*sl(.4))
    ax = q0.apply([0, 0, 1.]); ax2 = q0.apply([1., 0, 0]); o['sq'] = R.from_rotvec(np.radians(np.outer(tip*br(.16), ax)+np.outer(tip*.8*sl(.3), ax2)))*q0
    if 'lh' in pose:
        l = pose['lh']; o['lp'] = l['pos']+row(bx*.6*sl(.14), by*br(.09), .005*br(.12)); o['lq'] = R.from_rotvec(np.radians(np.outer(1.4*br(.13), l['rot'].apply([0, 0, 1.]))))*l['rot']
    for k in ('elbowL', 'elbowR'):
        if k in pose: o[k] = np.full((F, 1), float(pose[k]))
    return o
STANCE = {
 'ls': dict(F=240, pelvis=(-.012, -.066, -.012), pelvis_rot=(-22, 5, 0), chest=(-9, 8, 1), head=(29, -7, 0), footL=(.14, .17, 7, 0, 0), footR=(-.135, -.20, -42, 0, 0), clavR=(-2, -3),
    sword=sw((-.365, .85, .05), (-.20, -.46, .865), (0, -.9, -.45)), lh=lhand((.105, 1.075, .375), (-.86, .10, .50), (-.50, -.10, -.86))),
 'gs': dict(F=264, pelvis=(-.012, -.088, -.012), pelvis_rot=(-24, 7, 0), chest=(1, 14, 2), head=(21, -15, 0), footL=(.155, .21, 8, 0, 0), footR=(-.165, -.24, -50, 0, 0), elbowL=-14, clavL=(6, -4), clavR=(4, -3),
    sword=sw((-.125, .845, .345), (-.36, -.41, .84), (-.1, -.88, -.45))),
 'kt': dict(F=228, pelvis=(0, -.064, .012), pelvis_rot=(7, 3, 0), chest=(-3, 5, 0), head=(-4, -4, 0), footL=(.115, -.21, 14, 0, 7), footR=(-.10, .19, -2, 0, 0), elbowL=8, elbowR=8, clavR=(3, -3), clavL=(3, -3),
    sword=sw((-.04, .955, .395), (.035, .47, .88), (0, -.88, .47))),
}
def make_idle(s):
    P = STANCE[s]; return solve_loop(f'{s}_idle', P['F'], idle_tracks(P['F'], P), lh=0. if s == 'ls' else 1., offhand_y=OFFH[s])
for _s in STANCE: clip(f'{_s}_idle', offhand=int(_s != 'ls'))(lambda s=_s: make_idle(s))

# ---------- gaits x stances x directions ----------
SHIELD = {'walk': lhand((.115, 1.055, .365), (-.80, .04, .60), (-.60, -.10, -.80)), 'jog': lhand((.095, 1.115, .33), (-.86, .14, .48), (-.50, -.12, -.86)), 'sprint': lhand((.235, 1.08, .29), (-.47, .14, .87), (-.82, -.34, -.45))}
def upper(s, gait, B, ph):
    """the stance's upper body carried by the gait: weapon inertia (lag), shield weight, free arm as counterweight. -> tracks, lh, fingers"""
    o = {}; fing = {}; lh = 0.; wch = None; X, Y, Z = np.eye(3); sw_ = lambda lag=0., k=1: np.cos(PI2*k*(ph-lag))   # sw_ = +1 when the RIGHT arm belongs in front (left foot leading)
    def wpn(pos, dir, edge, swing=(0, 0, 0), lag=.02, pitch=0., yaw=0., plag=.09, bob=0., kr=1.):
        P, Q = B.carry(pos, frame(dir, edge), ph, .035, kr); P = P+np.outer(sw_(lag), swing); Q = osc(osc(Q, X, pitch, ph, plag), Y, yaw, ph, plag); Q = osc(Q, X, bob, ph, .30, 2); o['sp'], o['sq'] = P, Q
    def left(h, swing=(0, 0, 0), lag=.02, rot=0., ax=(1, 0, 0), kr=1.):
        P, Q = B.carry(h['pos'], h['rot'], ph, .03, kr); o['lp'] = P-np.outer(sw_(lag), swing); o['lq'] = osc(Q, ax, rot, ph, lag+.04)
    def pump(front, back, lag=.03):
        """free left arm swinging between two hand poses (front when the right foot leads)"""
        w = (1-sw_(lag))/2; Pf, Qf = B.carry(front['pos'], front['rot'], ph, .03); Pb, Qb = B.carry(back['pos'], back['rot'], ph, .03); m = (Pf+Pb)/2+[0, -.03, 0]; o['lp'] = Pb*(1-w)[:, None]+Pf*w[:, None]+(4*w*(1-w))[:, None]*(m-(Pf+Pb)/2); o['lq'] = Qb*R.from_rotvec((Qb.inv()*Qf).as_rotvec()*w[:, None])
    if s == 'ls':
        fing['l'] = [(0, 'fist')]
        if gait == 'walk': wpn((-.35, .86, .10), (-.17, -.44, .88), (0, -.9, -.45), (.012, .012, .075), pitch=5, plag=.10, bob=1.2); left(SHIELD['walk'], (.0, .0, .022), rot=2)
        if gait == 'jog': wpn((-.385, .93, .085), (-.34, -.20, .92), (0, -.95, -.25), (.028, .030, .105), pitch=9, yaw=-4, plag=.10, bob=3); left(SHIELD['jog'], (.012, .008, .035), rot=4)
        if gait == 'sprint': wpn((-.365, .92, -.115), (-.30, -.32, -.90), (-.1, -.92, .35), (.01, .02, .06), pitch=5, yaw=3, plag=.12, bob=3); left(SHIELD['sprint'], (.015, .012, .05), rot=5)
    if s == 'gs':
        # resting on the right shoulder: keyed in the ribcage frame, so it rides the shoulder; it only rocks a little over that pivot when the body drops
        amp = {'walk': .7, 'jog': 2.0, 'sprint': 1.7}[gait]; d = unit({'walk': [-.13, .54, -.83], 'jog': [-.13, .40, -.90], 'sprint': [-.13, .29, -.95]}[gait]); piv = np.array([-.24, .278, -.04]); Q0 = frame(d, (.77, .61, .16));   # the flat lies on the pauldron, outside its neck guard (measured on player.glb)
        rk = R.from_rotvec(np.radians(amp*(np.cos(PI2*2*(ph-.33))+.4*sw_(.12)))[:, None]*np.array([1., 0, 0])); o['cq'] = rk*Q0; o['cp'] = piv-rk.apply(d)*.40
        o['sp'] = np.zeros((len(ph), 3)); o['sq'] = R.concatenate([Q0]*len(ph)); wch = 1.
        if gait == 'walk': pump(lhand((.245, .875, .235), (-.10, -.72, .68), (-.96, -.1, -.2)), lhand((.315, .845, -.165), (.04, -.95, -.30), (-.95, 0, .1)))
        if gait == 'jog': pump(lhand((.135, 1.135, .335), (-.45, .42, .79), (-.85, -.1, -.45)), lhand((.335, .985, -.115), (.05, -.62, .78), (-.99, 0, 0))); fing['l'] = [(0, ('relax', 'fist', .6))]
        if gait == 'sprint': pump(lhand((.125, 1.245, .355), (-.38, .66, .64), (-.88, -.2, -.35)), lhand((.335, .985, -.185), (.05, -.70, .71), (-.99, 0, 0))); fing['l'] = [(0, ('relax', 'fist', .6))]
    if s == 'kt':
        if gait == 'walk': wpn((-.155, .90, .305), (-.30, -.36, .885), (0, -.92, -.38), (.006, .006, .026), pitch=2.2, yaw=1.6, bob=1.2); lh = 1.
        if gait == 'jog': wpn((-.235, .915, .10), (-.36, -.26, -.895), (-.12, -.95, .32), (.015, .012, .045), pitch=3, yaw=3, bob=2.4); lh = 1.
        if gait == 'sprint':
            wpn((-.395, .93, -.10), (-.34, -.24, -.91), (-.1, -.95, .28), (.02, .02, .055), pitch=4, yaw=4, plag=.12, bob=3); pump(lhand((.125, 1.215, .355), (-.38, .62, .68), (-.88, -.2, -.35)), lhand((.335, .985, -.175), (.05, -.70, .71), (-.99, 0, 0))); fing['l'] = [(0, ('relax', 'open', .35))]
    return o, lh, fing, wch
LEAN = {('ls', 'walk'): (-3, 0, 0), ('gs', 'walk'): (0, 0, 0), ('kt', 'walk'): (4, 0, 0), ('ls', 'jog'): (-5, 0, 0), ('gs', 'jog'): (3, 2, 0), ('kt', 'jog'): (-16, 1, 0), ('ls', 'sprint'): (-9, 0, 0), ('gs', 'sprint'): (3, 2, 0), ('kt', 'sprint'): (-9, 0, 0)}   # mean ribcage yaw, extra pitch
def make_gait(s, gait, dr='f'):
    key = gait+{'f': '', 'b': '_b', 'l': '_s', 'r': '_s'}[dr]; g = GAIT[key]; F = g['F']; ph = np.arange(F)/F; sg = {'l': 1, 'r': -1}.get(dr, 0); th = {'f': 0, 'b': 180, 'l': 90, 'r': -90}[dr]
    hy = sg*(36 if gait == 'walk' else 45); fy = sg*(40 if gait == 'walk' else 52); B = Body(g, th, hy, twist=.85); cy, cp, _ = LEAN[s, gait]; k = .5 if (sg and np.sign(cy) != sg) else 1.
    base = B.cyaw; B.cyaw = lambda x: base(x)+cy*k; bp = B.cpitch; B.cpitch = lambda x: bp(x)+cp
    tr = B.tracks(ph); B.cyaw = base; feet, on = legs(g, ph, th, hy, fy, width=.082 if not sg else (.10 if gait == 'walk' else .088), splay=5 if dr != 'b' else 7)
    up, lh, fing, wch = upper(s, gait, B, ph); tr.update(up)
    if (s, gait, dr) == ('kt', 'jog', 'l'): tr['sp'] = tr['sp']+[.035, .012, .02]   # keeps the left hand within reach of the pommel
    if (s, gait, dr) == ('kt', 'jog', 'r'): tr['sp'] = tr['sp']+[-.022, .022, .01]   # guard clear of the lifted right thigh
    c = solve_loop(f'{s}_{gait}' + (f'_{dr}' if gait != 'sprint' else ''), F, tr, lh=lh, offhand_y=OFFH[s], pad=F, feet=feet, fing=fing, relax={'l': .75} if s != 'ls' and not lh else None, wchest=wch)
    P, _ = fkb(c); w = 0.; d = np.array([np.sin(np.radians(th)), np.cos(np.radians(th))])
    for t, o in (('l', 0), ('r', .5)):
        n = np.r_[on[t], on[t][:1]]; b = P[:, IX[f'ball_{t}']][:, [0, 2]]; v = np.diff(b, axis=0)*60+d*g['V']; m = n[:-1] & n[1:] & (P[:-1, IX[f'ball_{t}'], 1] < .017) & (P[1:, IX[f'ball_{t}'], 1] < .017); w = max(w, np.linalg.norm(v[m], axis=1).max() if m.any() else 9.)
    c.report['plant_slip_mps'] = round(float(w), 3); c.events = dict(speed=g['V'], steps=[0., round(F/120, 3)], offhand=int(lh)); return c
for _s in STANCE:
    for _g in ('walk', 'jog'):
        for _d in 'fblr': clip(f'{_s}_{_g}_{_d}')(lambda s=_s, g=_g, d=_d: make_gait(s, g, d))
    clip(f'{_s}_sprint')(lambda s=_s: make_gait(s, 'sprint'))

# ---------- proxies for the sheets (until the real models exist) ----------
def proxy_shield():
    p = OUT+'/shield.glb'
    if not os.path.exists(p):
        yz = np.array([(.02, .30), (.17, .36), (.32, .30), (.40, .12), (.37, -.12), (.17, -.52), (-.03, -.12), (-.06, .12)]); n = len(yz); dome = lambda y, z: -.075-.05*(1-((y-.17)/.24)**2)*(1-((z+.05)/.5)**2).clip(0, 1)
        P = [[dome(y, z), y, z] for y, z in yz]+[[-.135, .17, -.02]]; I = [x for i in range(n) for x in (i, (i+1) % n, n)]; w = Writer(); P = np.array(P); P = P[np.array(I)]; I = np.arange(len(P)); from view3d import _vn
        at = dict(POSITION=w.acc(P.astype('f4'), 'VEC3', None, True), NORMAL=w.acc(_vn(P, I).astype('f4'), 'VEC3')); w.j.update(meshes=[dict(primitives=[dict(attributes=at, indices=w.acc(I.astype('u4'), 'SCALAR'), material=0)])], materials=[dict(pbrMetallicRoughness=dict(baseColorFactor=[.35, .42, .6, 1]))], nodes=[dict(mesh=0, name='shield')], scenes=[dict(nodes=[0])], scene=0); w.save(p)
    return p
BLADE = dict(ls=.90, gs=1.42, kt=.84)
def look(c): s = c.name[:2]; return s if s in BLADE else 'ls'
def assets(s):
    g = lambda *p: next((os.path.join(GAME, x) for x in p if os.path.exists(os.path.join(GAME, x))), None)
    return dict(char=g('char/player.glb'), weapon=g({'ls': 'weapons/longsword.glb', 'gs': 'weapons/claymore.glb', 'kt': 'weapons/katana.glb'}[s]), shield=g('weapons/kshield.glb'))
def look_of(proxy=False, shield=None):
    def A(c):
        s = look(c); a = {} if proxy else assets(s); return dict(char=a.get('char'), weapon=a.get('weapon'), blade=BLADE[s], shield=(assets('ls').get('shield') or proxy_shield()) if (s == 'ls' if shield is None else shield) else None)
    return A

# ---------- one-shots live in anim_loco_acts ----------
import anim_loco_acts as ACT
ACT.CTX.update(STANCE=STANCE, OFFH=OFFH, idle_tracks=idle_tracks, solve_loop=solve_loop, lhand=lhand, rhand=rhand, cached=lambda n: cached(n))
import anim_loco_fast as FAST
# which pose each end of a one-shot must meet exactly (default: the stance idle)
_I = ('ls_idle', 0); ENDS = dict(knockdown=(_I, None), getup=(('knockdown', -1), _I), death_b=(_I, None), death_f=(_I, None), rest_sit=(_I, ('rest_idle', 0)), rest_stand=(('rest_idle', 0), _I), rest_idle=(None, None), rise_grave=(None, _I), fall=(None, None), land=(None, _I))
def pinned(n, fn):
    def go():
        def at(e, t): c = cached(e[0]); P, M = fkb(c); return FAST.arm_params(P[e[1]], M[e[1]], t)
        a, b = ENDS.get(n, (_I, _I)); pin = {t: (a and at(a, t), b and at(b, t)) for t in 'lr'}; FAST.PIN.clear(); FAST.PIN.update(pin)
        try: return fn()
        finally: FAST.PIN.clear()
    return go
CLIPS.update({n: (pinned(n, f), *r) for n, (f, *r) in ACT.ACTS.items()})

# ---------- cache / cli ----------
def expand(pats): return [n for n in CLIPS if any(fnmatch.fnmatch(n, p) for p in (pats or ['*']))]
def solve(n, fresh=True):
    p = f'{CACHE}/{n}.pkl'
    if not fresh and os.path.exists(p): return pickle.load(open(p, 'rb'))
    c = CLIPS[n][0](); c.name = n; c.events = {**CLIPS[n][1], **(c.events or {})}; t = p+str(os.getpid()); pickle.dump(c, open(t, 'wb')); os.replace(t, p); return c
def cached(n): return solve(n, False)
def _job(n):
    import time; t = time.time(); c = solve(n); return n, c.report, round(time.time()-t, 1)
def run(names, procs=2):
    if len(names) == 1: r = [_job(names[0])]
    else:
        import multiprocessing as mp
        with mp.Pool(min(procs, len(names))) as pool: r = list(pool.imap(_job, names))
    for n, rep, t in r: print(f'{n:12s} {t:5.1f}s', json.dumps(rep), flush=True)
def armtable(c, step=5):
    """wrists over time + clearance (cm) of blade, shield, elbows, hands, knees above the floor"""
    P, M = fkb(c); s = c.name[:2]; bl = BLADE.get(s, .90); W = IX['weapon_r']; d = np.linspace(-.12, bl, 24); by = (P[:, W, None, 1]+M[:, W, 1, 1][:, None]*d).min(1); L = IX['lowerarm_l']; sv = np.array([(-.08, y, z) for y, z in ((.17, .36), (.17, -.52), (.40, .12), (.37, -.12), (.32, .30), (-.03, -.12))]); sy = (P[:, L, None, 1]+np.einsum('fj,vj->fv', M[:, L, 1], sv)).min(1); cm = lambda v: int(round(v*100)); print(c.name, 'frame | R flex dev twist over | L flex dev twist over | blade shield | elbow R L | hand R L | knee R L | head pelvis')
    for f in range(0, c.frames, step):
        r, l = c.arm['r'][f], c.arm['l'][f]; bad = ('*' if abs(r[0]) > 72 or abs(r[1]) > 36 or abs(r[2]) > 92 or r[3] > .02 else ' ')+('*' if abs(l[0]) > 72 or abs(l[1]) > 36 or l[3] > .02 else ' ')+('_' if by[f] < -.005 else ' ')+('_' if sy[f] < -.02 and s in ('ls', c.name[:2]) else ' ')
        print(f'{f:4d}{bad}|{r[0]:5.0f}{r[1]:5.0f}{r[2]:5.0f}{r[3]*100:5.1f} |{l[0]:5.0f}{l[1]:5.0f}{l[2]:5.0f}{l[3]*100:5.1f} |{cm(by[f]):5d}{cm(sy[f]):5d} |'+' |'.join(''.join(f'{cm(P[f, IX[b], 1]):5d}' for b in g) for g in (('lowerarm_r', 'lowerarm_l'), ('hand_r', 'hand_l'), ('calf_r', 'calf_l'), ('Head', 'pelvis'))))
def build(names=None):
    """write everything that is cached (in CLIPS order)"""
    cs = [cached(n) for n in CLIPS if os.path.exists(f'{CACHE}/{n}.pkl')]; J = {}
    for c in cs:
        e = dict(len=round(c.length, 4), loop=bool(c.loop), root=[round(float(x), 3) for x in (c.pos['root'][-1]-c.pos['root'][0])[[0, 2]]]); e.update(offhand=0); e.update(c.events or {}); e.update({'steps': sorted(e['steps'])} if 'steps' in e else {}); J[c.name] = e
    os.makedirs(GAME+'/anim', exist_ok=True); t = f'{GAME}/anim/loco_{os.getpid()}.glb'; save_anims(t, SK, cs); os.replace(t, GAME+'/anim/loco.glb')
    open(GAME+'/anim/loco.json', 'w').write('{\n'+',\n'.join(f'{json.dumps(k)}: {json.dumps(v)}' for k, v in J.items())+'\n}\n'); print(len(cs), 'clips ->', GAME+'/anim/loco.glb', os.path.getsize(GAME+'/anim/loco.glb')//1024, 'KB')
if __name__ == '__main__':
    cmd, av = sys.argv[1], sys.argv[2:]
    def opt(f, d, cast=str):
        if f in av: i = av.index(f); v = cast(av[i+1]); del av[i:i+2]; return v
        return d
    if cmd == 'solve': run(expand(av))
    elif cmd == 'build': build()
    elif cmd == 'arm':
        for n in expand([x for x in av if not x.isdigit()]): armtable(cached(n), next((int(x) for x in av if x.isdigit()), 5))
    elif cmd == 'sheet':
        import anim_loco_view as LV
        v = opt('-v', 'q,side,front,qb').split(','); n = opt('-n', 10, int); z = opt('-s', 230, int); f = opt('-f', None, lambda x: [int(i) for i in x.split(',')]); h = opt('-h', 1.35, float); cy = opt('-y', .95, float); proxy = opt('-p', 0, int); sh = opt('-sh', None, int); fo = opt('-follow', 1, int); mt = opt('-mount', 'game'); cols = opt('-c', max(9, n), int); out = av[0]
        if '/' not in out and '\\' not in out: out = OUT+'/'+out
        LV.OPT['mount'] = mt; print(LV.sheet([cached(x) for x in expand(av[1:])], out, look_of(proxy, sh), views=v, n=n, size=z, frames=f, half=h, cy=cy, follow=bool(fo), cols=cols))
