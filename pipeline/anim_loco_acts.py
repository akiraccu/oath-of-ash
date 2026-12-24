"""Generic one-shots. Every clip starts and ends on the longsword idle's first pose unless the action says otherwise."""
from anim_loco_steps import *
from scipy.ndimage import gaussian_filter1d as gf
ACTS = {}; CTX = {}
def act(name, **ev):
    def deco(fn): ACTS[name] = (fn, ev); return fn
    return deco
def idle0(s='ls'):
    P = CTX['STANCE'][s]; t = CTX['idle_tracks'](P['F'], P); return {k: v[0] for k, v in t.items()}
def idle_clip(s='ls'): return static(CTX['cached'](f'{s}_idle'))
def turn(q, e): return R.from_matrix(yprM(np.atleast_2d(np.asarray(e, float))))[0]*q
class Shot(Act2):
    """keys are DELTAS on the idle pose: d(t, pelvis=(dx,dy,dz), pelvis_rot=(..), chest=(..), head=(..), sp=(dx,dy,dz), se=(yaw,pitch,roll) of the blade, lp=, le= for the shield hand). root=z or (x,z)"""
    def __init__(s, name, dur, s0='ls', **k): super().__init__(name, dur, offhand_y=CTX['OFFH'][s0], **k); s.I = idle0(s0); s.F = int(round(dur*60))+1; s.ts = np.arange(s.F)/60; s.lh = [(0, 0. if s0 == 'ls' else 1.)]; s.fing = {'l': [(0, 'fist')]} if s0 == 'ls' else {}
    def d(s, t, stop=False, **c):
        I = s.I
        for ch in ('pelvis', 'pelvis_rot', 'chest', 'head', 'clavL', 'clavR', 'elbowL', 'elbowR'):
            if ch in c or c.get('all'): s.tr.setdefault(ch, Track()).add(t, np.atleast_1d(I.get(ch, np.zeros(1 if 'elbow' in ch else 2)))+np.atleast_1d(np.asarray(c.get(ch, 0.), float)), stop)
        for ch, ro, e in (('sp', 'sq', 'se'), ('lp', 'lq', 'le')):
            if (ch in c or e in c or c.get('all')) and ch in I: s.tr.setdefault(ch, Track()).add(t, I[ch]+np.asarray(c.get(ch, (0, 0, 0)), float), stop); s.tr.setdefault(ro, Track(True)).add(t, turn(I[ro], c.get(e, (0, 0, 0))), stop)
        return s
    def solve(s, verbose=False):
        if s.I and 'lp' in s.tr and 'l' not in s.relax and max(b for _, b in s.lh) == 0: s.relax = {'l': .55*ease(s.ts, 0, .08)*(1-ease(s.ts, s.dur-min(.3, s.dur*.4), s.dur-.02))}
        return super().solve(verbose)
    def sword(s, t, pos, dir, edge, stop=False): s.key(t, stop, sword=dict(pos=pos, dir=dir, edge=edge)); return s
    def left(s, t, h, stop=False): s.tr.setdefault('lp', Track()).add(t, h['pos'], stop); s.tr.setdefault('lq', Track(True)).add(t, h['rot'], stop); return s
    def root_track(s, z, x=None, yaw=None): s.tr['root'] = DT(np.stack([np.zeros(s.F) if x is None else track(s.ts, x)[:, 0], track(s.ts, z)[:, 0], np.zeros(s.F) if yaw is None else track(s.ts, yaw)[:, 0]], 1)); return s
    def feet0(s, z=0., x=0.): l, r = s.I['footL'], s.I['footR']; return (l[0]+x, l[1]+z, l[2]), (r[0]+x, r[1]+z, r[2])
def lh(pos, fingers, palm): y = unit(fingers); x = np.asarray(palm, float); x = unit(x-y*(x@y)); return dict(pos=np.asarray(pos, float), rot=R.from_matrix(np.stack([x, y, np.cross(x, y)], 1)))

# ---------- evasion ----------
RB1, RB2, RB3 = ((-.90, -.10, .35), (.35, -.5, .7)), ((-.985, .02, .08), (.05, -.6, .8)), -5.   # blade in the ribcage frame during the dive / on the back; elbow swivel
@act('roll', iframes=[.05, .42], cancel=.66, fx=[dict(t=.24, id='dust')])
def roll():
    T = .90; F = 55; ts = np.arange(F)/60; u = common(ual()['Roll_RM']); src = track(ts, [(0, 0), (.08, 5), (.20, 23.5), (.50, 47.5), (.60, 53.5), (.72, 58), (.9, 62)])[:, 0]/60; b = rebase(u, src); I = idle_clip()
    z = track(ts, [(0, 0), (.08, .22), (.20, 1.18), (.50, 3.02), (.60, 3.42), (.74, 3.86), (.90, 4.20)])[:, 0]; z = gf(z, 1.5, mode='nearest'); z -= z[0]; z *= 4.2/z[-1]
    b = set_root(b, None, z); pp = b.pos['pelvis'].copy(); w = ease(ts, .02, .16)*(1-ease(ts, .46, .60)); off = track(ts, [(0, -pp[0, 1]), (.10, .03), (.20, .10), (.36, .06), (.50, -.08), (.62, -.05), (.9, 0)])[:, 0]; pp[:, 1] = -off
    ya = track(ts, [(0, .70), (.08, .69), (.14, .70), (.20, .72), (.27, .68), (.31, .60)])[:, 0]; k = ease(ts, .22, .32); pp[:, 2] = ya*(1-k)+pp[:, 2]*k; pp[:, 0] *= .6; b.pos['pelvis'] = pp
    # knees stay gathered during the dive: a low armoured roll, not a swan dive
    g = ease(ts, .045, .135)*(1-ease(ts, .23, .36))
    for t, hp, kn in (('l', -78, 100), ('r', -52, 88)): b = add_rot(b, f'thigh_{t}', (0, hp, 0), g); b = add_rot(b, f'calf_{t}', (0, kn, 0), g)
    g = ease(ts, .27, .36)*(1-ease(ts, .43, .52))   # and stay gathered while he is on his back: heels to the seat, no sitting L
    for t, hp, kn in (('l', -14, 52), ('r', -2, 30)): b = add_rot(b, f'thigh_{t}', (0, hp, 0), g); b = add_rot(b, f'calf_{t}', (0, kn, 0), g)
    b = add_rot(b, 'pelvis', (0, 20, 0), ease(ts, .05, .14)*(1-ease(ts, .18, .32))); b = add_rot(b, 'spine_02', (0, 14, 0), ease(ts, .10, .20)*(1-ease(ts, .42, .56))); b = add_rot(b, 'neck_01', (0, 16, 0), ease(ts, .10, .2)*(1-ease(ts, .40, .52)))
    b = blend_to(b, I, 1-ease(ts, 0, .085)); b = blend_to(b, I, ease(ts, .60, .90))
    # the back really rolls on the floor
    P, M = fkb(b); low = np.full(F, 9.)
    for bn, o, r in (('Head', (0, .09, .02), .115), ('spine_03', (0, .06, -.05), .125), ('spine_02', (0, 0, -.045), .125), ('spine_01', (0, 0, -.04), .125), ('pelvis', (0, .0, -.035), .125), ('upperarm_l', (0, 0, 0), .085), ('upperarm_r', (0, 0, 0), .085)): low = np.minimum(low, P[:, IX[bn], 1]+np.einsum('fij,j->fi', M[:, IX[bn]]@R0M[bn].T, np.array(o))[:, 1]-r)
    lift = gf(np.maximum(0, -low), 1.2, mode='nearest'); press = np.maximum(0, low)*ease(ts, .25, .30)*(1-ease(ts, .46, .52)); b = move_pelvis(b, np.stack([0*z, lift-gf(press, 2, mode='nearest')*.9, 0*z], 1))
    a = Act2('roll', T, base=b); P, M = fkb(b); ch = M[:, IX['spine_03']]@R0M['spine_03'].T; hr = np.einsum('fji,fj->fi', ch, P[:, IX['hand_r']]-P[:, IX['spine_03']]); i0 = idle0(); F1 = np.ones((F, 1))
    a.tr['sp'] = DT(i0['sp']*F1); a.tr['sq'] = DT(R.concatenate([i0['sq']]*F)); a.wchest = ease(ts, .0, .13)*(1-ease(ts, .52, .80))
    cp = track(ts, [(0, (-.34, -.20, .22)), (.12, (-.36, -.02, .30)), (.24, (-.35, .02, .29)), (.36, (-.35, -.04, .34)), (.44, (-.36, -.10, .30)), (.55, (-.37, -.16, .20)), (.7, (-.37, -.25, .16))]); a.tr['cp'] = DT(cp)
    cq = AK.Track(True); [cq.add(t, frame(d, e)) for t, d, e in ((0, (-.55, -.3, .75), (0, -.9, -.3)), (.13, *RB1), (.26, *RB2), (.42, (-.975, .05, .18), (.05, -.7, .7)), (.58, (-.86, -.12, .48), (.05, -.9, .3)), (.8, (-.4, -.35, .85), (0, -.9, -.4)))]; a.tr['cq'] = DT(cq.eval(ts))
    a.tr['elbowR'] = DT(np.full((F, 1), RB3))
    # feet: free with the roll, then planted for good, two run-out steps
    fb = feet_of(b); il = np.searchsorted(ts, .56); pl = [(float(fb[t][0][il, 0]), z[il]+dz, y) for t, dz, y in (('l', .30, 6), ('r', -.03, -14))]
    st = Steps(T, *pl); l0, r0 = i0['footL'], i0['footR']; st.step('r', .60, .765, (r0[0], 4.2+r0[1], r0[2]), lift=.10, off=40, land=-6, pre=.05, post=.07); st.step('l', .70, .845, (l0[0], 4.2+l0[1], l0[2]), lift=.075, off=42, land=-7, pre=.08, post=.05); fs = st.build()
    a.feet = mixfeet(fb, fs, dict(l=ease(ts, .43, .54), r=ease(ts, .44, .56))); wl = np.clip(1-ts/.12, 0, 1); f0 = Steps(T, tuple(l0[:3]), tuple(r0[:3])); f0.pitch('l', [(0, 0), (.09, 25), (.12, 40)]).pitch('r', [(0, 0), (.06, 30), (.10, 50)]); fs0 = f0.build(); a.feet = mixfeet(fs0, a.feet, dict(l=ease(ts, .045, .145), r=ease(ts, .045, .15)))
    # shield arm: guard clamped in front of the ribs, he rolls behind the shield (keys in the ribcage frame, so it turns with the body)
    C = P[:, IX['spine_03']]; Qc = R.from_matrix(ch); d0 = ch[0].T@(P[0, IX['hand_l']]-C[0]); q0 = Qc[0].inv()*R.from_matrix(M[0, IX['hand_l']]); G = [(.065, (.32, -.07, .30), (-.24, .30, .92), (-.95, -.16, -.20)), (.13, (.325, .0, .30), (-.10, .42, .90), (-.98, -.10, -.06)), (.21, (.31, .03, .31), (-.16, .48, .86), (-.98, -.12, -.10)), (.33, (.31, .04, .32), (-.18, .48, .86), (-.97, -.12, -.12)), (.43, (.44, .07, .29), (.04, .46, .89), (-.96, -.27, .10)), (.49, (.42, .06, .31), (.0, .44, .90), (-.96, -.27, .08)), (.60, (.36, -.03, .33), (-.16, .36, .92), (-.94, -.28, -.05))]
    hd = track(ts, [(0, d0)]+[(t, p) for t, p, _, _ in G]+[(.84, d0), (T, d0)]); qd = AK.Track(True); [qd.add(t, q) for t, q in [(0, q0)]+[(t, lh((0, 0, 0), f, p)['rot']) for t, _, f, p in G]+[(.84, q0), (T, q0)]]
    hp = C+np.einsum('fij,fj->fi', ch, hd); hq = (Qc*qd.eval(ts)).as_matrix(); dn = np.maximum(0, .12-hp[:, 1]); hp[:, 1] += np.maximum(dn, gf(dn, 1.5)); hp[:, 2] -= z; a.tr['lp'] = DT(hp); a.tr['lq'] = DT(R.from_matrix(hq))
    a.feet = clampfeet(a.feet); a.fing = {'l': [(0, 'fist'), (T, 'fist')]}; stance_ends(a, np.maximum(1-ease(ts, 0, .10), ease(ts, .66, .88)))
    a.polefoot = .65*(1-ease(ts, .0, .09)*(1-ease(ts, .58, .74)))   # in the air and on his back the feet say nothing about the knees
    a.polevec = M[:, IX['pelvis'], :, 1]*(1.5*ease(ts, .20, .30)*(1-ease(ts, .56, .70)))[:, None]   # coming up off his back the hips' forward axis lines up with the legs: the knees then follow the hips' up axis
    c = a.solve(False); c.events = dict(steps=[.55, .765, .845]); return c

@act('backstep', iframes=[.03, .25], cancel=.42, fx=[dict(t=.36, id='dust')])
def backstep():
    a = Shot('backstep', .60); a.root_track([(0, 0), (.05, -.02), (.10, -.22), (.32, -1.66), (.42, -2.02), (.60, -2.20)]); L, Rr = a.feet0(-2.2); l0, r0 = a.feet0()
    a.d(0, all=1); a.d(.07, pelvis=(0, -.075, .03), pelvis_rot=(4, 8, 0), chest=(4, 8, 0), head=(-6, -12, 0), sp=(.02, .02, .06), se=(0, -6, 0), lp=(-.02, .03, -.03))
    a.d(.19, pelvis=(0, .045, .045), pelvis_rot=(8, 13, 0), chest=(6, 7, 0), head=(-10, -13, 0), sp=(.05, .12, .24), se=(4, -24, 0), lp=(-.03, .06, .05), le=(0, -8, 0))
    a.d(.36, pelvis=(0, -.075, .0), pelvis_rot=(2, 15, 0), chest=(4, 9, 0), head=(-4, -17, 0), sp=(.02, .02, .14), se=(2, 6, 0), lp=(-.02, .0, .03)); a.d(.45, pelvis=(0, -.068, .015), pelvis_rot=(0, 9, 0), chest=(2, 6, 0), head=(-2, -11, 0), sp=(0, -.03, .05), se=(0, 7, 0), lp=(0, -.03, .01)); a.d(.60, all=1)
    st = Steps(.60, l0, r0); rz_ = a.tr['root'].v[:, 1]; st.step('r', .075, .345, Rr, lift=.13, off=30, land=26, pre=.07, post=.09, rel=rz_); st.step('l', .10, .415, L, lift=.13, off=48, land=20, pre=.09, post=.09, rel=rz_); a.feet = st.build(); c = a.solve(False); c.events = dict(steps=st.contacts()); return c

@act('fall')
def fall():
    """treading air: the legs run on slowly, hips and ribs counter-turn, both arms circle for balance (sword arm and shield half a beat apart)"""
    F = 60; ph = np.arange(F)/F; i = idle0(); s = lambda a, l=0., k=1: a*np.sin(PI2*k*(ph-l)); o = lambda *c: np.stack([np.broadcast_to(np.asarray(x, float), (F,)) for x in c], 1)
    tr = dict(pelvis=o(s(.010), -.03+s(.012, .2, 2), -.02+s(.012, .1)), pelvis_rot=o(-14+s(6, .05), 6+s(2.5, .1, 2), s(3, .3)), chest=o(-6-s(8, .10), 14+s(3, .2, 2), -s(4, .32)), head=o(16+s(3, .2), 8+s(2, .4, 2), s(2, .3)),
        footL=o(.15+s(.015, .2), .25+s(.13), 8, .33+s(.065, .25), 24+s(15, .12)), footR=o(-.17-s(.015, .2), -.24-s(.14), -22, .20-s(.065, .25), 42-s(16, .12)),
        sp=np.array([-.60, 1.22, .03])+o(s(.045, .05), s(.075, .30), s(.060, .05)), sq=R.concatenate([turn(frame((-.62, .42, .66), (-.2, -.9, .3)), (y, x, 0)) for x, y in zip(s(10, .22), s(6, .0))]), lp=np.array([.50, 1.34, .16])+o(s(.045, .55), s(.070, .80), s(.050, .55)), lq=R.concatenate([turn(lh((0, 0, 0), (.62, .42, .66), (-.4, -.75, .55))['rot'], (y, x, 0)) for x, y in zip(s(9, .72), s(6, .5))]))
    c = CTX['solve_loop']('fall', F, tr, lh=0., offhand_y=-.1, pad=30, fing={'l': [(0, 'fist')]}); return c
def fall_keys(a, t):
    i = a.I; a.tr.setdefault('pelvis', Track()).add(t, np.array([0, -.03, -.02])); a.tr.setdefault('pelvis_rot', Track()).add(t, np.array([-14., 6, 0])); a.tr.setdefault('chest', Track()).add(t, np.array([-6., 14, 0])); a.tr.setdefault('head', Track()).add(t, np.array([16., 6, 0])); a.sword(t, (-.60, 1.22, .03), (-.62, .42, .66), (-.2, -.9, .3)); a.left(t, lh((.50, 1.34, .16), (.62, .42, .66), (-.4, -.75, .55)))
@act('land', cancel=.38, fx=[dict(t=.03, id='dust')])
def land():
    a = Shot('land', .80); fall_keys(a, 0); a.d(.10, pelvis=(0, -.27, -.03), pelvis_rot=(4, 20, 0), chest=(2, 20, 0), head=(-8, -18, 0), sp=(-.06, -.08, .08), se=(0, 2, 0), lp=(.10, -.10, .02), le=(10, 6, 0)); a.d(.20, pelvis=(0, -.30, -.02), pelvis_rot=(4, 24, 0), chest=(2, 22, 0), head=(-8, -26, 0), sp=(-.05, -.15, .08), se=(0, 10, 0), lp=(.06, -.17, .02), le=(8, 10, 0))
    a.d(.50, pelvis=(0, -.10, .01), pelvis_rot=(2, 10, 0), chest=(0, 8, 0), head=(-2, -12, 0), sp=(-.02, -.03, .04), se=(0, 4, 0), lp=(.02, -.05, .0)); a.d(.80, all=1); l, r = a.feet0(); st = Steps(.80, l, r); st.pitch('l', [(0, 22), (.05, 0)]).pitch('r', [(0, 38), (.07, 6), (.16, 22), (.42, 10), (.62, 0)])
    f = st.build(); g = np.maximum(0, 1-a.ts/.034)
    for t, h in (('l', .20), ('r', .12)): f[t] = (f[t][0]+np.outer(g, [0, h, 0]),)+f[t][1:]
    a.feet = f; c = a.solve(False); c.events = dict(steps=[.03]); return c

# ---------- being hit ----------
@act('hit_f', cancel=.30)
def hit_f():
    a = Shot('hit_f', .45); a.root_track([(0, 0), (.04, -.02), (.16, -.15), (.30, -.21), (.45, -.22)]); L, Rr = a.feet0(-.22); l0, r0 = a.feet0(); a.d(0, all=1)
    a.d(.04, pelvis=(0, -.025, -.06), pelvis_rot=(-7, -8, 0), chest=(-12, -25, 5), head=(6, 22, 0), sp=(-.03, .08, -.065), se=(-6, -14, 0), lp=(.04, .03, .0)); a.d(.095, pelvis=(0, -.055, -.065), pelvis_rot=(-12, -9, 0), chest=(-17, -31, 7), head=(8, -14, 4), sp=(-.10, .15, -.12), se=(-14, -24, 0), lp=(.12, .06, -.03), le=(18, 0, 8))
    a.d(.20, pelvis=(0, -.075, -.0), pelvis_rot=(-6, 3, 0), chest=(-5, -3, 3), head=(4, -6, 1), sp=(-.05, .045, -.015), se=(-8, 2, 0), lp=(.07, -.02, -.02), le=(10, 4, 4)); a.d(.30, pelvis=(0, -.045, .02), pelvis_rot=(-2, 5, 0), chest=(0, 6, 0), head=(1, -5, 0), sp=(-.01, -.03, .03), se=(-1, 6, 0), lp=(.01, -.03, .01)); a.d(.45, all=1)
    st = Steps(.45, l0, r0); st.step('r', .045, .19, Rr, lift=.06, off=16, land=14, pre=.04, post=.07); st.step('l', .20, .36, L, lift=.045, off=-6, land=12, pre=.08, post=.07); a.feet = st.build(); c = a.solve(False); c.events = dict(steps=st.contacts()); return c
@act('hit_b', cancel=.30)
def hit_b():
    a = Shot('hit_b', .45); a.root_track([(0, 0), (.04, .03), (.16, .18), (.30, .25), (.45, .26)]); L, Rr = a.feet0(.26); l0, r0 = a.feet0(); a.d(0, all=1)
    a.d(.045, pelvis=(0, -.01, .06), pelvis_rot=(5, -4, 0), chest=(6, -14, -2), head=(-3, -16, 0), sp=(-.03, .03, -.05), se=(-5, -6, 0), lp=(.05, .02, -.05)); a.d(.10, pelvis=(0, -.05, .05), pelvis_rot=(8, 7, 0), chest=(10, 4, -4), head=(-4, -20, -2), sp=(-.09, .07, -.06), se=(-16, -12, 0), lp=(.13, .05, -.08), le=(16, 0, 6))
    a.d(.20, pelvis=(0, -.09, -.01), pelvis_rot=(5, 16, 0), chest=(6, 18, -2), head=(-3, 2, 0), sp=(-.04, -.05, .05), se=(-6, 8, 0), lp=(.06, -.06, .02), le=(8, 6, 3)); a.d(.31, pelvis=(0, -.05, -.01), pelvis_rot=(2, 7, 0), chest=(2, 8, 0), head=(-1, -8, 0), sp=(-.01, -.03, .03), se=(0, 5, 0), lp=(.02, -.03, .01)); a.d(.45, all=1)
    st = Steps(.45, l0, r0); st.step('l', .045, .19, L, lift=.06, off=22, land=-9, pre=.04, post=.06); st.step('r', .20, .37, Rr, lift=.05, off=34, land=-4, pre=.09, post=.06); a.feet = st.build(); c = a.solve(False); c.events = dict(steps=st.contacts()); return c
def hit_side(name, sg):
    """sg = +1: struck on his left, thrown to his right"""
    a = Shot(name, .45); d = -.18*sg; F = [(0, 0), (.04, .1*d), (.16, .7*d), (.30, d), (.45, d)]; a.root_track([(0, 0), (.45, -.04)], x=F); L, Rr = a.feet0(-.04, d); l0, r0 = a.feet0(); a.d(0, all=1)
    a.d(.04, pelvis=(-.055*sg, -.025, 0), pelvis_rot=(-8*sg, 0, 6*sg), chest=(-17*sg, 3, 18*sg), head=(9*sg, 0, -19*sg), sp=(-.025, .035, .02) if sg > 0 else (.02, .055, .035), se=(-4*sg, -5, 0), lp=(.0, .03, .0) if sg > 0 else (-.03, .02, .02)); a.d(.10, pelvis=(-.06*sg, -.06, -.01), pelvis_rot=(-14*sg, 3, 8*sg), chest=(-25*sg, 7, 25*sg), head=(4*sg, 5, 17*sg), sp=(-.07, .08, .05) if sg > 0 else (-.02, .115, .045), se=(-18*sg, -14, 0), lp=(.09, .06, -.02) if sg > 0 else (.15, -.05, .05), le=(-12*sg, 0, 8))
    a.d(.20, pelvis=(0, -.08, 0), pelvis_rot=(-6*sg, 7, 1*sg), chest=(-9*sg, 9, 4*sg), head=(6*sg, -5, 2*sg), sp=(-.04, -.01, .03), se=(-7*sg, 4, 0), lp=(.04, -.03, .0) if sg > 0 else (.08, -.06, .03), le=(-5*sg, 3, 3)); a.d(.31, pelvis=(0, -.045, .01), pelvis_rot=(-1*sg, 4, 0), chest=(0, 6, -2*sg), head=(1*sg, -6, 0), sp=(-.01, -.03, .02), se=(0, 5, 0), lp=(.01, -.03, .01)); a.d(.45, all=1)
    st = Steps(.45, l0, r0); A, B = (('r', Rr), ('l', L)) if sg > 0 else (('l', L), ('r', Rr)); st.step(A[0], .045, .19, A[1], lift=.06, off=12, land=6, pre=.04, post=.07); st.step(B[0], .20, .36, B[1], lift=.05, off=20, land=6, pre=.08, post=.07); a.feet = st.build(); c = a.solve(False); c.events = dict(steps=st.contacts()); return c
act('hit_l', cancel=.30)(lambda: hit_side('hit_l', 1)); act('hit_r', cancel=.30)(lambda: hit_side('hit_r', -1))

@act('stagger', cancel=.85)
def stagger():
    a = Shot('stagger', 1.0); a.root_track([(0, 0), (.05, -.04), (.22, -.36), (.45, -.64), (.62, -.72), (1.0, -.74)]); L, Rr = a.feet0(-.74); l0, r0 = a.feet0(); a.d(0, all=1)
    a.d(.05, pelvis=(0, -.02, -.05), pelvis_rot=(-6, -8, 0), chest=(-10, -20, 4), head=(5, 15, 0), sp=(-.015, .075, -.035), se=(-6, -12, 0), lp=(.06, .03, .0))
    a.d(.14, pelvis=(.0, -.058, -.08), pelvis_rot=(-12, -13, -3), chest=(-18, -27, 8), head=(8, -14, 5), sp=(-.145, .235, -.13), se=(-38, -46, 0), lp=(.24, .14, -.10), le=(34, 0, 14))
    a.d(.30, pelvis=(.02, -.122, -.045), pelvis_rot=(-16, -4, 3), chest=(-14, -14, -6), head=(10, -6, -6), sp=(-.20, .18, -.12), se=(-44, -30, 0), lp=(.26, .10, -.06), le=(32, 0, 10))
    a.d(.48, pelvis=(-.01, -.17, .0), pelvis_rot=(-8, 12, -1), chest=(-6, 14, -3), head=(4, 6, -3), sp=(-.13, -.04, .07), se=(-24, 2, 0), lp=(.15, -.10, -.02), le=(18, 6, 4)); a.d(.64, pelvis=(0, -.15, .02), pelvis_rot=(-3, 14, 0), chest=(-2, 18, 0), head=(2, -8, 0), sp=(-.05, -.08, .06), se=(-8, 9, 0), lp=(.06, -.12, .0), le=(6, 6, 0))
    a.d(1.0, all=1); st = Steps(1.0, l0, r0); st.step('r', .05, .215, (-.17, -.58, -36), lift=.08, off=14, land=20, pre=.05, post=.09); st.step('l', .21, .40, (.15, -.44, 12), lift=.07, off=-10, land=16, pre=.09, post=.09); st.step('r', .41, .56, Rr, lift=.06, off=18, land=14, pre=.10, post=.09); st.step('l', .60, .77, L, lift=.05, off=8, land=6, pre=.09, post=.08); a.feet = st.build()
    c = a.solve(False); c.events = dict(steps=st.contacts()); return c

# ---------- going down, getting up ----------
def armed(name, b, R_, L_, w_idle=None, ymin=.10, smooth_g=1.5):
    """put weapon + shield arm on a pro full-body clip.
    R_ = [(t, d, blade dir, edge)]: d = grip relative to the clip's right shoulder (actor axes), None = where the pro's fist is, ('w', (x,y,z)) = a point of the ground the fist leans on (does not move with the body).
    L_ = [(t, d, fingers, palm)] for the left hand, same three kinds. w_idle = weight(F) of the stance idle's weapon and shield pose. ymin: a gauntlet is 10 cm thick from the hilt to its back"""
    F = b.frames; ts = np.arange(F)/60; a = Act2(name, (F-1)/60, base=b); P, M = fkb(b); rt = b.pos.get('root', np.zeros((F, 3)))*[1, 0, 1]; i = idle0(); w = (np.zeros(F) if w_idle is None else np.asarray(w_idle, float))[:, None]
    sh = {t: gf(P[:, IX[f'upperarm_{t}']]-rt, 1.5, axis=0, mode='nearest') for t in 'lr'}
    def over(keys, base, t):
        """-> positions blended between the three kinds of keys, weight of the keyed kinds"""
        kd = lambda k: 0 if k[1] is None else (2 if isinstance(k[1][0], str) else 1); o = 0.
        for q in (0, 1, 2):
            K = [k for k in keys if kd(k) == q]
            if not K: continue
            wq = track(ts, [(k[0], float(kd(k) == q)) for k in keys])[:, :1]; o = o+wq*(base if q == 0 else (sh[t]+track(ts, [(k[0], k[1]) for k in K]) if q == 1 else track(ts, [(k[0], k[1][1]) for k in K])))
        return o, 1-(track(ts, [(k[0], float(kd(k) == 0)) for k in keys])[:, :1])
    g = gf(grip_of(b)[0], smooth_g, axis=0, mode='nearest')-rt; g, _ = over(R_, g, 'r'); Q = AK.Track(True); [Q.add(k[0], frame(k[2], k[3])) for k in R_]; q = Q.eval(ts); g[:, 1] = np.maximum(g[:, 1], ymin); g = g*(1-w)+i['sp']*w; iq = R.concatenate([i['sq']]*F); q = q*R.from_rotvec((q.inv()*iq).as_rotvec()*w); a.tr['sp'] = DT(g); a.tr['sq'] = DT(q)
    hp = P[:, IX['hand_l']]-rt; hq = R.from_matrix(M[:, IX['hand_l']]); wl = np.zeros((F, 1))
    if L_: hp, wl = over(L_, hp, 'l'); Q = AK.Track(True); [Q.add(k[0], lh((0, 0, 0), k[2], k[3])['rot'] if not isinstance(k[2], R) else k[2]) for k in L_ if k[1] is not None]; lq = Q.eval(ts); hq = hq*R.from_rotvec((hq.inv()*lq).as_rotvec()*wl)
    hp[:, 1] = np.maximum(hp[:, 1], .085); il = R.concatenate([i['lq']]*F); hp = hp*(1-w)+i['lp']*w; hq = hq*R.from_rotvec((hq.inv()*il).as_rotvec()*w); a.tr['lp'] = DT(hp); a.tr['lq'] = DT(hq); a.relax = {'l': (.6*(1-w)*(1-.5*wl))[:, 0]}
    a.fing = {'l': [(0, 'fist'), ((F-1)/60, 'fist')]}; a.feet = clampfeet(feet_of(b)); stance_ends(a, w[:, 0]); return a, ts
def stance_ends(a, w, pole=.5):
    """shoulder girdle and knee direction of the stance idle where w = 1, so that a clip built on a foreign body still meets it exactly"""
    i = idle0(); w = np.asarray(w, float); a.polefoot = pole*(1-w)+.65*w
    for k in ('clavL', 'clavR'): a.tr[k] = DT(np.outer(w, i.get(k, (0, 0))))
def idle_rel():
    """idle grips relative to the shoulders"""
    P, M = fkb(idle_clip()); i = idle0(); return i['sp']-P[0, IX['upperarm_r']], i['lp']-P[0, IX['upperarm_l']], i['lq']
LIE_R = ((-.35, .012, .47), (-1, -.135, .02), (.02, 0, 1)); LIE_L = ((-.10, .19, .31), (-.86, .14, .36), (-.05, -1, .1))   # on his back: sword arm thrown out palm up, blade flat on the floor; shield across the belly
def lying():
    """last pose of the knockdown = first pose of getup (on his back, sword flat at his right)"""
    return CTX['cached']('knockdown')
@act('knockdown', fx=[dict(t=.40, id='dust_big')])
def knockdown():
    T = 1.20; F = 73; ts = np.arange(F)/60; u = common(ual()['Hit_Knockback_RM']); src = track(ts, [(0, 0), (.06, .035), (.22, .17), (.40, .315), (.55, .44), (.70, .55), (.86, .70), (1.05, .83), (1.2, .833)])[:, 0]; b = rebase(u, src)
    z = -track(ts, [(0, 0), (.06, .12), (.22, .95), (.40, 1.82), (.55, 2.16), (.75, 2.40), (.95, 2.49), (1.2, 2.5)])[:, 0]; z = gf(z, 1.2, mode='nearest'); z -= z[0]; b = set_root(b, None, z*2.5/-z[-1]); L0 = rebase(ual()['LayToIdle'], [0.]); b = blend_to(b, static(L0), ease(ts, .62, 1.10))
    g = ease(ts, 0, .05)*(1-ease(ts, .11, .24)); b = add_rot(b, 'pelvis', (0, -9, 0), g); b = add_rot(b, 'spine_01', (0, -20, 0), g); b = add_rot(b, 'neck_01', (0, -14, 0), g)   # the blow folds him, but plate and a braced belly stop it well short of the pro's right angle
    b = blend_to(b, idle_clip(), 1-ease(ts, 0, .115))
    b = ground(b, 1.2, ease(ts, .36, .42)); P_, I_ = None, idle_rel()
    a, ts = armed('knockdown', b, [(0, None, (-.2, -.46, .86), (0, -.9, -.45)), (.10, None, (-.45, .02, .89), (0, -1, 0)), (.20, (-.26, -.02, .34), (-.70, .48, .52), (0, -.7, .7)), (.32, (-.36, .16, .28), (-.80, .54, .15), (.1, -.3, .95)), (.42, (-.36, .08, .32), (-.94, .16, .10), (.05, -.1, 1)), (.56, (-.35, .02, .44), (-.99, -.06, .04), (.02, 0, 1)), (.72, *LIE_R), (1.2, *LIE_R)],
        [(0, None, None, None), (.14, None, None, None), (.28, (.33, .24, .30), (.10, .42, .90), (-.72, -.68, .18)), (.40, (.30, .28, .33), (-.10, .25, .96), (-.42, -.89, .18)), (.60, (-.02, .23, .38), *LIE_L[1:]), (.72, (-.10, .205, .31), *LIE_L[1:]), (1.2, *LIE_L)], 1-ease(ts, 0, .10))
    c = a.solve(False); c.events = dict(steps=[.40]); return c
def up_from_ground(name, T, tm, R0_, L0_, start, body_=None, left_=None, turn_=((-.475, .165, -.40), (-.74, -.10, .66), (-.10, -.98, .05))):
    """the way a man in plate gets off his back: up onto the right elbow and fist (blade flat on the ground), left heel drawn in, hips off the floor between left foot and fist, right leg swept back underneath, one knee, stand.
    All keys are written in the game clip's time (1.4 s); tm maps that to this clip."""
    F = int(round(T*60))+1; ts = np.arange(F)/60; m = mirror2(ual()['LayToIdle']); i0 = idle0(); l0, r0 = i0['footL'], i0['footR']; P0, M0 = fkb(start); K = start; idl = idle_clip(); at = lambda n: ('w', tuple(P0[-1, IX[n]]-P0[-1, 0]*[1, 0, 1]))
    if R0_ is None: m0 = M0[-1, IX['weapon_r']]; R0_ = (at('weapon_r'), tuple(m0[:, 1]), tuple(m0[:, 0]))
    if L0_ is None: L0_ = (at('hand_l'), R.from_matrix(M0[-1, IX['hand_l']]), None)   # exactly where the last clip left them
    off_ = lambda d, v: ('w', tuple(np.array(d[1])+v)) if isinstance(d[0], str) else tuple(np.array(d)+v)
    B = [(0, pose_of(K)), (.12, pose_of(m, 9, y=.155)), (.27, pose_of(m, 22, y=.180)), (.40, pose_of(m, 33, y=.225, x=-.03)), (.55, pose_of(m, 43, y=.365, x=-.035, z=-.20)), (.68, pose_key(.440, -.145, (-2, 22, 10), (-6, 30, 9), (4, -26, -8), x=-.035)), (.82, pose_key(.474, -.085, (-6, 9, 1), (-3, 24, -1), (6, -10, 0))), (.96, pose_key(.60, -.03, (-9, 17, 0), (-3, 24, 0), (8, -22, 0))), (1.12, pose_key(.775, -.035, (-14, 12, 0), (-7, 15, 0), (14, -12, 0))), (1.40, pose_of(idl))]
    b = keyed(name, ts, [(tm(t), k) for t, k in B] if body_ is None else body_(B))
    a, ts = armed(name, b, [(tm(0), *R0_), (tm(.10), off_(R0_[0], (.02, .02, -.02)), *R0_[1:]), (tm(.21), ('w', turn_[0]), *turn_[1:]), (tm(.31), ('w', (-.435, .052, -.45)), (-.36, -.03, .93), (-.93, -.10, -.36)), (tm(.50), ('w', (-.43, .050, -.45)), (-.34, -.03, .94), (-.94, -.10, -.34)), (tm(.60), ('w', (-.43, .15, -.33)), (-.40, -.10, .91), (-.75, -.60, -.35)), (tm(.71), ('w', (-.42, .33, -.10)), (-.42, -.24, .87), (-.25, -.93, -.3)), (tm(.84), ('w', (-.38, .44, .06)), (-.40, -.36, .84), (0, -.92, -.35)), (tm(.98), ('w', (-.375, .57, .12)), (-.32, -.42, .85), (0, -.9, -.4)), (tm(1.14), ('w', (-.37, .75, .09)), (-.24, -.45, .86), (0, -.9, -.45)), (tm(1.40), ('w', tuple(i0['sp'])), (-.2, -.46, .865), (0, -.9, -.45))],
        (left_ or (lambda x: x))([(tm(0), *L0_), (tm(.10), *L0_), (tm(.27), (.02, .06, .36), (-.50, .20, .84), (-.30, -.94, .1)), (tm(.42), (.16, -.02, .38), (-.26, .10, .96), (-.55, -.83, 0)), (tm(.60), ('w', (.20, .60, .14)), (-.34, -.10, .94), (-.60, -.79, -.1)), (tm(.84), ('w', (.215, .645, .27)), (-.40, -.18, .90), (-.72, -.68, -.1)), (tm(.98), ('w', (.195, .74, .31)), (-.50, -.08, .86), (-.72, -.62, -.3)), (tm(1.16), ('w', (.135, .96, .37)), i0['lq'], None), (tm(1.40), ('w', tuple(i0['lp'])), i0['lq'], None)]), ymin=.05)
    fk0 = {t: (tuple(P0[-1, IX[f'foot_{t}']]-P0[-1, 0]*[1, 0, 1]), M0[-1, IX[f'foot_{t}']]@R0M[f'foot_{t}'].T) for t in 'lr'}; kp, kq = flat_pose(-.125, -.53, -14, 66)
    L1 = foot_keys(ts, [(tm(0), fk0['l'][0], fk0['l'][1], 0), (tm(.05), fk0['l'][0], fk0['l'][1], 0), (tm(.17), (.165, .165, .37), (9, -8, 0), 0), (tm(.29), (l0[0], ANK+.012, l0[1]+.01), (l0[2], -6, 0), 0), (tm(.32), (l0[0], ANK, l0[1]), (l0[2], 0, 0), 0)])
    R1 = foot_keys(ts, [(tm(0), fk0['r'][0], fk0['r'][1], 0), (tm(.24), (fk0['r'][0][0]-.02, .125, fk0['r'][0][2]-.02), (-18, -22, 0), 0), (tm(.36), (-.14, .118, .43), (-24, -8, 0), 0), (tm(.48), (-.175, .165, .20), (-26, 22, 0), 10), (tm(.60), (-.18, .238, -.08), (-22, 52, 0), 20), (tm(.70), (-.15, .235, -.30), (-16, 66, 0), 45), (tm(.78), tuple(kp), kq, 66)])
    st = Steps(T, tuple(l0[:3]), (-.125, -.53, -14)); st.pitch('r', [(tm(0), 66), (tm(.86), 66), (tm(.96), 44)]); st.step('r', tm(1.0), tm(1.18), tuple(r0[:3]), lift=.055, off=46, land=-3, pre=.04, post=.07); S_ = st.build()
    a.feet = clampfeet(dict(l=stitch(ts, L1, S_['l'], tm(.31), tm(.34)), r=stitch(ts, R1, S_['r'], tm(.77), tm(.80)))); kn = ease(ts, tm(.52), tm(.74))*(1-ease(ts, tm(.90), tm(1.04)))
    end = ease(ts, tm(1.12), tm(1.40)); stance_ends(a, end); a.polefoot = a.polefoot-.2*kn; a.relax = {'l': .5*ease(ts, tm(0), tm(.2))*(1-end)}; a.polevec = np.outer(kn, [0, -.45, 0])+np.outer(ease(ts, tm(.05), tm(.2))*(1-ease(ts, tm(.5), tm(.7))), [0, .9, 0]); a.tr['kneeR'] = DT((.55*ease(ts, tm(.3), tm(.46))*(1-ease(ts, tm(.62), tm(.76))))[:, None]); a.sigma_drop = 2
    a.ev = [round(tm(t), 2) for t in (.32, .80, 1.18)]; return a, ts
@act('getup', cancel=1.12, iframes=[0, .8])
def getup():
    a, ts = up_from_ground('getup', 1.40, lambda t: t, None, None, lying()); c = a.solve(False); c.events = dict(steps=a.ev); return c
@act('death_b', fx=[dict(t=1.18, id='dust_big')])
def death_b():
    T = 2.70; F = 163; ts = np.arange(F)/60; u = common(ual()['Death01']); src = track(ts, [(0, 0), (.14, .16), (.40, .36), (.70, .58), (.94, .80), (1.18, 1.10), (1.32, 1.24), (1.60, 1.5), (2.7, 2.4)])[:, 0]; b = rebase(u, src); b = blend_to(b, idle_clip(), 1-ease(ts, 0, .16)); b = add_rot(b, 'spine_02', (0, -10, 0), ease(ts, .02, .10)*(1-ease(ts, .16, .42))); b = ground(b, 1.3, ease(ts, 1.12, 1.2)); b = move_pelvis(b, np.outer(.035*ease(ts, 1.04, 1.20)*(1-ease(ts, 1.30, 1.55)), [0, 1., 0])); b = set_root(b, None, 0*ts)
    DB = ((-.41, .01, .38), (-.97, -.135, -.18), (-.18, 0, .98)); DL = ((.36, .01, .25), (.15, -.02, .98), (.04, -1, 0))
    a, ts = armed('death_b', b, [(0, None, (-.2, -.46, .865), (0, -.9, -.45)), (.16, None, (-.4, -.05, .9), (0, -.95, 0)), (.5, None, (-.30, -.52, .8), (0, -.8, -.5)), (.84, None, (-.50, -.10, .85), (0, -.95, 0)), (1.02, (-.36, .05, .34), (-.78, .42, .46), (-.1, -.5, .8)), (1.16, (-.42, .17, .30), (-.88, .42, -.05), (-.2, .1, .95)), (1.28, (-.42, .06, .36), (-.96, .02, -.20), (-.20, 0, .97)), (1.42, *DB), (2.7, *DB)],
        [(0, None, None, None), (.90, None, None, None), (1.06, (.22, .12, .40), (.25, .45, .85), (-.4, -.75, .5)), (1.20, (.36, .15, .30), (.32, .20, .9), (-.10, -.97, .2)), (1.34, *DL), (2.7, *DL)], 1-ease(ts, 0, .16), ymin=.05)
    # sixty pounds of leg harness: the heels leave the ground when he sits down hard, hop once and drop. (the pro's legs fly up to the vertical)
    fb = a.feet; o = {}; i0_, i1_ = int(.93*60), F-1
    for t, dt, hi in (('l', 0., .13), ('r', .035, .19)):
        p, m, bl = fb[t]; A, B = p[i0_], p[i1_]; mid = lambda k, h: tuple(A+(B-A)*[k, 0, k]+[0, B[1]-A[1]+h, 0]); toe_up = m[i1_]
        kick = foot_keys(ts, [(0, tuple(A), m[i0_], 0), (.95+dt, tuple(A), m[i0_], 0), (1.05+dt, mid(.35, .05), (0, -22, 0), 0), (1.18+dt, mid(.80, hi), (0, -52, 0), 0), (1.30+dt, mid(.96, .035), toe_up, 0), (1.38+dt, mid(.99, .055), toe_up, 0), (1.48+dt, tuple(B), toe_up, 0)]); o[t] = stitch(ts, fb[t], kick, .90+dt, .97+dt)
    a.feet = clampfeet(o); a.polevec = np.outer(ease(ts, .92, 1.05), [0, .8, .0]); stance_ends(a, 1-ease(ts, 0, .16))
    c = a.solve(False); c.events = dict(steps=[1.18]); return c
@act('death_f', fx=[dict(t=.80, id='dust'), dict(t=1.86, id='dust_big')])
def death_f():
    a = Shot('death_f', 2.8); i = a.I; l0, r0 = a.feet0(); T = a.ts
    a.root_track([(0, 0), (.12, -.02), (.38, .08), (.80, .405), (1.36, .44), (1.60, .56), (1.88, .66), (2.8, .67)])
    P = lambda t, y, z, rot, x=0.: (a.tr.setdefault('pelvis', Track()).add(t, np.array([x, y-REST['pelvis'][1], z])), a.tr.setdefault('pelvis_rot', Track()).add(t, np.array(rot, float)))
    C = lambda t, c, h: (a.tr.setdefault('chest', Track()).add(t, np.array(c, float)), a.tr.setdefault('head', Track()).add(t, np.array(h, float)))
    a.d(0, all=1); a.d(.07, pelvis=(0, -.03, -.05), pelvis_rot=(-4, -4, 0), chest=(-8, -16, 4), head=(6, 12, 0), sp=(-.015, .065, -.02), se=(-6, -10, 0), lp=(.05, .02, .02)); a.d(.18, pelvis=(0, -.06, -.03), pelvis_rot=(-2, 4, 0), chest=(-4, 6, 4), head=(6, -10, 4), sp=(-.04, .055, -.005), se=(-10, -4, 0), lp=(.06, -.02, 0))
    P(.42, .76, .02, (-12, 14, 2)); C(.42, (-4, 26, 0), (10, 12, 0)); P(.62, .62, .02, (-8, 12, 1)); C(.62, (-2, 26, 0), (6, 14, 0)); P(.80, .497, .0, (-4, 6, -1)); C(.80, (0, 30, -2), (4, 24, 0)); P(.90, .488, .0, (-4, 8, -1)); C(.90, (0, 34, -2), (4, 28, 2)); P(1.12, .502, .0, (-4, -1, -1)); C(1.12, (0, 14, 2), (2, 10, 3)); P(1.38, .505, .05, (-5, 6, 1)); C(1.38, (2, 18, 3), (2, 24, 4))
    P(1.60, .45, .155, (-6, 34, 2)); C(1.60, (2, 14, 2), (0, 16, 4)); P(1.76, .31, .205, (-7, 62, 2)); C(1.76, (2, 8, 1), (-6, 2, 4)); P(1.88, .205, .205, (-8, 84, 1)); C(1.88, (2, -4, 0), (-28, -8, 6)); P(1.97, .205, .20, (-8, 86, 1)); C(1.97, (2, -2, 0), (-44, -10, 6)); P(2.12, .197, .20, (-8, 86, 0)); C(2.12, (2, -5, 0), (-54, -6, 6)); P(2.8, .195, .20, (-8, 86, 0)); C(2.8, (2, -5, 0), (-56, -6, 6))
    for t, p, d, e in ((.42, (-.34, .72, .22), (-.25, -.62, .74), (0, -.75, -.65)), (.62, (-.36, .55, .20), (-.35, -.50, .79), (0, -.8, -.6)), (.80, (-.37, .39, .17), (-.42, -.34, .84), (0, -.9, -.3)), (.95, (-.365, .39, .16), (-.45, -.34, .83), (0, -.9, -.3)), (1.38, (-.365, .40, .18), (-.45, -.33, .83), (0, -.9, -.3)), (1.60, (-.42, .34, .34), (-.42, -.24, .87), (-.2, -.9, -.2)), (1.76, (-.52, .16, .66), (-.10, -.13, .98), (-.75, -.6, 0)), (1.88, (-.60, .06, .90), (.26, -.01, .96), (-.96, -.1, .26)), (2.02, (-.61, .05, .94), (.40, .0, .92), (-.92, 0, .40)), (2.8, (-.61, .05, .94), (.42, .0, .91), (-.91, 0, .42))): a.sword(t, p, d, e)
    for t, h in ((.42, lh((.24, .86, .24), (-.2, -.72, .66), (-.9, -.2, -.35))), (.62, lh((.29, .66, .18), (-.1, -.90, .42), (-.95, 0, -.3))), (.80, lh((.31, .50, .13), (0, -.96, .28), (-.95, 0, -.2))), (.95, lh((.31, .47, .11), (0, -.97, .22), (-.95, 0, -.2))), (1.38, lh((.31, .48, .13), (0, -.95, .3), (-.95, 0, -.2))), (1.60, lh((.34, .44, .36), (.0, -.6, .8), (-.8, -.5, -.3))), (1.78, lh((.38, .22, .62), (.1, -.35, .93), (-.3, -.9, -.3))), (1.88, lh((.44, .085, .82), (.15, -.05, .98), (-.1, -.99, -.05))), (2.8, lh((.45, .075, .84), (.18, 0, .98), (-.05, -.99, 0)))): a.left(t, h)
    st = Steps(2.8, l0, r0); st.step('l', .16, .34, (.12, -.14, 8), lift=.05, off=-4, land=10, pre=.06, post=.06); st.pitch('l', [(.46, 0), (.80, 70), (1.4, 70), (2.8, 72)]); st.step('r', .36, .55, (r0[0]-.01, r0[1]+.085, r0[2]+10), lift=.03, off=12, land=26, pre=.06, post=None); st.pitch('r', [(.58, 32), (.78, 71), (1.4, 71), (2.8, 72)]); a.feet = prone(st.build(), ease(T, 1.46, 1.80)); a.polefoot = .65*(1-ease(T, .5, .8))+.05*ease(T, .5, .8); a.polevec = np.outer(ease(T, .38, .72)*(1-ease(T, 1.52, 1.80)), [0, -1.1, 0])
    a.fing = {'l': [(0, 'fist'), (.4, 'relax'), (2.8, 'relax')]}; a.relax = {'l': .5*ease(T, .1, .4)}; a.sigma_drop = 2; c = a.solve(False); c.events = dict(steps=st.contacts()+[.80, 1.86]); return c

# ---------- things a hand does ----------
def lz(pos, fingers, thumb):
    """left hand from finger and thumb direction (thumb = neck of a held flask)"""
    y = unit(fingers); z = np.asarray(thumb, float); z = unit(z-y*(z@y)); return dict(pos=np.asarray(pos, float), rot=R.from_matrix(np.stack([np.cross(y, z), y, z], 1)))
def body(a, t, y, z, rot, chest, head, x=0., stop=False):
    """absolute pelvis height/offset, hips, ribcage, head"""
    a.tr.setdefault('pelvis', Track()).add(t, np.array([x, y-REST['pelvis'][1], z]), stop)
    for k, v in (('pelvis_rot', rot), ('chest', chest), ('head', head)): a.tr.setdefault(k, Track()).add(t, np.array(v, float), stop)
KS = (-.37, .43, .10), (-.42, -.36, .83), (0, -.9, -.3)   # sword of a kneeling man: tip resting on the ground at his right
@act('drink', fx=[dict(t=.30, id='flask'), dict(t=.98, id='heal')])
def drink():
    T = 1.7; a = Shot('drink', T); i = a.I; a.d(0, all=1)
    a.d(.28, pelvis=(0, -.012, .0), pelvis_rot=(2, 1, 0), chest=(6, 5, -3), head=(6, 12, 0), sp=(-.01, -.01, .01), se=(-2, 2, 0)); a.d(.66, pelvis=(0, -.004, .0), pelvis_rot=(0, -1, 0), chest=(1, -4, 0), head=(0, -8, 0), sp=(-.015, .0, .0), se=(-3, 1, 0)); a.d(.84, pelvis=(0, .0, .004), pelvis_rot=(0, -3, 0), chest=(0, -9, 1), head=(0, -23, 2), sp=(-.02, .005, .0), se=(-4, 0, 0))
    a.d(1.16, pelvis=(0, .002, .005), pelvis_rot=(0, -3, 0), chest=(0, -10, 1), head=(0, -27, 2), sp=(-.02, .005, .0), se=(-4, 0, 0)); a.d(1.42, pelvis=(0, -.01, .0), pelvis_rot=(1, 0, 0), chest=(4, 2, -1), head=(3, 2, 0), sp=(-.01, -.005, .0), se=(-1, 1, 0)); a.d(T, all=1)
    a.left(.13, lz((.24, 1.03, .30), (-.25, -.25, .93), (.1, .9, .35))); a.left(.28, lz((.205, .955, .165), (-.55, -.55, .63), (-.1, .75, .65)), True); a.left(.42, lz((.215, 1.14, .30), (-.62, .25, .74), (0, .95, -.2)))
    a.left(.60, lz((.09, 1.45, .295), (-.72, .66, .20), (-.12, .72, -.68))); a.left(.76, lz((.005, 1.545, .225), (-.66, .74, .05), (.24, .08, -.96))); a.left(.90, lz((-.04, 1.60, .19), (-.66, .74, -.12), (.30, -.36, -.88))); a.left(1.16, lz((-.045, 1.61, .182), (-.66, .74, -.12), (.30, -.46, -.83))); a.left(1.38, lz((.18, 1.27, .34), (-.60, .30, .74), (0, .92, -.3))); a.left(1.52, lz((.205, 1.05, .25), (-.42, -.25, .87), (0, .95, .2)))
    a.fing = {'l': [(0, 'fist'), (.16, 'relax'), (.25, 'open'), (.32, 'grip'), (1.40, 'grip'), (1.52, 'relax'), (1.68, 'fist')]}; a.relax = {'l': .25*ease(a.ts, .05, .25)*(1-ease(a.ts, 1.4, 1.66))}; a.feet = Steps(T, *a.feet0()).build()
    # the neck of the flask (weapons.json: mouth = +.064 on its axis) is brought to the breaths of the helm and stays there while the head goes back
    w = ease(a.ts, .56, .78)*(1-ease(a.ts, 1.18, 1.36)); lp = a.tr['lp'].eval(a.ts); c = a.solve(False)
    for _ in range(3): P, M = fkb(c); H = M[:, IX['Head']]@R0M['Head'].T; m = P[:, IX['weapon_l']]+M[:, IX['weapon_l'], :, 1]*.064; lp = lp+(P[:, IX['Head']]+ap(H, np.array([0, .022, .152]))-m)*w[:, None]; a.tr['lp'] = DT(gf(lp, 2, axis=0, mode='nearest')); c = a.solve(False)
    return c
def kneel_steps(T, down, up, back=-.53, ret=None, pit=66):
    """right knee to the ground: right foot steps back, lands on its toes; steps up again to the idle"""
    a = Shot('x', T); l0, r0 = a.feet0(); st = Steps(T, l0, r0); st.step('r', down[0], down[1], (-.125, back, -14), lift=.05, off=22, land=26, pre=.10, post=None); st.pitch('r', [(down[1]+.03, 30), (down[2], pit), (up[0], pit), (up[1]-.06, 40)]); st.step('r', up[1], up[2], r0, lift=.06, off=46, land=-3, pre=.05, post=.08); return st
@act('pickup', cancel=1.15, fx=[dict(t=.66, id='pickup')])
def pickup():
    T = 1.4; a = Shot('pickup', T); i = a.I; a.d(0, all=1); st = kneel_steps(T, (.10, .34, .60), (.86, .97, 1.20)); a.feet = st.build()
    body(a, .28, .74, -.03, (-10, 18, 0), (-6, 20, -2), (4, 6, 0)); body(a, .56, .505, -.03, (-14, 30, -3), (-16, 30, -8), (6, -6, 0)); body(a, .72, .495, -.03, (-14, 31, -3), (-17, 32, -9), (6, -8, 0)); body(a, .92, .60, -.02, (-10, 22, -2), (-6, 24, -4), (4, -4, 0)); body(a, 1.12, .79, -.03, (-8, 9, 0), (2, 12, 0), (6, -4, 0)); a.d(T, all=1)
    a.sword(.30, (-.38, .68, .16), (-.30, -.42, .86), (0, -.9, -.4)); a.sword(.58, (-.39, .44, .22), (-.42, -.34, .84), (0, -.9, -.3)); a.sword(.76, (-.39, .44, .22), (-.42, -.34, .84), (0, -.9, -.3)); a.sword(1.02, (-.38, .67, .18), (-.32, -.42, .85), (0, -.9, -.4))
    a.left(.30, lh((.22, .72, .44), (-.1, -.55, .82), (-.55, -.7, -.45))); a.left(.56, lh((.13, .17, .54), (-.12, -.82, .56), (-.35, -.5, -.8))); a.left(.66, lh((.12, .125, .53), (-.12, -.88, .46), (-.35, -.4, -.85)), True); a.left(.86, lh((.21, .38, .50), (-.2, -.62, .75), (-.6, -.6, -.5))); a.left(1.08, lh((.16, .84, .32), (-.55, -.10, .83), (-.75, -.45, -.5)))
    a.fing = {'l': [(0, 'fist'), (.30, 'open'), (.60, 'open'), (.72, 'fist'), (T, 'fist')]}; a.polevec = np.outer(ease(a.ts, .3, .6)*(1-ease(a.ts, .85, 1.02)), [0, -.45, 0]); a.sigma_drop = 2; c = a.solve(False); c.events = dict(steps=st.contacts()); return c
@act('touch', fx=[dict(t=1.42, id='ignite')])
def touch():
    T = 3.2; a = Shot('touch', T); i = a.I; a.d(0, all=1); st = kneel_steps(T, (.14, .46, .92), (2.38, 2.56, 2.84)); a.feet = st.build()
    body(a, .40, .77, -.03, (-8, 9, 0), (-3, 14, 0), (6, 10, 0)); body(a, .92, .475, -.03, (-7, 1, 0), (0, 16, 0), (6, 12, 0)); body(a, 1.02, .468, -.03, (-7, 2, 0), (-2, 18, 0), (6, 10, 0)); body(a, 1.40, .474, .0, (-10, 9, 0), (-14, 17, -2), (16, 4, 0)); body(a, 1.62, .474, -.005, (-9, 6, 0), (-10, 12, -1), (13, -4, 0)); body(a, 2.10, .472, -.01, (-8, 4, 0), (-8, 12, -1), (10, 0, 0)); body(a, 2.42, .50, .0, (-8, 10, 0), (-2, 18, 0), (6, 4, 0)); body(a, 2.72, .76, -.02, (-8, 9, 0), (2, 13, 0), (6, 0, 0)); a.d(T, all=1)
    a.sword(.46, (-.375, .72, .12), (-.30, -.44, .85), (0, -.9, -.4)); a.sword(.94, *KS); a.sword(1.40, (-.375, .435, .13), *KS[1:]); a.sword(2.20, *KS); a.sword(2.46, (-.375, .46, .12), *KS[1:]); a.sword(2.80, (-.375, .72, .10), (-.27, -.45, .85), (0, -.9, -.4))
    a.left(.46, lh((.20, .96, .36), (-.30, -.05, .95), (-.85, -.35, -.2))); a.left(.94, lh((.24, .60, .30), (-.30, -.30, .9), (-.75, -.65, -.1))); a.left(1.22, lh((.16, .74, .56), (-.12, .10, .99), (-.35, -.93, .1))); a.left(1.42, lh((.115, .80, .69), (-.08, .22, .97), (-.15, -.94, .25)), True); a.left(1.62, lh((.125, .83, .665), (-.10, .32, .94), (-.15, -.88, .4))); a.left(2.05, lh((.13, .82, .66), (-.10, .28, .95), (-.18, -.90, .35))); a.left(2.40, lh((.20, .74, .47), (-.25, .10, .96), (-.55, -.8, 0))); a.left(2.78, lh((.18, .92, .36), (-.45, .02, .9), (-.8, -.5, -.3)))
    a.fing = {'l': [(0, 'fist'), (.90, 'relax'), (1.30, 'open'), (2.10, 'open'), (2.60, 'relax'), (T, 'fist')]}; a.polevec = np.outer(ease(a.ts, .5, .9)*(1-ease(a.ts, 2.36, 2.62)), [0, -.45, 0]); c = a.solve(False); c.events = dict(steps=st.contacts()); return c

# ---------- the fire ----------
SEAT_R = (np.array([-.045, .098, .035]), np.stack([unit([.10, .99, -.02]), unit([-.90, .09, -.42]), np.cross(unit([.10, .99, -.02]), unit([-.90, .09, -.42]))], 1))   # folded right leg: outer edge of the foot on the ground
SEAT = dict(y=.135, z=-.30, rot=(-6, -20, 0), chest=(2, 36, 0), head=(6, 10, 0), sword=((-.335, .335, .02), (-.16, -.355, .92), (0, -.93, -.36)), left=lh((.245, .60, .045), (-.08, -.10, .99), (-.985, -.14, -.09)))
def seat_feet(st, w):
    """steps -> right foot rolls onto its edge"""
    f = st.build(); p, m, b = f['r']; W = np.asarray(w, float)[:, None]; T = np.repeat(unit_m(SEAT_R[1])[None], len(p), 0); q = m@Rv(rv_(m.transpose(0, 2, 1)@T)*W); return dict(l=f['l'], r=(p*(1-W)+SEAT_R[0]*W+4*W*(1-W)*[0, .045, 0], q, b@Rv(rv_(b.transpose(0, 2, 1)@T)*W)))
def unit_m(m): u, _, v = np.linalg.svd(m); return u@v
def seat(name, T, tm, lean=0., keys_r=None):
    """tm(p): clip time of sitting phase p (0 standing .. 1 seated)"""
    a = Shot(name, T); i = a.I; back = tm(0) > tm(1); l0, r0 = a.feet0(); K = []
    B = [(.30, .70, -.12, (-6, 22, 0), (-6, 20, 0), (4, 4, 0)), (.44, .47, -.21, (-6, 26, 2), (-4, 26, 2), (4, 0, 0)), (.60, .165, -.29, (-8, 0, 3), (4, 30, 4), (4, 4, 0)), (.66, .132, -.30, (-8, -12, 3), (6, 32, 4), (4, 6, 0)), (.82, .135, -.30, (-6, -20, 1), (3, 34, 1), (4, 8, 0))]
    for p, y, z, r, c, h in B: k = lean*np.exp(-((p-.42)/.13)**2); body(a, tm(p), y, z+k*.004, (r[0], r[1]+k*.45, r[2]), (c[0], c[1]+k*.55, c[2]), (h[0], h[1]-k*.4, h[2]))
    body(a, tm(1), SEAT['y'], SEAT['z'], SEAT['rot'], SEAT['chest'], SEAT['head']); a.d(tm(0), all=1)
    for p, *w in ((.30, (-.425, .67, .05), (-.34, -.42, .84), (0, -.9, -.4)), (.46, (-.455, .51, .01), (-.36, -.42, .83), (0, -.9, -.4)), (.62, (-.39, .33, .0), (-.32, -.33, .89), (0, -.93, -.33)), (.80, (-.36, .33, .01), (-.22, -.35, .91), (0, -.93, -.35)), (1, *SEAT['sword'])): a.sword(tm(p), *w)
    for p, h in ((.26, lh((.35, .80, .10), (.15, -.75, .64), (-.88, -.4, -.24))), (.44, lh((.45, .36, -.22), (.28, -.92, -.25), (-.88, -.12, -.46))), (.54, lh((.41, .145, -.40), (.50, -.38, -.78), (-.15, -.92, .30))), (.68, lh((.41, .125, -.41), (.55, -.16, -.82), (-.02, -.98, .16))), (.755, lh((.46, .285, -.17), (.90, .10, .25), (.10, -.99, .10))), (.84, lh((.36, .53, .05), (-.18, .16, .97), (-.40, -.91, .07))), (1, SEAT['left'])): a.left(tm(p), h)
    if not back: st = Steps(T, l0, r0); st.step('r', tm(.04), tm(.24), (-.115, .02, -38), lift=.05, off=20, land=-6, pre=.05, post=.05)
    else: st = Steps(T, l0, (-.115, .02, -38)); st.step('r', tm(.26), tm(.06), r0, lift=.06, off=26, land=8, pre=.05, post=.08)
    p = np.interp(a.ts, *((lambda q, t: (t, q) if not back else (t[::-1], q[::-1]))(np.linspace(0, 1, 201), np.array([tm(x) for x in np.linspace(0, 1, 201)])))); w = ease(p, .50, .80); a.feet = seat_feet(st, w); a.tr['kneeR'] = DT((2.6*w)[:, None]); a.tr['kneeL'] = DT((.10*w)[:, None]); a.polefoot = .65-.45*w
    a.fing = {'l': [(0, 'fist'), (tm(.35), 'open'), (tm(.72), 'open'), (T, 'relax')] if not back else [(0, 'relax'), (tm(.72), 'open'), (tm(.35), 'open'), (T, 'fist')]}; a.relax = {'l': (.35*ease(p, 0, .2)-.21*ease(p, .84, 1.))*(1-.6*ease(p, .4, .55)*(1-ease(p, .7, .85)))}; a.sigma_drop = 2; c = a.solve(False); c.events = dict(steps=st.contacts()+[round(tm(.62) if not back else tm(.52), 2)]); return c
@act('rest_sit')
def rest_sit(): return seat('rest_sit', 2.2, lambda p: float(np.interp(p, [0, .3, .44, .66, 1], [0, .55, .82, 1.28, 2.2])))
@act('rest_stand', cancel=1.6)
def rest_stand(): return seat('rest_stand', 1.9, lambda p: float(np.interp(p, [0, .3, .44, .66, 1], [1.9, 1.22, .98, .62, 0])), 17.)
@act('rest_idle')
def rest_idle():
    F = 288; ph = np.arange(F)/F; br = np.sin(PI2*ph); s = lambda v, l=0., k=1: v*np.sin(PI2*k*(ph-l)); o = lambda *c: np.stack([np.broadcast_to(np.asarray(x, float), (F,)) for x in c], 1); S_ = SEAT; O = np.ones((F, 1)); bump = lambda c, w: np.exp(-(((ph-c+.5) % 1-.5)/w)**2)
    look = bump(.62, .10)
    tr = dict(pelvis=o(0, S_['y']-REST['pelvis'][1]+s(.0015), S_['z']), pelvis_rot=S_['rot']+o(0, s(-.6), 0), chest=S_['chest']+o(s(.5, .3), s(-1.9), s(.4, .1)), head=S_['head']+o(-13*look+s(.8, .2), s(1.6, .06)-6*look, -2*look), clavL=o(0, s(1.5, .02)), clavR=o(0, s(1.5, .04)),
        sp=np.array(S_['sword'][0])+o(s(.001), s(.004, .05), 0), sq=R.concatenate([frame(S_['sword'][1], S_['sword'][2])]*F), lp=S_['left']['pos']+o(0, s(.003, .06), 0), lq=R.concatenate([S_['left']['rot']]*F))
    st = Steps(F/60-1/60, idle0()['footL'][:3], (-.115, .02, -38)); f = seat_feet(st, np.ones(st.F)); f = {k: tuple(x[:F] for x in v) for k, v in f.items()}; tr['kneeR'] = 2.6*O; tr['kneeL'] = .10*O
    return CTX['solve_loop']('rest_idle', F, tr, lh=0., offhand_y=-.1, pad=30, feet=f, fing={'l': [(0, 'relax')]}, relax={'l': .14}, polefoot=.20)

# ---------- set pieces ----------
def shake(a, ch, amp, w, hz=(5.3, 8.1), seed=0):
    """muscle tremble / strain on top of a keyed channel"""
    v = np.asarray(a.tr[ch].eval(a.ts), float); g = np.random.default_rng(seed).uniform(0, 6.28, (2, v.shape[1])); n = sum(np.sin(PI2*h*a.ts[:, None]+g[j])*(.6 if j else 1.) for j, h in enumerate(hz)); a.tr[ch] = DT(v+n*np.asarray(amp)*np.asarray(w)[:, None])
@act('fog_walk', fx=[dict(t=.55, id='fog_in'), dict(t=1.75, id='fog_out')])
def fog_walk():
    T = 2.4; a = Shot('fog_walk', T); i = a.I; l0, r0 = a.feet0(); L, Rr = a.feet0(2.6); a.root_track([(0, 0), (.2, .05), (.46, .25), (.9, .72), (1.32, 1.21), (1.74, 1.79), (2.1, 2.33), (2.4, 2.6)])
    st = Steps(T, l0, r0); sp = dict(lift=.055, land=-14, off=34); st.step('r', .13, .46, (-.115, .46, -14), **{**sp, 'off': 28, 'pre': .13}); st.step('l', .55, .90, (.115, .96, 6), **sp); st.step('r', .98, 1.32, (-.115, 1.47, -14), **sp); st.step('l', 1.40, 1.74, (.12, 2.04, 6), **sp); st.step('r', 1.80, 2.08, Rr, lift=.05, off=34, land=-6); st.step('l', 2.10, 2.32, L, lift=.045, off=24, land=-6, pre=.08, post=.07); a.feet = st.build(); a.d(0, all=1)
    for t, y, x, yaw, cy, cp, hy, hp in ((.28, -.035, .02, 4, -4, 12, 0, 2), (.50, -.055, -.005, -6, -18, 17, 9, 10), (.72, -.025, -.02, -2, -20, 18, 13, 12), (.94, -.050, .005, 4, -16, 19, 12, 13), (1.14, -.022, .02, 2, -12, 18, 9, 11), (1.36, -.050, -.005, -5, -8, 16, 6, 7), (1.57, -.022, -.018, -1, -5, 12, 3, 1), (1.78, -.042, .005, 3, -2, 8, 1, -3), (2.10, -.02, .0, 0, 0, 2, 0, -2)): a.d(t, pelvis=(x, y+.01, .02 if t < 1.7 else .0), pelvis_rot=(yaw, 5 if t < 1.7 else 2, -90*x), chest=(cy, cp, 60*x), head=(hy, hp, 0), sp=(-.02, -.005 if t < 1.7 else 0, -.09 if t < 1.7 else -.02), se=(-10 if t < 1.7 else -2, -6 if t < 1.7 else 0, 0))
    a.d(T, all=1)
    for t, h in ((.30, lh((.25, 1.28, .43), (-.30, .52, .80), (-.55, -.45, .30))), (.56, lh((.17, 1.385, .64), (-.16, .52, .84), (-.28, -.78, .56))), (.80, lh((.15, 1.42, .67), (-.14, .56, .82), (-.20, -.77, .60))), (1.08, lh((.22, 1.44, .67), (-.06, .54, .84), (-.10, -.81, .57))), (1.36, lh((.33, 1.41, .61), (.08, .50, .86), (-.05, -.85, .52))), (1.66, lh((.38, 1.27, .49), (.10, .38, .92), (-.45, -.80, .35))), (1.96, lh((.30, 1.12, .39), (-.20, .08, .97), (-.85, -.40, 0)))): a.left(t, h)
    a.fing = {'l': [(0, 'fist'), (.35, 'open'), (1.55, 'open'), (2.0, 'relax'), (T, 'fist')]}; a.relax = {'l': .3*ease(a.ts, .1, .4)*(1-ease(a.ts, 1.9, 2.35))}; c = a.solve(False); c.events = dict(steps=st.contacts()); return c
@act('push_gate', fx=[dict(t=.56, id='gate_touch'), dict(t=.98, id='gate_move')])
def push_gate():
    T = 3.0; a = Shot('push_gate', T); l0, r0 = a.feet0(); L, Rr = a.feet0(1.2); a.root_track([(0, 0), (.15, .02), (.55, .20), (.95, .225), (1.40, .43), (1.90, .72), (2.35, .99), (2.70, 1.16), (3.0, 1.2)]); a.d(0, all=1)
    st = Steps(T, l0, r0); st.step('l', .10, .38, (.15, .47, 4), lift=.05, off=18, land=-10, pre=.08); st.step('r', .40, .60, (-.16, -.32, -40), lift=.035, off=12, land=22, pre=.08, post=None); st.pitch('r', [(.72, 26), (1.0, 34)])
    st.step('r', 1.08, 1.34, (-.16, .05, -36), lift=.04, off=44, land=16, pre=.10, post=None); st.pitch('r', [(1.44, 16), (1.80, 34)]); st.step('l', 1.46, 1.72, (.15, .90, 4), lift=.04, off=26, land=-6, pre=.20); st.step('r', 1.94, 2.18, (-.15, .56, -38), lift=.04, off=44, land=12, pre=.10, post=.12); st.step('l', 2.30, 2.54, L, lift=.045, off=28, land=-6, pre=.18); st.step('r', 2.58, 2.82, Rr, lift=.045, off=34, land=0, pre=.14, post=.06); a.feet = clampfeet(st.build())
    for t, y, z, r, c, h in ((.32, .815, -.02, (-22, 10, 0), (-8, 12, 0), (18, 2, 0)), (.58, .775, .02, (-36, 17, 0), (-12, 15, 3), (30, -8, 0)), (.80, .745, .05, (-38, 20, 0), (-14, 17, 4), (30, 6, 0)), (1.00, .755, .075, (-38, 21, 0), (-15, 16, 4), (30, 10, 0)), (1.24, .765, .04, (-34, 19, 0), (-14, 17, 4), (28, 10, 0)), (1.44, .755, .07, (-38, 20, 0), (-15, 16, 4), (30, 8, 0)), (1.66, .765, .055, (-41, 19, 0), (-14, 16, 4), (31, 4, 0)), (1.90, .765, .065, (-38, 18, 0), (-13, 15, 3), (30, 0, 0)), (2.12, .79, .03, (-32, 15, 0), (-11, 13, 2), (25, -4, 0)), (2.40, .82, .01, (-22, 10, 0), (-7, 12, 0), (17, -4, 0)), (2.72, .845, -.02, (-10, 4, 0), (0, 11, 0), (8, 0, 0))): body(a, t, y, z, r, c, h)
    a.d(T, all=1)
    for t, p, d, e in ((.34, (-.41, .90, -.02), (-.34, -.42, .84), (0, -.9, -.4)), (.60, (-.44, .86, -.10), (-.50, -.38, .78), (0, -.9, -.4)), (1.0, (-.445, .85, -.09), (-.52, -.36, .77), (0, -.9, -.4)), (1.9, (-.445, .86, -.09), (-.52, -.37, .77), (0, -.9, -.4)), (2.45, (-.42, .87, -.02), (-.36, -.44, .82), (0, -.9, -.4))): a.sword(t, p, d, e)
    B = lambda dz=0., dy=0.: lh((-.055, 1.03+dy, .515+dz), (-.95, .10, .22), (-.20, .10, -1)); a.left(.32, lh((.12, 1.08, .47), (-.74, .06, .67), (-.62, -.1, -.78)))
    for t, dz, dy in ((.56, .015, .02), (.80, -.005, .0), (1.0, .0, .0), (1.44, .0, .0), (1.90, .0, .01), (2.14, .035, .02)): a.left(t, B(dz, dy))
    a.left(2.42, lh((.09, 1.05, .50), (-.68, .06, .73), (-.70, -.2, -.66))); w = ease(a.ts, .62, .85)*(1-ease(a.ts, 2.0, 2.3)); shake(a, 'chest', (.35, .5, .3), w); shake(a, 'head', (.5, .7, .4), w, seed=3); shake(a, 'pelvis', (.0008, .0012, .001), w, seed=5)
    a.relax = {'l': 0*a.ts}; a.fing = {'l': [(0, 'fist'), (T, 'fist')]}; c = a.solve(False); c.events = dict(steps=st.contacts()); return c
@act('swap', fx=[dict(t=.40, id='swap')])
def swap():
    T = .8; a = Shot('swap', T); a.d(0, all=1); a.feet = Steps(T, *a.feet0()).build()
    up = [(.13, (-.44, 1.06, .20), (-.40, .28, .87), (0, -.9, .35)), (.24, (-.445, 1.40, .06), (-.34, .90, .10), (-.1, .0, 1)), (.33, (-.29, 1.60, -.10), (-.02, .28, -.96), (.1, .95, .25)), (.38, (-.255, 1.605, -.145), (.20, -.62, -.76), (.05, .76, -.62))]
    for t, *w in up: a.sword(t, *w)
    a.sword(.42, *up[-1][1:])
    for t, w in ((.48, up[2]), (.565, up[1]), (.67, up[0])): a.sword(t, *w[1:])
    a.d(.12, pelvis=(0, -.018, 0), pelvis_rot=(-2, 2, 0), chest=(-6, 5, 0), head=(3, 2, 0), lp=(.0, .02, .0)); a.d(.26, pelvis=(0, -.006, 0), pelvis_rot=(-4, 0, 0), chest=(-13, -4, -5), head=(9, 2, 0), lp=(-.02, .05, -.02), clavR=(0, 10)); a.d(.40, pelvis=(0, -.008, 0), pelvis_rot=(-3, 1, 0), chest=(-9, 1, -7), head=(6, 2, 0), lp=(-.03, .06, -.03), clavR=(0, 14)); a.d(.56, pelvis=(0, -.012, 0), pelvis_rot=(-1, 1, 0), chest=(-10, 0, -4), head=(5, 1, 0), lp=(-.01, .03, .0), clavR=(0, 7)); a.d(.69, pelvis=(0, -.012, 0), pelvis_rot=(1, 2, 0), chest=(2, 4, 0), head=(-1, -2, 0), lp=(.0, -.005, .01), clavR=(0, 0)); a.d(T, all=1)
    return a.solve(False)
@act('awe')
def awe():
    T = 4.0; a = Shot('awe', T); a.d(0, all=1); a.feet = Steps(T, *a.feet0()).build()
    a.d(.45, pelvis=(0, -.006, .0), pelvis_rot=(0, 1, 0), chest=(0, 3, 0), head=(0, 4, 0), sp=(0, -.01, 0), se=(0, 2, 0), lp=(0, -.01, 0)); a.d(1.55, pelvis=(.012, .008, -.014), pelvis_rot=(1, -3, 0), chest=(4, -11, -1), head=(-9, -33, 1), sp=(-.02, .0, -.05), se=(-4, 6, 0), lp=(.03, -.12, -.08), le=(0, 18, 0)); a.d(2.15, pelvis=(.014, .010, -.016), pelvis_rot=(1, -4, 0), chest=(5, -13, -1), head=(-2, -36, 0), sp=(-.02, .003, -.055), se=(-4, 7, 0), lp=(.035, -.15, -.10), le=(0, 24, 0)); a.d(2.85, pelvis=(.010, .008, -.014), pelvis_rot=(2, -3, 0), chest=(8, -11, 0), head=(10, -31, -1), sp=(-.02, .002, -.05), se=(-3, 6, 0), lp=(.03, -.14, -.10), le=(0, 22, 0))
    a.d(3.45, pelvis=(.004, -.004, -.002), pelvis_rot=(0, 0, 0), chest=(2, 1, 0), head=(3, -4, 0), sp=(-.005, -.008, -.01), se=(-1, 3, 0), lp=(.01, -.03, -.02), le=(0, 5, 0)); a.d(T, all=1); a.fing = {'l': [(0, 'fist'), (1.2, 'relax'), (2.9, 'relax'), (3.7, 'fist')]}; return a.solve(False)
@act('rise_grave', fx=[dict(t=.62, id='twitch'), dict(t=1.75, id='ash_fall'), dict(t=5.66, id='clench')])
def rise_grave():
    """dead man wakes: a finger twitches, breath, he sits up, rolls onto the sword fist, gets one knee under him, rests there over the lowered sword, stands, looks at his hand, then at the sky"""
    T = 7.5; i0 = idle0(); tm = lambda t: float(np.interp(t, [0, .10, .27, .40, .55, .68, .82, .96, 1.12, 1.18, 1.40], [1.46, 1.74, 2.18, 2.58, 3.06, 3.36, 3.70, 4.38, 4.72, 4.84, 5.10])); LG = ((-.17, -.03, .47), (.12, -.085, .99), (-1, 0, .12)); idl = pose_of(idle_clip())
    def body_(B):
        o = dict(B); L = o[0]; K = o[.82]; B2 = [(t, tilt(L, (0, c, 0), h)) for t, h, c in ((0, (12, 6, 4), 0), (.55, (12, 6, 4), -2), (.90, (11, 5, 4), 0), (1.14, (4, -4, 2), -5), (1.46, (-4, 4, -2), 2))]
        B2 += [(tm(.12), o[.12]), (tm(.27), tilt(o[.27], (0, 4, 0), (0, 12, 0))), (tm(.40), tilt(o[.40], (0, 6, 0), (6, 14, 0))), (tm(.55), o[.55]), (tm(.68), tilt(o[.68], (0, 3, 0), (0, 16, 0)))]   # the head hangs until the work begins
        B2 += [(3.70, tilt(K, (0, 3, 0), (0, 16, 0))), (3.90, tilt(K, (0, -4, 0), (-2, 14, 0), .004)), (4.12, tilt(K, (0, 4, 0), (0, 2, 0), .0)), (tm(.96), o[.96]), (tm(1.12), o[1.12])]
        return B2+[(5.06, tilt(idl, (6, 5, -2), (8, 12, -2))), (5.62, tilt(idl, (6, 7, -2), (8, 13, -3))), (5.80, tilt(idl, (4, 5, -2), (6, 11, -2))), (6.38, tilt(idl, (1, -15, 0), (0, -33, 0))), (6.88, tilt(idl, (-1, -17, 0), (-4, -36, 0))), (7.42, idl), (7.5, idl)]
    def left_(L):
        L0 = L[0][1:]; tw = (('w', tuple(np.array(L0[0][1])+[.015, .018, 0])), L0[1]*R.from_euler('x', 9, degrees=True), None); return [(0, *L0), (.60, *L0), (.72, *tw), (.90, *L0)]+L[:-1]+[(5.02, ('w', (.15, 1.32, .365)), (-.22, .86, .46), (-.28, .30, -.91)), (5.60, ('w', (.135, 1.355, .345)), (-.25, .87, .42), (-.28, .28, -.92)), (5.84, ('w', (.15, 1.31, .355)), (-.24, .82, .52), (-.35, .2, -.91)), (6.38, ('w', tuple(i0['lp']+[.03, -.11, -.07])), i0['lq'], None), (6.92, ('w', tuple(i0['lp']+[.03, -.12, -.08])), i0['lq'], None), (7.42, ('w', tuple(i0['lp'])), i0['lq'], None), (7.5, ('w', tuple(i0['lp'])), i0['lq'], None)]
    a, ts = up_from_ground('rise_grave', T, tm, LG, None, lying(), body_, left_, ((-.41, .085, -.40), (-.16, -.07, .98), (-.98, -.05, -.16))); half = ('relax', 'grip', .3)
    a.relax = {'l': .5*ease(ts, 1.5, 2.0)*(1-ease(ts, 4.2, 4.9))+.35*ease(ts, 4.8, 5.05)*(1-ease(ts, 7.0, 7.4))}
    a.fing = {'l': [(0, 'relax'), (.58, 'relax'), (.68, ('relax', 'fist', .65)), (.86, 'relax'), (1.10, 'relax'), (1.32, 'fist'), (4.7, 'fist'), (5.04, 'open'), (5.32, 'open'), (5.66, 'fist'), (T, 'fist')], 'r': [(0, half), (.74, half), (.84, ('relax', 'grip', .75)), (1.0, half), (1.2, half), (1.42, 'grip'), (T, 'grip')]}
    c = a.solve(False); c.events = dict(steps=a.ev); return c
