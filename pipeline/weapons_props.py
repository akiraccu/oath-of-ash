"""Shields, polearm, flask, spectral blade. WEAPON / SHIELD FRAME (metres)."""
from weapons_lib import *
from weapons_swords import info, nicks, iron, hammered, wrap_leather, emblem, lancet, outline
DEFS = {}
def weapon(f): DEFS[f.__name__] = f; return f

def rivets(pts, r=.0045, h=.0024):
    """dome height field for a list of rivet centres"""
    t = np.asarray(pts, float)
    def f(x, y):
        out = np.zeros_like(x); m = np.zeros_like(x)
        for a, b in t: d = np.hypot(x-a, y-b)/r; out = np.maximum(out, h*np.sqrt(np.clip(1-d*d, 0, 1))); m = np.maximum(m, sstep(1.45, 1.05, d))
        return out, m
    return f
def inset_points(g, inset, spacing): r = g.buffer(-inset).exterior; n = int(r.length/spacing); return [r.interpolate(i/n, normalized=True).coords[0] for i in range(n)]
def slashes(spec):
    """gouges: (x,y,len,deg,width) -> distance-like mask fn returning depth 0..1"""
    def f(x, y):
        o = np.zeros_like(x)
        for cx, cy, l, a, w in spec: c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); u = (x-cx)*c+(y-cy)*s; v = -(x-cx)*s+(y-cy)*c; ww = w*np.sqrt(np.clip(1-(2*u/l)**2, 0, 1)); o = np.maximum(o, np.clip(1-np.abs(v)/np.maximum(ww, 1e-6), 0, 1)*(ww > 0))
        return o
    return f
def shield_straps(zb, leath, met, xh=-.19, sag=0., apex=.058):
    """forearm loop round the origin (forearm runs along X, hand towards -X) and a rolled hand grip at xh"""
    th = np.linspace(0, np.pi, 9); arm = np.stack([0*th, .066*np.cos(th), zb-(apex+zb)*np.sin(th)**.8], 1); ch = [tube('strap', arm, [.0032]*9, [.024]*9, X=lambda t: np.stack([0*t, np.cos(np.pi*t), -np.sin(np.pi*t)], 1), n=6, seg=10, rings=np.linspace(0, 1, 13), detail=lambda q: .0004*nz(q, 90, 3, 3)-.0006*np.exp(-((np.abs(q.P0[..., 0])-.0185)/.0010)**2)*(np.sin(q.t*1400) > -.35), paint=leath, dens=.9)]
    zg = zb-sag; hy = np.array([.066, .060, .046, .02, -.02, -.046, -.060, -.066]); hz = np.array([zg, zg-.018, -.012-sag, -.018-sag, -.018-sag, -.012-sag, zg-.018, zg]); ch.append(tube('grip', np.stack([0*hy+xh, hy, hz], 1), [.016, .014, .0110, .0125, .0125, .0110, .014, .016], [.0034, .0045, .0085, .0125, .0125, .0085, .0045, .0034], X=(1, 0, 0), n=2.4, seg=10, rings=np.linspace(0, 1, 13), detail=lambda q: .0009*np.abs(np.sin(q.t*330))*sstep(.045, .035, np.abs(q.P0[..., 1]))+.0003*nz(q, 90, 3, 3), paint=leath, dens=.9))
    return ch

@weapon
def kshield():
    R = .43; Z0 = .062; half = [(0, .368), (.150, .358), (.272, .330, 1), (.284, .200), (.268, .020), (.205, -.240), (.100, -.465), (0, -.585, 1)]; g0 = poly(crv(half+[(-p[0], *p[1:]) for p in half[-2:0:-1]], 12, True)); g = nicks(g0, [(.281, .135, .011, .7, 5), (-.262, -.045, .008, .7, 0), (.085, .366, .007, .6, 0), (-.150, -.372, .010, .6, 30)]); D = SDF(g); RW = .0235
    bend = lambda P: np.stack([(R+P[..., 2])*np.sin(P[..., 0]/R), P[..., 1], (R+P[..., 2])*np.cos(P[..., 0]/R)-R+Z0], -1)
    z = lambda x, y: .0058+.0036*sstep(RW+.003, RW-.003, D(x, y)); em = emblem(.205); EY = .045; rv = rivets(inset_points(g0, .0118, .062), .0052, .0030); sl = slashes([(.10, .20, .30, 58, .0042), (-.13, .02, .24, 118, .0036), (.02, -.20, .20, 38, .0030), (-.06, .27, .16, 20, .0028), (.15, -.09, .13, 70, .0030)])
    def det(q):
        x, y = q.x, q.y; d = D(x, y); q.m['d'] = d; q.m['rim'] = sstep(RW+.0006, RW-.0006, d); e = em(x, y-EY); q.m['em'] = sstep(-.0006, .0006, e)*(1-q.m['rim']); r, m = rv(x, y); q.m['rv'] = m; s = sl(x, y); q.m['sl'] = s*(1-q.m['rim']); n = nz(q, 22, 4, 5); chip = .62*n+.45*nz(q, 95, 3, 6)+.55*np.clip(s*1.6, 0, 1)+.30*sstep(.030, .0, np.abs(d-RW))+.22*sstep(-.25, -.55, y); q.m['chip'] = sstep(.40, .47, chip)*(1-q.m['em'])*(1-q.m['rim']); w = woodh(x, y, .55, seed=2); q.m['line'] = sstep(.0032, .0022, np.abs(d-.041))
        dome = .0052*np.clip(e/.011, 0, 1)**.55; dents = -.0016*sstep(.35, .8, nz(q, 11, 2, 7)); pl = np.abs(np.mod(x/.098+.5, 1)-.5)*.098; seam = np.exp(-(pl/.0012)**2)
        return q.m['rim']*(dents+hammered(.0004, 45)(q)+r*1.)+(1-q.m['rim'])*(-.0020*q.m['sl']+q.m['em']*(dome+hammered(.0003, 60)(q))+(1-q.m['em'])*(.00035*(1-q.m['chip'])+.0011*w*(.35+.65*q.m['chip'])-.0010*seam)-.0010*np.exp(-((e+.0014)/.0014)**2)*(1-q.m['em'])) 
    met = iron(21, (.40, .39, .385), (.11, .105, .105), rust=.24, wear=1.3, rough=.42); brz = lambda q: bronze(q, (.58, .435, .245), (.13, .095, .062), .40, .28, 7, wear=1.3)
    def paint(q):
        n = nz(q, 9, 4, 31); f = nz(q, 70, 3, 32); base = np.array([.215, .040, .038], f4)*(1+.35*n+.12*f)[..., None]; fade = sstep(.1, .9, .5+.6*nz(q, 5, 4, 33)); base = mix(base, (.235, .110, .095), fade*.45); base = mix(base, (.55, .49, .39), q.m['line']*sstep(.25, .5, .5+.6*f)*.85); cr = cells(np.stack([q.x+.002*f, q.y], -1), .011, 5)[0]; base = base*(1-.28*sstep(.0010, .0002, cr))[..., None]
        pnt = dict(col=base, rough=.58+.12*fade-.05*f, metal=0*n); wd = wood(q, (.205, .150, .108), seed=2, tile=.55); ed = sstep(0, 1, q.m['chip'])*sstep(1, .55, q.m['chip']); r = over(pnt, wd, q.m['chip']); r['col'] = mix(r['col'], (.42, .37, .30), np.clip(ed*2, 0, 1)*.5); r = over(r, wood(q, (.30, .225, .155), seed=3, tile=.4), np.clip(q.m['sl']*1.5, 0, 1))
        gr = sstep(.1, .9, .35+.5*nz(q, 13, 4, 34)+1.0*np.clip(-q.y-.18, 0, 1)); r['col'] = mix(r['col'], (.075, .064, .055), gr*.55); r['rough'] = lerp(r['rough'], .88, gr*.6); r = over(r, brz(q), q.m['em']); r = over(r, met(q), q.m['rim']); cv = cavity(q, .004); r['col'] = r['col']*(1-.45*cv)[..., None]; return r
    rvb = rivets([(0, .066), (0, -.066), (-.19, .066), (-.19, -.066)], .0065, .0028)
    def bdet(q): x, y = q.x, q.y; d = D(x, y); q.m['rim'] = sstep(RW+.0006, RW-.0006, d); w = woodh(x, y, .6, seed=5); pl = np.abs(np.mod(x/.098+.5, 1)-.5)*.098; r, m = rvb(x, y); q.m['rv'] = m; plate = sstep(.0004, -.0004, np.maximum(np.minimum(np.abs(x), np.abs(x+.19))-.021, np.abs(np.abs(y)-.066)-.014)); q.m['pl'] = plate; return q.m['rim']*(hammered(.0004, 45)(q)+rv(x, y)[0]*.6)+(1-q.m['rim'])*(.0020*w-.0024*np.exp(-(pl/.0014)**2)+plate*.0016+r)
    def bpaint(q): r = wood(q, (.185, .138, .102), seed=5, tile=.6); st = sstep(.2, .8, .5+.6*nz(q, 7, 4, 41)); r['col'] = r['col']*(1-.35*st)[..., None]; r = over(r, met(q), np.clip(q.m['rim']+q.m['pl'], 0, 1)); return r
    inset = np.asarray(g0.buffer(-RW-.004).exterior.simplify(.002).coords); ch = xform(bend, slab('board', g, z, step=.036, tol=.0009, bstep=.034, feats=[inset], detail=det, paint=paint, wpaint=met, wdetail=hammered(.0005, 45), bdetail=bdet, bpaint=bpaint, dens=1., wdens=.7))
    # rebuild back with its own material at lower density
    for c in ch:
        if c.name == 'boardB': c.dens = .72
    ch += shield_straps(Z0-.004, lambda q: leather(q, (.150, .095, .065), .62, 1.2, 4), met, sag=.040, apex=.090)
    return dict(groups=[dict(name='kshield', charts=ch, W=2048, H=2048)], ao=.10, info=dict(length=.953, width=.555, grip_len=.10, grip_radius=.0125, offhand_y=0, strap=[0, 0, 0], hand=[-.19, 0, -.055], forearm_dir=[-1, 0, 0], mount=dict(bone='lowerarm_l', q=[.5, -.5, -.5, .5], p=[-.027, .1676, 0]), hit=dict(a=[0, .24, .03], b=[0, -.42, .04], r=.20), trail=dict(base_y=-.50, tip_y=.36), guard_box=dict(center=[0, -.10, .03], size=[.52, .95, .14]), weight_kg=3.8))

@weapon
def bshield():
    CX = -.06; RR = .372; Z0 = .066; pw = .107; circ = sg.Point(0, 0).buffer(RR, 40); r = np.random.default_rng(4)
    dish = lambda P: np.stack([P[..., 0]+CX, P[..., 1], P[..., 2]+Z0-.020-.30*(P[..., 0]**2+P[..., 1]**2)+.02], -1)
    def jag(x0, x1, y0, up, seed, amp=.045):
        q = np.random.default_rng(seed); s_ = 1 if up else -1; pts = []; x = x0; lean = q.uniform(-1, 1)*amp*.9
        while x < x1-.004:   # each splinter: slow rise along the grain, sharp drop
            w = q.uniform(.007, .021); h = amp*(.25+1.7*q.random()**2.2); b = y0+lean*(x-x0)/(x1-x0); pts += [(x, b-s_*amp*.25*q.random()), (min(x+w*q.uniform(.55, .9), x1), b+s_*h)]; x += w
        pts.append((x1, y0+lean)); far = 1. if up else -1.; return poly([(x0, far)]+pts+[(x1, far)])
    gaps = [jag(pw*1.5+.001, pw*2.5, .105, True, 3, .055), jag(-pw*2.5, -pw*1.5-.001, -.135, False, 6, .065), jag(-pw*.5, pw*.5, .300, True, 12, .035)]; slit = [poly([(pw*1.5-.0025, -.20), (pw*1.5+.003, -.18), (pw*1.5+.0035, .10), (pw*1.5-.0025, .126)]), poly([(-pw*1.5-.004, -.16), (-pw*1.5+.0015, -.15), (-pw*1.5+.0015, .05), (-pw*1.5-.003, .02)])]
    g = circ.difference(so.unary_union(gaps+slit)); g = max(g.geoms, key=lambda p: p.area) if hasattr(g, 'geoms') else g; D = SDF(g); z = lambda x, y: .0062-.0012*sstep(.006, 0, D(x, y)); sl = slashes([(.11, .02, .26, 63, .0045), (-.20, .12, .20, 40, .004), (.02, -.24, .22, 12, .004), (.24, -.12, .15, 100, .0036)]); jit = r.random(9)
    old = lambda k: np.array([[.80, .92, .70, 1.0, .82, .95, .76, .9, .8][int(i) % 9] for i in range(9)])
    def planks(q): u = q.x/pw+.5; k = np.floor(u); f = np.abs(u-k-.5)*2; return k, f
    def det(q):
        k, f = planks(q); q.m['k'] = k; off = jit[(k.astype(int)+4) % 9]; w = ph('rough_wood', q.x+off*.7, q.y+off*1.3, .62, 'Displacement')-.5; q.m['w'] = w; s = sl(q.x, q.y); q.m['sl'] = s; r_ = np.hypot(q.x, q.y); d = D(q.x, q.y); brk = sstep(.045, .0, d)*sstep(RR-.004, RR-.03, r_); q.m['brk'] = brk; spl_ = np.abs(np.sin(q.x*900+4*nz(q, 40, 2, 8))); return .0034*w-.0032*sstep(.955, .995, f)+(off-.5)*.0022-.0026*s-.0020*brk*spl_
    iro = iron(33, (.34, .33, .32), (.10, .095, .09), rust=.52, wear=1.0, rough=.52)
    def paint(q, back=False):
        off = jit[(q.m['k'].astype(int)+4) % 9]; r = wood(q, (.215, .175, .140), seed=1, tile=.62, contrast=1.1); r['col'] = r['col']*(.72+.5*off)[..., None]; r_ = np.hypot(q.x, q.y); n = nz(q, 16, 4, 5)
        if not back:
            quad = (q.x*q.y > 0); band = sstep(.004, -.004, np.abs(r_-.305)-.012); m = sstep(.42, .62, .5+.55*n+.35*nz(q, 75, 3, 6)-.9*q.m['w']-.5*q.m['brk']-q.m['sl']); C = np.where(quad[..., None], np.array([.120, .128, .125], f4), np.array([.44, .385, .275], f4)); C = mix(C, (.10, .055, .045), band); r = over(r, dict(col=C*(1+.25*n)[..., None], rough=.80+0*n, metal=0*n), m*.86)
        fr = np.clip(q.m['brk']*1.2+q.m['sl'], 0, 1); r['col'] = mix(r['col'], np.array([.36, .275, .185], f4), fr*.55); dirt = sstep(.1, .9, .3+.55*nz(q, 10, 4, 9)); r['col'] = mix(r['col'], (.070, .060, .050), dirt*.5); r['rough'] = np.clip(r['rough']+.1*dirt, 0, 1); return r
    ch = xform(dish, slab('board', g, z, step=.040, tol=.0007, bstep=.040, detail=det, paint=paint, bpaint=lambda q: paint(q, True), wdetail=lambda q: .0012*np.abs(np.sin(q.s*700+2*nz(q, 60, 2, 2))), wpaint=lambda q: wood(q, (.29, .22, .15), tile=.4, seed=3), wdens=.8))
    for c in ch:
        if c.name == 'boardB': c.dens = .7
    # boss
    ch += xform(lambda P: P+np.array([CX, 0, Z0]), [tube('boss', [[0, 0, v] for v in (.004, .0065, .008, .012, .030, .047, .056, .060, .0665, .0680)], [.104, .1035, .096, .080, .0725, .050, .026, .0125, .0062, .0003], X=(1, 0, 0), seg=24, rings=np.linspace(0, 1, 11), detail=lambda q: hammered(.0007, 40)(q)+rivets([(.0905*np.cos(a), .0905*np.sin(a)) for a in np.arange(8)*np.pi/4+.2], .0058, .0032)(q.P0[..., 0], q.P0[..., 1])[0]-.0045*sstep(.3, .9, nz(q, 14, 2, 77)), paint=iro)])
    # surviving rim pieces: U-profile iron binding, bent away at one end
    def rim(nm, a0, a1, bendout=0.):
        a = np.linspace(np.radians(a0), np.radians(a1), 15); rr = RR+.001+bendout*np.linspace(0, 1, 15)**4; pts = dish(np.stack([rr*np.cos(a), rr*np.sin(a), 0*a+bendout*.8*np.linspace(0, 1, 15)**4], -1)); aa = lambda t: np.stack([np.cos(np.radians(a0+(a1-a0)*t)), np.sin(np.radians(a0+(a1-a0)*t)), 0*t], 1); rad = np.r_[.0002, np.full(13, .0115), .0002]; rb = np.r_[.0002, np.full(13, .0098), .0002]; return tube(nm, pts, rad, rb, X=aa, n=3.5, seg=8, rings=np.r_[0, .012, np.linspace(.08, .92, 13), .988, 1], detail=lambda q: hammered(.0007, 45)(q)+.0022*np.clip(np.sin(q.t*2*np.pi/.052), 0, 1)**8, paint=iro, dens=.8)
    ch += [rim('rimx', 78, 28, .020), rim('rimy', 188, 96, .0), rim('rimz', 352, 268, .014)]
    # iron battens at the back
    for i, y in enumerate((.165, -.165)):
        bg = sg.box(-.300, -.013, .300, .013); BD = SDF(bg); f = (lambda y: lambda P: dish(np.stack([P[..., 0], P[..., 1]+y, P[..., 2]-.0088], -1)))(y); rb = rivets([(v, 0) for v in (-.28, -.17, -.06, .06, .17, .28)], .0058, .003); ch += xform(f, slab(f'bat{i}', bg, lambda x, y: .0024+0*np.asarray(x), step=.06, ky=.4, bstep=.075, detail=(lambda rb: lambda q: hammered(.0005, 45)(q)+rb(q.x, q.y)[0])(rb), paint=iro, wall=None, dens=.6, sides='b'))
    # snapped arrow
    ch += [tube('arrow', [[CX+.155, -.085, Z0-.012], [CX+.163, -.066, Z0+.055], [CX+.168, -.052, Z0+.105]], [.0048, .0046, .0044], seg=7, X=(1, 0, 0), paint=lambda q: wood(q, (.30, .235, .165), tile=.2), detail=None, dens=.7), tube('arrowe', [[CX+.168, -.052, Z0+.105], [CX+.1688, -.0502, Z0+.112], [CX+.170, -.0475, Z0+.121]], [.0044, .0034, .0004], [.0044, .0016, .0003], seg=7, X=(1, 0, 0), paint=lambda q: wood(q, (.42, .34, .24), tile=.1), dens=.7)]
    ch += shield_straps(Z0-.006, lambda q: leather(q, (.125, .092, .070), .75, 1.0, 9), iro, sag=.0)
    return dict(groups=[dict(name='bshield', charts=ch, W=2048, H=1024)], ao=.09, info=dict(length=.744, width=.744, grip_len=.10, grip_radius=.0125, offhand_y=0, strap=[0, 0, 0], hand=[-.19, 0, -.018], forearm_dir=[-1, 0, 0], mount=dict(bone='lowerarm_l', q=[.5, -.5, -.5, .5], p=[.010, .1676, 0]), hit=dict(a=[-.06, .16, .05], b=[-.06, -.16, .05], r=.22), trail=dict(base_y=-.36, tip_y=.36), guard_box=dict(center=[-.06, 0, .05], size=[.74, .74, .12]), weight_kg=3.0))

@weapon
def halberd():
    met = iron(41, (.325, .322, .332), (.082, .079, .085), rust=.12, wear=1.7, rough=.38)
    edge = crv([(.148, 1.262, 1), (.196, 1.185), (.212, 1.090), (.200, .985), (.158, .880, 1)], 14); up = crv([(.0, 1.158, 1), (.052, 1.150), (.096, 1.186), (.148, 1.262, 1)], 9); lo = crv([(.158, .880, 1), (.120, .965), (.066, 1.002), (.030, .985), (.0, .962, 1)], 9); fl = crv([(0, .985, 1), (-.045, 1.000), (-.108, .985), (-.186, .912, 1), (-.168, 1.005), (-.118, 1.070), (-.060, 1.092), (-.034, 1.128, 1), (0, 1.128, 1)], 9)
    axe = poly(np.vstack([up[:-1], edge[:-1], lo[:-1], fl[:-1]])); cut = [sg.Point(.088+.0165*np.cos(a), 1.073+.0165*np.sin(a)).buffer(.0125, 9) for a in (np.pi/2, np.pi/2+2.094, np.pi/2+4.189)]+[sa.rotate(lancet(.0, 0, .0058, .046), -100, origin=(0, 0)), sa.rotate(lancet(.0, 0, .0052, .036), 100, origin=(0, 0))]
    cut[3] = sa.translate(cut[3], .118, 1.078); cut[4] = sa.translate(cut[4], -.056, 1.045); hol = so.unary_union(cut[:3]+[cut[3], cut[4]]); g = axe.difference(hol); g = nicks(g, [(.209, 1.045, .007, .7, 10), (.2045, 1.150, .0045, .6, 0), (.186, .945, .004, .7, 0)]); D = SDF(g); ED = SDF_line(sg.LineString(edge)); FE = SDF_line(sg.LineString(fl[9:-20])); HO = SDF(hol)
    def z(x, y): x = np.asarray(x, float); b = np.interp(np.abs(x), [0, .03, .11, .2], [.0125, .0088, .0052, .0040]); return np.maximum(np.minimum(np.minimum(b, .0003+ED(x, y)*.150), np.where(x < -.02, .0006+FE(x, y)*.42, 1.)), .0002)
    def det(q): d = D(q.x, q.y); q.m['e'] = ED(q.x, q.y); q.m['d'] = d; ho = np.maximum(-HO(q.x, q.y), 0); w_, i_, v_ = cells(np.stack([q.x, q.y], -1), .021, 14); return .00030*((v_**2).sum(-1)/.0105**2-.5)*sstep(.036, .044, q.m['e'])+.00012*nz(q, 60, 3, 5)-.0010*np.exp(-((q.m['e']-.034)/.0012)**2)+.0011*np.exp(-((ho-.0035)/.0014)**2)-.0009*np.exp(-((ho-.0072)/.0011)**2)-.0008*np.exp(-((q.m['e']-.040)/.0009)**2)
    def paint(q): e = sstep(.0085, .0015, q.m['e']+.003*nz(q, 45, 3, 3)) if 'e' in q.m else 0*q.s; r = met(q); dg = sstep(.036, .030, q.m['e'] if 'e' in q.m else 1+0*e); r['col'] = mix(r['col'], (.40, .395, .395), dg*.55); r['rough'] = lerp(r['rough'], .34, dg*.5); r['col'] = mix(r['col'], (.60, .59, .58), e*.95); r['rough'] = lerp(r['rough'], .27, e*.8); bl = sstep(.35, .7, nz(q, 17, 4, 77)+.25*nz(q, 90, 3, 78))*sstep(.09, .02, q.m['e'] if 'e' in q.m else 1+0*e)*.6; r = over(r, dict(col=np.array([.085, .022, .018], f4)*(1+0*e)[..., None], rough=.42, metal=.1), bl); return r
    ch = slab('axe', g, z, step=.017, tol=.0006, bstep=.017, detail=det, paint=paint, wpaint=met, wdetail=hammered(.0003, 50), dens=1.25)
    y = np.array([1.085, 1.105, 1.135, 1.150, 1.24, 1.36, 1.43, 1.455]); w = np.array([.0145, .0150, .0165, .0225, .0185, .0110, .0045, 0]); yy = np.linspace(y[0], y[-1], 40); sp = outline(yy, spl(yy, y, w)); SD = SDF(sp); sz = lambda x, y_: np.maximum(np.minimum(.0105*np.interp(y_, [1.1, 1.2, 1.455], [1.1, 1, .5]), SD(x, y_)*.62), .0002)
    ch += slab('spike', sp, sz, step=.012, tol=.0004, ky=2.6, feats=[[(0, 1.09), (0, 1.44)]], detail=lambda q: (q.m.update(e=np.maximum(SD(q.x, q.y), 0)), hammered(.0003, 50)(q)-.0007*np.exp(-((q.m['e']-.0062)/.0008)**2))[1], paint=paint, wall=False, dens=1.25)
    ch.append(tube('socket', [[0, v, 0] for v in (.915, .918, .930, .945, .952, .965, 1.045, 1.125, 1.140, 1.150, 1.160, 1.168)], [.0175, .0215, .0225, .0215, .0195, .0190, .0188, .0190, .0225, .0230, .0200, .0100], [.0165, .0205, .0215, .0205, .0185, .0180, .0178, .0180, .0205, .0210, .0180, .0090], n=3.2, seg=16, rings=np.linspace(0, 1, 13), detail=lambda q: hammered(.0004, 50)(q)+rivets([(0, .985), (0, 1.02), (0, 1.075), (0, 1.11)], .0048, .0026)(q.P0[..., 0], q.P0[..., 1])[0], paint=met, dens=1.15))
    for s_ in (1, -1):  # langets on the flats of the shaft
        lg = poly([(-.0085, .925), (.0085, .925), (.0085, .640), (0, .615), (-.0085, .640)]); f = (lambda s_: lambda P: np.stack([s_*P[..., 0], P[..., 1], s_*(P[..., 2]+.0148)], -1))(s_); rv = rivets([(0, v) for v in (.655, .72, .79, .86)], .0046, .0026); ch += xform(f, slab(f'lang{s_}', lg, lambda x, y_: .0022+0*np.asarray(x), step=.03, ky=2, bstep=.08, detail=(lambda rv: lambda q: hammered(.0004, 50)(q)+rv(q.x, q.y)[0])(rv), paint=met, wpaint=met, sides='f', dens=.95))
    wr = lambda y_: np.clip(sstep(-.092, -.088, y_)*sstep(.092, .088, y_)+sstep(-.655, -.651, y_)*sstep(-.445, -.449, y_), 0, 1)
    def sd(q): y_ = q.P0[..., 1]; m = wr(y_); q.m['m'] = m; saw = np.mod(y_*62+q.s/q.chart.Lc, 1); q.m['g'] = sstep(.80, .99, np.abs(saw-.5)*2)*m; return m*(.0014*(1-q.m['g'])+.0002*nz(q, 120, 3, 2))+(1-m)*(.0010*woodh(q.s, q.t, .5, seed=4)-.0008*sstep(.35, .7, nz(q, (60, 7, 60), 3, 12)))
    def spt(q): r = wood(q, (.130, .098, .076), .58, 4, .5); l = leather(q, (.175, .092, .066), .60, 1.3, 8); l['col'] = l['col']*(1-.6*q.m['g'])[..., None]; return over(r, l, q.m['m'])
    sy = np.array([-.815, -.40, 0, .45, .93]); ch.append(tube('shaft', np.stack([0*sy, sy, 0*sy], 1), [.0162, .0170, .0172, .0168, .0164], [.0148, .0155, .0157, .0153, .0149], n=2.8, seg=14, rings=np.linspace(0, 1, 12), detail=sd, paint=spt, dens=.95))
    ch.append(tube('butt', [[0, v, 0] for v in (-.8500, -.8480, -.8300, -.8120, -.8060, -.7800, -.7750, -.7650, -.7620)], [.0004, .0030, .0105, .0165, .0205, .0200, .0215, .0212, .0172], [.0004, .0030, .0098, .0155, .0192, .0188, .0202, .0200, .0158], n=2.8, seg=14, rings=np.linspace(0, 1, 10), detail=hammered(.0004, 50), paint=met))
    return dict(groups=[dict(name='halberd', charts=ch, W=2048, H=1024)], ao=.05, info=info(2.305, 1.10, .0165, -.55, [.10, .95, 0], [.05, 1.36, 0], .11, .90, 1.44, 3.6))

@weapon
def flask():
    ys = np.array([-.0935, -.0930, -.0880, -.0740, -.0560, -.0380, -.0240, -.0130, .000, .030, .0420, .0465, .0500, .0520]); rr = np.array([.0004, .0150, .0255, .0365, .0400, .0350, .0225, .0145, .0125, .0125, .0135, .0170, .0170, .0130]); C = lambda y: np.stack([0*y, y, 0*y], 1); R = lambda y: np.interp(y, ys, rr); met = iron(51, (.33, .32, .31), (.075, .07, .07), rust=.16, wear=1.4, rough=.42); brz = lambda q: bronze(q, (.56, .41, .23), (.12, .085, .055), .40, .2, 9)
    glass = tube('glass', C(ys[:-1]), rr[:-1], seg=24, rings=np.linspace(0, 1, 22))
    ye = np.array([-.0905, -.0900, -.0855, -.0730, -.0560, -.0400, -.0310, -.0285, -.0280]); em = tube('ember', C(ye), np.array([.0004, .0135, .0232, .0338, .0372, .0330, .0270, .0230, .0004]), seg=20, rings=np.linspace(0, 1, 14))
    def ep(q): P = q.P0; w = np.stack([nz(q, 24, 3, 1), nz(q, 24, 3, 2), nz(q, 24, 3, 3)], -1)*.014; a = fbm(P+w, (42, 26, 42), 5, 4); v = np.abs(a); fil = np.exp(-(v/.085)**2); up = sstep(-.095, -.028, P[..., 1]); sp = sstep(.0022, .0008, np.linalg.norm(cells(P, .0085, 6)[2], axis=-1)); e = np.clip((.075+.62*fil**1.6*(1.1-.5*up)+.16*(.5+.5*nz(q, 13, 2, 5))**2+.9*sp)*(1-.5*sstep(-.040, -.028, P[..., 1])), .02, 1); return dict(col=lerp(np.array([.20, .030, .010], f4), np.array([.80, .36, .10], f4), e[..., None]), rough=.4+0*e, metal=0*e, emit=e)
    em.paint = ep; ch = []
    for k in range(4):
        a = k*np.pi/2+np.pi/4; yv = np.array([-.0945, -.0880, -.0740, -.0560, -.0380, -.0240, -.0130, -.0080]); rv = R(yv)+np.array([.0010, .0018, .0016, .0016, .0016, .0018, .0020, .0020]); rv[0] = .0150; ch.append(tube(f'rib{k}', np.stack([rv*np.cos(a), yv, rv*np.sin(a)], 1), [.0018]*8, [.0034, .0032, .0028, .0026, .0028, .0030, .0034, .0036], X=(np.cos(a), .0, np.sin(a)), n=3, seg=6, rings=np.linspace(0, 1, 11), detail=hammered(.00018, 170), paint=met, dens=1.))
    ch.append(tube('foot', C(np.array([-.0965, -.0963, -.0945, -.0915, -.0885, -.0880])), [.0004, .0185, .0215, .0225, .0245, .0225], seg=20, detail=hammered(.0002, 150), paint=met)); ch.append(tube('belt', C(np.array([-.0600, -.0596, -.0560, -.0524, -.0520])), [.0395, .0422, .0426, .0422, .0392], seg=24, detail=lambda q: hammered(.00018, 160)(q)+.0009*np.clip(np.sin(np.arctan2(q.P0[..., 2], q.P0[..., 0])*12), 0, 1)**4-.0006*np.exp(-((np.abs(q.P0[..., 1]+.056)-.0024)/.0004)**2), paint=brz))
    ch.append(tube('collar', C(np.array([-.0150, -.0146, -.0115, -.0075, -.0070])), [.0155, .0178, .0185, .0160, .0135], seg=18, detail=hammered(.0002, 150), paint=brz)); nk = tube('wrap', C(np.array([-.0080, -.004, .012, .034, .0400])), [.0138, .0146, .0142, .0142, .0134], seg=18, rings=np.linspace(0, 1, 8), detail=wrap_leather(210, .0008, 1, False), paint=None); nk.paint = lambda q: (lambda r: {**r, 'col': r['col']*(1-.5*q.m['groove'])[..., None]})(leather(q, (.150, .088, .060), .62, 1.2, 3)); ch.append(nk)
    ch.append(tube('lip', C(np.array([.0385, .0390, .0425, .0470, .0505, .0510])), [.0132, .0160, .0178, .0186, .0176, .0118], seg=20, detail=lambda q: hammered(.0002, 150)(q)-.0007*np.exp(-((q.P0[..., 1]-.0447)/.0006)**2), paint=met)); ch.append(tube('cork', C(np.array([.0480, .0520, .0580, .0620, .0635, .0638])), [.0112, .0114, .0122, .0120, .0095, .0003], seg=16, detail=lambda q: .0005*nz(q, 320, 3, 2)-.0009*sstep(.45, .7, nz(q, 260, 2, 3)), paint=lambda q: wood(q, (.26, .175, .110), .85, 3, .12)))
    mg = dict(pbrMetallicRoughness=dict(baseColorFactor=[.16, .045, .015, .20], metallicFactor=0., roughnessFactor=.06), alphaMode='BLEND', doubleSided=False)
    return dict(groups=[dict(name='metal', charts=ch, W=1024, H=512, sfx=''), dict(name='ember', charts=[em], W=512, H=256, sfx='2', emissive=[1., .24, .035], estr=3.6), dict(name='glass', charts=[glass], W=0, H=0, uv=lambda c: (c.st-c.lo)/(c.hi-c.lo), material=mg)], ao=.02, info=dict(length=.160, grip_len=.05, grip_radius=.0142, offhand_y=0, mouth=[0, .064, 0], bulb=dict(center=[0, -.056, 0], r=.040), hit=dict(a=[0, -.056, 0], b=[0, .05, 0], r=.04), trail=dict(base_y=-.09, tip_y=.064), weight_kg=.45))

@weapon
def specblade():
    """ring-of-swords projectile: UV.x = across (0.5 = centre line), UV.y = 0 at the tip .. 1 at the pommel; COLOR_0 = (edge 0..1, length 0..1, hilt mask, 1)"""
    YB, YT = -.30, 1.30; y = np.linspace(.115, YT, 60); w = spl(y, [.115, .17, .24, .40, .80, 1.10, 1.24, YT], [.020, .024, .036, .031, .029, .024, .0125, 0]); g = outline(y, w).difference(sa.translate(lancet(0, 0, .0062, .185), 0, .215)); D = SDF(g); z = lambda x, y_: np.maximum(np.minimum(.0085*np.interp(y_, [.1, YT], [1, .55]), D(x, y_)*.30), 0)
    ch = slab('blade', g, z, step=.016, tol=.0005, ky=4., bstep=.016, feats=[[(0, .13), (0, .205)], [(0, .41), (0, 1.28)]], wall=False); wg = []
    for s_ in (1, -1):
        for k, (a, L_, W_) in enumerate(((4, .235, .036), (20, .225, .034), (37, .190, .031), (56, .140, .027))):
            t = np.linspace(0, 1, 13); c = .20*L_*t**2; gg = poly(np.vstack([np.stack([t*L_, c+W_*spl(t, [0, .3, .75, 1], [.35, .46, .28, 0])], 1), np.stack([t*L_, c-W_*spl(t, [0, .3, .75, 1], [.35, .54, .40, 0])], 1)[::-1][1:-1]])); GD = SDF(gg); ca, sa_ = np.cos(np.radians(a)), np.sin(np.radians(a)); f = (lambda s_, ca, sa_, k: lambda P: np.stack([s_*(.012+P[..., 0]*ca-P[..., 1]*sa_), .085+.012*k+P[..., 0]*sa_+P[..., 1]*ca, P[..., 2]*s_], -1))(s_, ca, sa_, k); wg += xform(f, slab(f'w{k}{"p" if s_ > 0 else "n"}', gg, (lambda GD: lambda x, y_: np.maximum(np.minimum(.0060, GD(x, y_)*.45), 0))(GD), step=.022, tol=.0008, ky=1., bstep=.034, wall=False))
    C = lambda v: [[0, a, 0] for a in v]; wg += [tube('hub', C((.045, .060, .095, .125, .150)), [.0135, .024, .028, .021, .004], [.012, .017, .019, .014, .003], seg=8), tube('grip', C((-.215, -.09, .05)), [.0125, .0150, .0135], [.0110, .0130, .0120], seg=8), tube('pom', C((-.300, -.255, -.228, -.210)), [.0004, .0165, .0215, .0125], [.0004, .0145, .0185, .0110], seg=8)]
    uv = lambda c: np.stack([.5+c.P[:, 0]/.50, 1-(c.P[:, 1]-YB)/(YT-YB)], 1)
    def color(c):
        hilt = not c.name.startswith('blade'); r = np.stack([np.abs(c.P[:, 2])], 1)[:, 0]; e = 1-np.clip(r/max(np.abs(c.P[:, 2]).max(), 1e-6), 0, 1) if not c.name.startswith(('hub', 'grip', 'pom')) else 1-np.abs(c.N[:, 2]); return np.stack([e, (c.P[:, 1]-YB)/(YT-YB), 0*e+hilt, 0*e+1], 1)
    m = dict(pbrMetallicRoughness=dict(baseColorFactor=[1., .52, .20, .55], metallicFactor=0., roughnessFactor=.35), emissiveFactor=[1., .36, .09], extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=1.4)), alphaMode='BLEND', doubleSided=True)
    return dict(groups=[dict(name='specblade', charts=ch+wg, W=0, H=0, uv=uv, color=color, material=m)], ao=.1, info=info(1.60, .25, .015, -.12, [0, .20, 0], [0, 1.27, 0], .06, .15, 1.30, 0.))
