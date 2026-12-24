"""Batched whole-body solve (same rig maths as animkit.Act.solve, all frames at once) + a few extra channels."""
from anim_loco_fast import *
from anim_loco_fast import _dot
import animkit as AK, functools
from scipy.ndimage import maximum_filter1d
rx = lambda a: R.from_rotvec(np.outer(np.radians(a), [1., 0, 0])).as_matrix()
ry = lambda a: R.from_rotvec(np.outer(np.radians(a), [0, 1., 0])).as_matrix()
rz = lambda a: R.from_rotvec(np.outer(np.radians(a), [0, 0, 1.])).as_matrix()
yprM = lambda e: ry(e[:, 0])@rx(e[:, 1])@rz(e[:, 2])
ap = lambda M, v: np.einsum('fij,fj->fi', M, np.broadcast_to(v, (len(M), 3)))
rv_ = lambda M: R.from_matrix(M).as_rotvec()
Rv = lambda v: R.from_rotvec(v).as_matrix()
R0M = {n: r.as_matrix() for n, r in R0.items()}
def smooth(x): return x*x*(3-2*x)
@functools.lru_cache(None)
def finger_pose2(kind, side):
    if isinstance(kind, tuple): a, b_, w = kind; A, B = finger_pose2(a, side), finger_pose2(b_, side); return {n: (RQ(A[n])*R.from_rotvec((RQ(A[n]).inv()*RQ(B[n])).as_rotvec()*w)).as_quat() for n in A}
    return finger_pose(kind, side)
class Act2(Act):
    """extra channels: toeL/toeR = toe bend (deg, + = toes curl up relative to the foot) | kneeL/kneeR = how far the knee pole is pushed outward | elbowL/R work per frame
    a.feet = {'l': (pos (F,3), rot (F,3,3), ball (F,3,3))} gives world ankles directly | a.fing = {'l': [(t, kind), ...]} finger poses in time (kind = name or (a, b, w))
    a.relax = {'l': w} lets a free hand fall into line with its forearm | a.wchest = w(F) or 1.: the weapon track is given in the ribcage frame (relative to spine_03, resting on the shoulder)"""
    CH = Act.CH+('toeL', 'toeR', 'kneeL', 'kneeR')
    def __init__(s, *a, **k): super().__init__(*a, **k); s.feet = {}; s.fing = {}; s.sigma_drop = 3; s.relax = {}; s.wchest = None; s.polefoot = .65; s.polevec = None
    def solve(s, verbose=True):
        F = int(round(s.dur*s.fps))+1; ts = np.arange(F)/s.fps; has = lambda *k: any(x in s.tr for x in k); N = len(SK.names); lp = s.loop
        ev = lambda k, d: np.asarray(s.tr[k].eval(ts, lp), float).reshape(F, -1) if k in s.tr else np.tile(np.atleast_1d(np.asarray(d, float)), (F, 1))
        evq = lambda k: s.tr[k].eval(ts, lp).as_matrix()
        b = s.base
        if b is not None:
            b = common(b); bi = np.clip(np.round(ts/max(ts[-1], 1e-6)*(b.frames-1)).astype(int) if abs(b.length-s.dur) > 2/s.fps else np.arange(F), 0, b.frames-1); BP, BM = fkb(b); BP, BM = BP[bi], BM[bi]
        root = ev('root', (0, 0, 0)); Ry = ry(root[:, 2]); Rp = np.stack([root[:, 0], np.zeros(F), root[:, 1]], 1)
        if b is not None and 'root' not in s.tr and 'root' in b.pos: Rp = BP[:, 0].copy(); Ry = BM[:, 0]@R0M['root'].T
        RyT = Ry.transpose(0, 2, 1); X = np.zeros((F, N, 3)); G = np.zeros((F, N, 3, 3)); done = np.zeros(N, bool)
        def put(n, g): G[:, IX[n]] = g; done[IX[n]] = True
        bd = lambda n: RyT@BM[:, IX[n]]@R0M[n].T
        PD = yprM(ev('pelvis_rot', (0, 0, 0))) if has('pelvis_rot') or b is None else bd('pelvis')
        pp = REST['pelvis']+ev('pelvis', (0, 0, 0)) if has('pelvis') or b is None else ap(RyT, BP[:, IX['pelvis']]-Rp)
        X[:, 0] = Rp; put('root', Ry@R0M['root']); X[:, IX['pelvis']] = Rp+ap(Ry, pp); put('pelvis', Ry@PD@R0M['pelvis'])
        if has('chest') or b is None: cv = rv_(yprM(ev('chest', (0, 0, 0)))); D = [PD@Rv(cv*k) for k in (.28, .62, 1.)]
        else: D = [bd(n) for n in ('spine_01', 'spine_02', 'spine_03')]
        CD = D[2]
        if has('head') or b is None: hv = rv_(yprM(ev('head', (0, 0, 0)))); hD = [CD@Rv(hv*.4), CD@Rv(hv)]
        else: hD = [bd('neck_01'), bd('Head')]
        par, pd = 'pelvis', PD
        for n, d in zip(('spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head'), D+hD): X[:, IX[n]] = X[:, IX[par]]+ap(Ry@pd, REST[n]-REST[par]); put(n, Ry@d@R0M[n]); par, pd = n, d
        rep = {}; arm = {}; W = None; chest = Ry@CD; chestR = [R.from_matrix(c) for c in chest]
        if has('sq'): sp = ev('sp', (0, 0, 0)); WQ = Ry@evq('sq'); WP = Rp+ap(Ry, sp)
        if has('sq') and s.wchest is not None:
            wc = np.broadcast_to(np.asarray(s.wchest, float), (F,)); cq = chest@evq('cq'); cp = X[:, IX['spine_03']]+ap(chest, ev('cp', (0, 0, 0))); WP = WP*(1-wc)[:, None]+cp*wc[:, None]; WQ = WQ@Rv(rv_(WQ.transpose(0, 2, 1)@cq)*wc[:, None])
        if has('sq'): W = (WP, WQ); WR = [R.from_matrix(q) for q in WQ]
        gw = np.interp(ts, [a for a, _ in sorted(s.lh)], [c for _, c in sorted(s.lh)]) if s.lh else np.zeros(F); gw = smooth(gw)
        for t, k in (('r', 'rp'), ('l', 'lp')):
            sg = 1 if t == 'l' else -1
            if t == 'r' and W is not None: mode = 'grip'
            elif t == 'l' and W is not None and s.lh and gw.min() > .999: mode = 'grip'
            elif has(k): mode = 'mix' if (t == 'l' and W is not None and gw.max() > 0) else 'free'
            elif b is not None: mode = 'base'
            else: mode = 'rest'
            oy = 0 if t == 'r' else s.oy; H_ = IX[f'hand_{t}']
            if mode in ('mix', 'free'): fp = Rp+ap(Ry, ev(k, (0, 0, 0))); fq = Ry@evq(k[0]+'q')
            elif mode == 'base': fp, fq = BP[:, H_], BM[:, H_]
            elif mode == 'rest': z = R.from_euler('z', -68*sg, degrees=True); fp = X[:, IX['spine_03']]+ap(chest, z.apply(REST[f'hand_{t}']-REST[f'upperarm_{t}'])+REST[f'upperarm_{t}']-REST['spine_03']); fq = chest@z.as_matrix()@R0M[f'hand_{t}']
            tgt = WP+WQ[:, :, 1]*oy if mode == 'grip' else fp
            if mode == 'mix': tgt = tgt*(1-gw)[:, None]+(WP+WQ[:, :, 1]*oy)*gw[:, None]
            cl = ev('clavL' if t == 'l' else 'clavR', (0, 0)); cn = f'clavicle_{t}'; c0 = X[:, IX['spine_03']]+ap(chest, REST[cn]-REST['spine_03']); v = np.einsum('fji,fj->fi', chest, tgt-c0); n = np.linalg.norm(v, axis=1)
            el = np.degrees(np.arcsin(np.clip(v[:, 1]/n, -1, 1))); az = np.degrees(np.arctan2(v[:, 2], np.abs(v[:, 0])+.12)); rch = np.clip((n-.45)/.25, 0, 1); lift = np.clip(el*.24+4, -4, 26)+cl[:, 1]; pro = np.clip(az*.2*rch, -10, 20)+cl[:, 0]
            crv = gf(rv_(rz(lift*sg)@ry(-pro*sg)), 3, axis=0, mode='wrap' if lp else 'nearest'); d = chest@Rv(crv); X[:, IX[cn]] = c0; put(cn, d@R0M[cn]); sh = c0+ap(d, REST[f'upperarm_{t}']-REST[cn]); X[:, IX[f'upperarm_{t}']] = sh
            eb = ev('elbowL' if t == 'l' else 'elbowR', (0,))[:, 0]
            if mode == 'grip': rs = solve_arm(sh, chestR, WR, WP, t, oy, True, eb)
            elif mode == 'mix':
                rg = solve_arm(sh, chestR, WR, WP, t, oy, True, eb); hp = np.stack([r[1] for r in rg])*gw[:, None]+fp*(1-gw)[:, None]; gq = np.stack([r[2].as_matrix() for r in rg]); hq = fq@Rv(rv_(fq.transpose(0, 2, 1)@gq)*gw[:, None]); rs = solve_arm(sh, chestR, None, None, t, 0, False, eb, (hp, [R.from_matrix(q) for q in hq]))
            else: rs = solve_arm(sh, chestR, None, None, t, 0, False, eb, (fp, [R.from_matrix(q) for q in fq]))
            if t in s.relax and mode != 'grip':
                wr = np.broadcast_to(np.asarray(s.relax[t], float), (F,))*(1-(gw if mode == 'mix' else 0)); hq = np.stack([r[2].as_matrix() for r in rs]); hp = np.stack([r[1] for r in rs]); M = np.stack([r[4].as_matrix() for r in rs])@Rv(np.outer(-np.radians([r[5][2] for r in rs])*.5, [0, 1., 0])); hq = hq@Rv(rv_(hq.transpose(0, 2, 1)@M)*wr[:, None]); rs = solve_arm(sh, chestR, None, None, t, 0, False, eb, (hp, [R.from_matrix(q) for q in hq]))
            X[:, IX[f'lowerarm_{t}']] = np.stack([r[0] for r in rs]); X[:, H_] = np.stack([r[1] for r in rs])
            for n_, j in ((f'hand_{t}', 2), (f'upperarm_{t}', 3), (f'lowerarm_{t}', 4)): put(n_, np.stack([r[j].as_matrix() for r in rs]))
            I = np.array([r[5] for r in rs]); arm[t] = I; rep[f'wrist_{t}'] = dict(flex=round(float(np.abs(I[:, 0]).max()), 1), dev=round(float(np.abs(I[:, 1]).max()), 1), twist=round(float(np.abs(I[:, 2]).max()), 1), overreach_cm=round(float(I[:, 3].max()*100), 1), worst_t=round(float(ts[np.argmax(np.abs(I[:, 0])/70+np.abs(I[:, 1])/32+np.maximum(0, I[:, 3])*10)]), 2))
            if t == 'r' and W is not None: i = IX['weapon_r']; X[:, i] = X[:, H_]+ap(G[:, H_], SK.t[i]); put('weapon_r', WQ)
        # legs
        l1 = np.linalg.norm(REST['calf_l']-REST['thigh_l']); l2 = np.linalg.norm(REST['foot_l']-REST['calf_l']); ank = {}; drop = np.zeros(F); hip = {}
        for t, k in (('l', 'footL'), ('r', 'footR')):
            fn, bn = f'foot_{t}', f'ball_{t}'; rb = REST[bn]-REST[fn]
            if t in s.feet: pos, rot, bal = s.feet[t]
            elif has(k) or b is None:
                v = ev(k, (REST[fn][0], REST[fn][2], 0, 0, 0)); Y = ry(v[:, 2]); q = Y@rx(v[:, 4]); a0 = np.stack([v[:, 0], np.full(F, REST[fn][1]), v[:, 1]], 1); piv = np.where(v[:, 4:5] > 0, rb, np.array([0, -REST[fn][1], -.05]))
                pos = a0+ap(Y, piv)-ap(q, piv)+v[:, 3:4]*np.array([0, 1., 0]); rot = q; bal = np.where((v[:, 4] > 0)[:, None, None], Y, q)
            else: pos, rot, bal = BP[:, IX[fn]], BM[:, IX[fn]]@R0M[fn].T, BM[:, IX[bn]]@R0M[bn].T
            if has('toe'+k[-1]): bal = rot@rx(-ev('toe'+k[-1], 0)[:, 0])
            ank[t] = (pos, rot, bal); hip[t] = ap(Ry@PD, REST[f'thigh_{t}']-REST['pelvis']); th = X[:, IX['pelvis']]+hip[t]; v = pos-th; hz = np.hypot(v[:, 0], v[:, 2]); drop = np.maximum(drop, -v[:, 1]-np.sqrt(np.maximum(((l1+l2)*.992)**2-hz**2, .01)))
        rep['pelvis_drop_cm'] = round(float(drop.max()*100), 1)
        if drop.max() > 0:
            md = 'wrap' if lp else 'nearest'; sd = s.sigma_drop; dd = gf(maximum_filter1d(np.maximum(drop, 0), 2*sd+1, mode=md), sd, mode=md)
            for n in SK.names:
                if done[IX[n]] and n != 'root': X[:, IX[n], 1] -= dd
        kf = {}
        for t in 'lr':
            pos, rot, bal = ank[t]; th = X[:, IX['pelvis']]+hip[t]; fw = rot[:, :, 2]*[1, .2, 1]; pf = (Ry@PD)[:, :, 2]*[1, .2, 1]; kb = ev('knee'+t.upper(), 0)[:, :1]
            kw = np.broadcast_to(np.asarray(s.polefoot, float), (F,))[:, None]; pole = unit(unit(fw)*kw+unit(pf)*(1-kw)+ap(Ry, [(.12 if t == 'l' else -.12), 0, 0])+Ry[:, :, 0]*kb*(1 if t == 'l' else -1)+(0 if s.polevec is None else np.broadcast_to(np.asarray(s.polevec, float), (F, 3)))); d = pos-th; L = np.clip(np.linalg.norm(d, axis=1), abs(l1-l2)+1e-4, (l1+l2)*.9995); u = unit(d); ca = np.clip((l1*l1+L*L-l2*l2)/(2*l1*L), -1, 1); h = unit(pole-u*_dot(pole, u)[:, None])
            kn = th+u*(l1*ca)[:, None]+h*(l1*np.sqrt(1-ca*ca))[:, None]; an = th+u*L[:, None]; du, df = unit(kn-th), unit(an-kn); x = np.cross(du, df); n = np.linalg.norm(x, axis=1, keepdims=True); xp = unit(np.cross(pole, du)); w = np.minimum(1, n/.1); x = x/np.maximum(n, 1e-9); x = unit(x*w+np.where((xp*x).sum(1, keepdims=True) >= 0, xp, -xp)*(1-w))
            X[:, IX[f'thigh_{t}']] = th; X[:, IX[f'calf_{t}']] = kn; X[:, IX[f'foot_{t}']] = an; put(f'thigh_{t}', np.stack([x, du, np.cross(x, du)], -1)); put(f'calf_{t}', np.stack([x, df, np.cross(x, df)], -1)); put(f'foot_{t}', rot@R0M[f'foot_{t}']); put(f'ball_{t}', bal@R0M[f'ball_{t}'])
            kf[t] = np.degrees(np.arccos(np.clip(_dot(du, df), -1, 1)))
        rot = np.repeat(SK.r[None], F, 0)
        for i, p in enumerate(SK.parent):
            if not done[i]: continue
            if p < 0: rot[:, i] = R.from_matrix(G[:, i]).as_quat()
            elif done[p]: rot[:, i] = R.from_matrix(G[:, p].transpose(0, 2, 1)@G[:, i]).as_quat()
        if b is not None:
            for n in SK.names:
                if any(n.startswith(x) for x in FINGERS): rot[:, IX[n]] = b.rot[bi][:, IX[n]]
        for t in 'lr':
            fk_ = s.fing.get(t)
            if fk_ is None:
                if t == 'r' and W is not None: seg = [('grip', 'grip', np.zeros(F), np.ones(F, bool))]
                elif t == 'l' and W is not None and gw.max() > 0: seg = [('relax', 'grip', gw, np.ones(F, bool))]
                elif b is None: seg = [('relax', 'relax', np.zeros(F), np.ones(F, bool))]
                else: continue
            else:
                m1 = max(1, len(fk_)-1); u_ = np.interp(ts, [a for a, _ in fk_], np.arange(len(fk_))); g_ = np.minimum(u_.astype(int), m1-1); seg = [(fk_[j][1], fk_[min(j+1, len(fk_)-1)][1], smooth(np.clip(u_-j, 0, 1)), g_ == j) for j in range(m1)]
            for ka, kb_, w, m in seg:
                A_, B_ = finger_pose2(ka, t), finger_pose2(kb_, t)
                for n in A_: qa_ = RQ(A_[n]); rot[m, IX[n]] = (qa_*R.from_rotvec((qa_.inv()*RQ(B_[n])).as_rotvec()[None]*w[m, None])).as_quat()
        pos = {'root': Rp.copy(), 'pelvis': np.einsum('fji,fj->fi', G[:, 0], X[:, IX['pelvis']]-X[:, 0])}
        c = Clip(s.name, SK, continuous(rot), pos, s.fps, s.loop, s.events); c.knee = kf; c.arm = arm; rep['knee'] = [int(min(kf['l'].min(), kf['r'].min())), int(max(kf['l'].max(), kf['r'].max()))]; c.report = {**rep, **qa(c)}
        if verbose: print(s.name, json.dumps(c.report))
        return c
