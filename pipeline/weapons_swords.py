"""Blades of OATH OF ASH. All coordinates in the WEAPON FRAME (metres)."""
from weapons_lib import *
DEFS = {}
def weapon(f): DEFS[f.__name__] = f; return f
def info(length, grip_len, r, off, a, b, hr, base, tip, kg, **k):
    return dict(length=length, grip_len=grip_len, grip_radius=r, offhand_y=off, hit=dict(a=a, b=b, r=hr), trail=dict(base_y=base, tip_y=tip), weight_kg=kg, **k)
def outline(y, wl, wr=None):
    """polygon from half widths per y (right side up, left side down); last width 0 = point"""
    wr = wl if wr is None else wr; r = np.stack([wr, y], 1); l = np.stack([-np.asarray(wl), y], 1)[::-1]; p = np.vstack([r, l[1:] if wl[-1] == 0 else l]); return poly(p)
def nicks(g, spec):
    """bite wedge/scallop chips out of a polygon. spec: (x,y,size,aspect,rot)"""
    cut = []
    for x, y, sz, asp, rot in spec:
        r = np.random.default_rng(int(abs(x*7919+y*104729)*1e4) % 2**31); a = np.linspace(0, 2*np.pi, 9, endpoint=False); rr = sz*(.72+.5*r.random(9)); cut.append(sa.rotate(poly(np.stack([np.cos(a)*rr, np.sin(a)*rr*asp], 1)), rot, origin=(0, 0)).buffer(0)); cut[-1] = sa.translate(cut[-1], x, y)
    q = g.difference(so.unary_union(cut)); return max(q.geoms, key=lambda p: p.area) if hasattr(q, 'geoms') else q

def wrap_leather(turns_per_m, ridge=.0009, lay=1, seam=True, risers=()):
    """grip detail: leather over a cord binding, helical ridges"""
    def d(q):
        L_ = q.chart.Lc; th = q.s/L_; y = q.P0[..., 1]; ph_ = (y*turns_per_m+lay*th); saw = np.abs(np.mod(ph_, 1)-.5)*2; h = ridge*(1-sstep(.55, 1., saw)*1.)-ridge
        h = h+.00025*nz(q, 60, 3, 2)+.00012*nz(q, 260, 2, 4)
        if seam: d_ = np.abs(np.mod(th-.25+.5, 1)-.5)*L_; h = h-.0004*np.exp(-(d_/.0011)**2)+.0002*np.exp(-((d_-.0024)/.0009)**2)
        for r in risers: h = h+.0016*np.exp(-((y-r)/.0035)**2)
        q.m['groove'] = sstep(.6, .98, saw); return h
    return d

@weapon
def longsword():
    Y0, LB = .07, .825; v = np.linspace(0, 1, 90); w = spl(v, [0, .3, .6, .85, .95, .985, 1], [.0272, .0246, .0208, .0158, .0098, .0052, 0]); g0 = outline(Y0-.012+v*(LB+.012), w)
    g = nicks(g0, [(.0258, .318, .0042, .55, 14), (.0252, .331, .0018, .6, 0), (.0229, .548, .0050, .5, -18), (-.0240, .452, .0034, .6, -15), (-.0186, .688, .0042, .5, 20), (-.0180, .702, .0016, .7, 0), (.0172, .742, .0020, .6, 0)])
    D = SDF(g); W = lambda y: np.interp(y, Y0-.012+v*(LB+.012), w); fe = Y0+LB*.64
    def z(x, y):
        x = np.asarray(x, float); y = np.asarray(y, float); d = np.maximum(D(x, y), 0); u = np.abs(x)/np.maximum(W(y), 1e-4); T = np.interp(y, [Y0, Y0+LB*.6, Y0+LB], [.0031, .0024, .0017]); f = sstep(fe-.05, fe+.03, y)
        body = lerp(T*(1-.35*np.clip(u, 0, 1.2)**2.5), T*1.12*(1-.62*np.clip(u, 0, 1.2)), f); hw = .0073*np.sqrt(np.clip((fe-y)/.05, 0, 1)); fd = .00145*np.sqrt(np.clip(1-(np.abs(x)/np.maximum(hw, 1e-5))**2, 0, 1))*(hw > 1e-4)
        return np.maximum(smin(body-fd, .40*d+.0002, .0006), 0)
    tx = [TextSDF('+ LVX · IN · CINERE · MANET +', 'UncialAntiqua-Regular.ttf', .0112), TextSDF('+ IVRAMENTVM · ARDET +', 'UncialAntiqua-Regular.ttf', .0112)]
    def det(q):
        t = tx[0] if 'F' in q.name else tx[1]; e = t(q.t-.315, -q.s-.0002); q.m['txt'] = sstep(-.00022, .00012, e); q.m['d'] = D(q.x, q.y); pit = nz(q, 420, 2, 8); q.m['pit'] = sstep(.52, .8, pit*.8+.55*nz(q, 30, 3, 9))
        return -.00055*q.m['txt']-.00022*q.m['pit']+.00006*nz(q, 90, 3, 3)
    def paint(q):
        e = sstep(.0032, .0005, q.m['d']+.0012*nz(q, 70, 3, 21)); r = steel(q, (.56, .56, .565), (.215, .21, .21), .33, wear=.7, grime=.8, rust=.10, seed=1, edge=e*.85); ful = sstep(.0076, .0062, np.abs(q.x))*(q.y < fe)
        r['col'] = r['col']*(1-.42*ful*(1-.6*q.m['txt']))[..., None]; r['rough'] = r['rough']+.12*ful
        soot = sstep(.30, .02, q.y-Y0+.05*nz(q, 14, 4, 40))*.55; r['col'] = r['col']*(1-soot)[..., None]; r['rough'] = r['rough']+.15*soot
        br = q.m['txt']*sstep(.40, .62, .5+.6*nz(q, 55, 3, 14)); r = over(r, dict(col=np.array([.62, .47, .27], f4)*np.ones_like(r['col']), rough=.33+0*br, metal=1+0*br), br); dk = q.m['txt']*(1-br); r['col'] = r['col']*(1-.75*dk)[..., None]; r['rough'] = lerp(r['rough'], .85, dk)
        r['col'] = mix(r['col'], (.15, .10, .07), q.m['pit']*.6); r['rough'] = lerp(r['rough'], .85, q.m['pit']*.7); return r
    ch = slab('blade', g, z, step=.0068, tol=.0004, ky=3.2, wall=False, feats=[[(0, Y0), (0, Y0+LB-.012)], [(.0076, Y0), (.0076, fe-.03)], [(-.0076, Y0), (-.0076, fe-.03)]], bstep=.0075, detail=det, paint=paint, dens=1.)
    met = lambda q: steel(q, (.40, .39, .385), (.12, .115, .11), .40, wear=1.35, grime=.9, rust=.24, seed=3)
    ham = lambda q: .00016*nz(q, 130, 2, 5)+.00007*nz(q, 420, 2, 6)
    # guard: gently forward-swept quillons ending in split, flattened terminals
    xs = np.array([-.118, -.1165, -.108, -.098, -.088, -.07, -.045, -.02, 0, .02, .045, .07, .088, .098, .108, .1165, .118]); ax = np.abs(xs)/.118; cy = .067+.021*ax**2.6
    a = np.array([.0002, .0078, .0126, .0106, .0066, .0056, .0064, .0082, .0092, .0082, .0064, .0056, .0066, .0106, .0126, .0078, .0002]); b = np.array([.0002, .0040, .0052, .0058, .0056, .0055, .0062, .0078, .0088, .0078, .0062, .0055, .0056, .0058, .0052, .0040, .0002])
    def gdet(q):
        x = np.abs(q.P0[..., 0]); h = ham(q)
        for c in (.0905, .0245): h = h+.0011*np.exp(-((x-c)/.0016)**2)-.0007*np.exp(-((x-c-.0032)/.0011)**2)-.0007*np.exp(-((x-c+.0032)/.0011)**2)
        return h-.0012*np.exp(-((q.P0[..., 1]-(.067+.021*(x/.118)**2.6))/.0014)**2)*sstep(.097, .102, x)
    ch.append(tube('guard', np.stack([xs, cy, 0*xs], 1), a, b, X=(0, 1, 0), n=2.6, seg=18, rings=np.interp(np.r_[-.118, -.1165, -.112, -.106, -.098, -.092, -.088, -.07, -.045, -.0245, -.012, .012, .0245, .045, .07, .088, .092, .098, .106, .112, .1165, .118], xs, np.linspace(0, 1, 17)), detail=gdet, paint=met, dens=1.15))
    eg = poly(crv([(0, .1125, 1), (.0085, .094), (.0125, .076, 1), (.0135, .058, 1), (0, .0535), (-.0135, .058, 1), (-.0125, .076, 1), (-.0085, .094)], 7, True)); ED = SDF(eg); ez = lambda x, y: np.minimum(.0066+.0075*np.clip(ED(x, y)/.004, 0, 1)**.6, .0118+0*np.asarray(x))-.0022*sstep(.09, .112, y)
    fl = SDF(poly(crv([(0, .1000, 1), (.0040, .0880), (.0022, .0800), (.0062, .0760), (.0040, .0665), (0, .0630), (-.0040, .0665), (-.0062, .0760), (-.0022, .0800), (-.0040, .0880)], 8, True)))
    def edet(q): f = fl(q.x, q.y); q.m['f'] = sstep(-.0003, .0003, f); d = ED(q.x, q.y); return ham(q)-.0009*q.m['f']+.0005*np.exp(-((d-.0021)/.0006)**2)
    def epaint(q): r = met(q); k = sstep(.2, .5, .5+.5*nz(q, 70, 3, 1))*q.m.get('f', 0*q.s); return over(r, bronze(q, (.62, .47, .26), rough=.36), k)
    ch += slab('ecu', eg, ez, step=.0055, tol=.00015, detail=edet, paint=epaint, wpaint=met, dens=1.6)
    gy = np.array([-.086, -.05, -.012, .02, .06]); G = tube('grip', np.stack([0*gy, gy, 0*gy], 1), [.0135, .0146, .0166, .0158, .0148], [.0112, .0122, .0138, .0132, .0124], n=2.25, seg=24, rings=np.linspace(0, 1, 13), detail=wrap_leather(150, .0008, 1, True, (-.074, -.013, .049)), dens=1.25, paint=None)
    def gp(q): r = leather(q, (.150, .088, .060), .60, 1.25, 1); gv = q.m['groove']; r['col'] = r['col']*(1-.5*gv)[..., None]; return r
    G.paint = gp; ch.append(G)
    # wheel pommel with the flame-sword device
    py = -.112; pg = sg.Point(0, py).buffer(.0255, 28); PD = SDF(pg); em = emblem(.0165)
    def pz(x, y): r = np.hypot(x, np.asarray(y)-py); return np.interp(r, [0, .0142, .0156, .0172, .0205, .0235, .0255], [.0102, .0102, .0128, .0134, .0118, .0092, .0070])
    def pdet(q): e = em(q.x, q.y-py); q.m['e'] = sstep(-.0002, .0002, e); return ham(q)+.0011*q.m['e']
    def pp(q): r = met(q); return over(r, bronze(q, (.60, .45, .25), rough=.36, wear=1.3), sstep(.1, .5, .45+.6*nz(q, 60, 3, 1))*q.m.get('e', 0*q.s))
    ch += slab('pom', pg, pz, step=.0058, tol=.00012, detail=pdet, paint=pp, wpaint=met, wdetail=lambda q: ham(q)-.0010*np.exp(-(q.t/.0016)**2), dens=1.6)
    ch.append(tube('neck', [[0, -.081, 0], [0, -.086, 0], [0, -.0905, 0]], [.0148, .0172, .0150], [.0124, .0142, .0120], seg=22, detail=ham, paint=met)); ch.append(tube('peen', [[0, -.1350, 0], [0, -.1395, 0], [0, -.1435, 0], [0, -.1480, 0], [0, -.1500, 0]], [.0095, .0080, .0088, .0062, .0001], seg=16, detail=ham, paint=met))
    return dict(groups=[dict(name='longsword', charts=ch, W=2048, H=1024)], ao=.03, info=info(1.045, .14, .0148, -.075, [0, .10, 0], [0, .87, 0], .035, .16, .885, 1.5))

def emblem(R):
    """device of the order: an upright sword inside a flame. SDF in a circle of radius R"""
    k = R/1.; half = [(0, -.92, 1), (.42, -.72), (.66, -.30), (.60, .06), (.74, .42, 1), (.50, .16), (.40, .50), (.46, .86, 1), (.22, .52), (.16, .74), (0, 1.0, 1)]; pts = half+[(-x, y, *c) for x, y, *c in half[-2:0:-1]]; fl = poly(crv(pts, 10, True))
    inn = [(0, -.70, 1), (.26, -.52), (.42, -.20), (.30, .10), (.22, .34, 1), (.13, .10), (.12, -.2)]; hole = poly(crv(inn, 8, True)); fl = fl.difference(hole.buffer(.0)).difference(mirror(hole))
    sw = so.unary_union([poly([(-.075, -.35), (.075, -.35), (.055, .62), (0, .80), (-.055, .62)]), sg.box(-.34, -.42, .34, -.31), sg.box(-.05, -.70, .05, -.35), sg.Point(0, -.76).buffer(.10)])
    g = sa.scale(fl.difference(sw.buffer(.07)).union(sw), k, k, origin=(0, 0)); return SDF(g if g.is_valid else g.buffer(0))

def iron(seed=0, base=(.36, .35, .345), dark=(.10, .096, .094), rust=.3, wear=1.3, rough=.45, **k): return lambda q: steel(q, base, dark, rough, wear=wear, grime=.95, rust=rust, seed=seed, **k)
def hammered(a=.0003, f=60): return lambda q: a*nz(q, f, 3, 5)+a*.35*nz(q, f*5, 2, 6)

@weapon
def claymore():
    Y0, YT = .10, 1.41; ys = np.array([Y0, .16, .235, .262, .285, .33, .60, .95, 1.17, 1.27, 1.345, 1.392, 1.41]); wr = np.array([.036, .0345, .0355, .086, .060, .0600, .0630, .0690, .0745, .0700, .0480, .0190, 0]); wl = np.array([.036, .0345, .0355, .086, .060, .0600, .0620, .0660, .0690, .0590, .0350, .0120, 0])
    R = crv([(a, b, int(b in (.262,))) for a, b in zip(wr, ys)], 8); Lf = crv([(-a, b, int(b in (.262,))) for a, b in zip(wl, ys)], 8); g0 = poly(np.vstack([R, Lf[::-1][1:]]))
    g = nicks(g0, [(.0655, .470, .016, .8, 25), (.0660, .497, .008, .6, 0), (.0715, .800, .026, .62, -14), (.0720, .842, .010, .8, 0), (.0745, 1.055, .012, .55, 30), (-.0650, .435, .011, .6, 10), (-.0690, .700, .021, .75, 18), (-.0690, .735, .008, .7, 0), (-.0725, 1.035, .013, .6, -20), (.0740, 1.205, .015, .75, -30), (.0705, 1.238, .006, .7, 0), (-.0530, 1.292, .016, .6, 28), (.0635, .615, .0045, .6, 0), (.0740, .940, .0050, .7, 0), (-.0655, .56, .0045, .6, 0), (-.0705, .90, .0040, .6, 0), (-.0700, 1.17, .0060, .8, 0), (.0275, 1.392, .013, .7, 40)])
    D0 = SDF(g0); D = SDF(g); fe = .80
    def z(x, y):
        x = np.asarray(x, float); y = np.asarray(y, float); d0 = np.maximum(D0(x, y), 0); d = np.maximum(D(x, y), 0); T = np.interp(y, [.1, .3, 1.0, 1.41], [.0072, .0066, .0050, .0038]); ric = sstep(.27, .235, y)
        body = smin(T+0*x, .0012+d0*lerp(.205, .75, ric), .0010); hw = .0155*np.sqrt(np.clip((fe-y)/.09, 0, 1))*sstep(.245, .30, y); body = body-.0021*np.sqrt(np.clip(1-(x/np.maximum(hw, 1e-5))**2, 0, 1))*(hw > 1e-3)
        return np.maximum(smin(body, .0002+d*.62, .0008), 0)
    tx = TextSDF('HIC · IACET · NEMO', 'UnifrakturCook-Bold.ttf', .0235); arch = SDF(lancet(0, .150, .0185, .072).buffer(0)); cr = SDF(so.unary_union([sg.box(-.0022, .160, .0022, .206), sg.box(-.0085, .186, .0085, .1905)]))
    def det(q):
        q.m['d'] = D(q.x, q.y); q.m['d0'] = D0(q.x, q.y); h = .00042*nz(q, 34, 3, 3)+.00012*nz(q, 210, 3, 4); wn, wi, wv = cells(np.stack([q.x, q.y], -1), .016, 4); flat = sstep(.018, .026, q.m['d0']); h = h+flat*.00035*((wv**2).sum(-1)/.008**2-.5)
        e = tx(q.t-.52, -q.s); q.m['txt'] = sstep(-.0003, .0002, e); h = h-.0010*q.m['txt']
        a = arch(q.x, q.y); c = cr(q.x, q.y); q.m['cr'] = sstep(-.0002, .0003, c); h = h-.0014*sstep(0, .0012, a)+.0013*q.m['cr']
        pit = .5*nz(q, 260, 3, 8)+.75*nz(q, 24, 3, 9); q.m['pit'] = sstep(.34, .72, pit); return h-.0006*q.m['pit']
    def paint(q):
        dn = q.m['d']+.0022*nz(q, 55, 3, 21); e = sstep(.0042, .0004, dn)*.95; bev = sstep(.026, .014, q.m['d0']); r = steel(q, (.43, .425, .42), (.115, .11, .108), .43, wear=.9, grime=.95, rust=.27, seed=4, edge=np.maximum(e, bev*.18), scr=1.6)
        chip = sstep(.0035, .0005, q.m['d'])*sstep(.002, .006, q.m['d0']); r['col'] = mix(r['col'], (.62, .61, .60), chip*.8); r['rough'] = lerp(r['rough'], .3, chip*.7)
        r = over(r, rust_layer(q, 7), q.m['pit']*.85); dk = np.clip(q.m['txt']+sstep(.35, .9, arch(q.x, q.y)*600)*.45*(1-q.m['cr']), 0, 1); r['col'] = r['col']*(1-.60*dk)[..., None]; r['rough'] = lerp(r['rough'], .88, dk)
        soil = sstep(.62, .22, q.y+.16*nz(q, 9, 4, 50))*sstep(-.2, 1.1, .5+.6*nz(q, 90, 4, 51))*.55; r = over(r, dict(col=np.array([.150, .132, .105], f4)*(1+.4*nz(q, 120, 2, 52))[..., None], rough=.95, metal=0), soil); return r
    ch = slab('blade', g, z, step=.0125, tol=.0007, ky=2.6, wall=False, feats=[[(0, .30), (0, 1.38)], [(.0155, .31), (.0155, .72)], [(-.0155, .31), (-.0155, .72)], [(.030, .30), (.034, 1.16), (0, 1.375)], [(-.030, .30), (-.034, 1.16), (0, 1.375)]], bstep=.013, detail=det, paint=paint)
    met = iron(6, rust=.34)
    # forged V guard, square iron bars ending in grave crosses
    half = [(0, .078, 1), (.030, .078, 1), (.054, .086, 1), (.128, .118, 1), (.134, .104, 1), (.158, .110, 1), (.156, .1235, 1), (.180, .132, 1), (.172, .1555, 1), (.149, .148, 1), (.142, .161, 1), (.120, .152, 1), (.1245, .1395, 1), (.050, .112, 1), (.036, .126, 1), (0, .136, 1)]
    gg = poly([(x, y) for x, y, _ in half]+[(-x, y) for x, y, _ in half[::-1][1:-1]]); GD = SDF(gg); GT = lambda x: np.interp(np.abs(x), [0, .036, .05, .12, .18], [.0215, .0205, .0125, .0100, .0095]); gz = lambda x, y: np.maximum(np.minimum(GT(x), GT(x)*.42+np.maximum(GD(x, y), 0)*1.05), .0005)
    skul = SDF(skull_shape(0, .1055, .0215)); eyes = SDF(skull_eyes(0, .1055, .0215)); rim = SDF(sg.Point(0, .1055).buffer(.0262))
    def gdet(q): h = hammered(.0004, 55)(q); s_ = skul(q.x, q.y); q.m['e'] = sstep(-.0002, .0003, eyes(q.x, q.y)); return h-.0030*sstep(0, .002, rim(q.x, q.y))+.0062*np.sqrt(np.clip(1-(1-np.clip(s_/.0115, 0, 1))**2, 0, 1))-.0034*q.m['e']
    def gpaint(q): r = met(q); k = q.m.get('e', 0*q.s); r['col'] = r['col']*(1-.85*k)[..., None]; r['rough'] = lerp(r['rough'], .95, k); return r
    ch += slab('guard', gg, gz, step=.0125, tol=.0004, detail=gdet, paint=gpaint, wpaint=met, wdetail=hammered(.0004, 55), dens=1.15)
    gy = np.array([-.275, -.19, -.105, -.10, -.02, .08]); G = tube('grip', np.stack([0*gy, gy, 0*gy], 1), [.0160, .0182, .0176, .0176, .0186, .0176], [.0136, .0156, .0152, .0152, .0160, .0150], n=2.3, seg=20, rings=[0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1], detail=wrap_leather(92, .0016, 1, False), dens=1.05, paint=None)
    def gp(q): r = leather(q, (.115, .082, .062), .70, 1.3, 2); cl = ph('fabric_leather_02', q.s, q.t, .2).mean(-1); r['col'] = r['col']*(1-.55*q.m['groove'])[..., None]*(.72+.8*cl)[..., None]; return r
    G.paint = gp; ch.append(G)
    ch.append(tube('ring', [[0, y, 0] for y in (-.116, -.113, -.105, -.097, -.094)], [.0186, .0218, .0228, .0218, .0186], [.0162, .0194, .0204, .0194, .0162], n=2.3, seg=18, detail=lambda q: hammered(.0003)(q)-.0008*np.exp(-((q.P0[..., 1]+.105)/.0016)**2), paint=met))
    ch.append(tube('col', [[0, y, 0] for y in (-.286, -.283, -.274, -.268)], [.0165, .0212, .0212, .0170], [.0142, .0186, .0186, .0146], n=2.3, seg=18, detail=hammered(.0003), paint=met))
    # coffin pommel
    pg = poly([(-.0165, -.280), (.0165, -.280), (.0290, -.302), (.0190, -.3400), (-.0190, -.3400), (-.0290, -.302)]); PD = SDF(pg); pz = lambda x, y: np.minimum(.0185+0*np.asarray(x), .0085+np.maximum(PD(x, y), 0)*1.25); pc = SDF(so.unary_union([sg.box(-.0026, -.333, .0026, -.289), sg.box(-.0115, -.3045, .0115, -.2995)]))
    def pdet(q): d = PD(q.x, q.y); return hammered(.0003)(q)+.0016*sstep(-.0003, .0005, pc(q.x, q.y))-.0012*np.exp(-((d-.0088)/.0007)**2)
    ch += slab('pom', pg, pz, step=.010, tol=.0003, feats=[list(sg.Polygon(pg.buffer(-.008)).exterior.coords)], detail=pdet, paint=met, wpaint=met, wdetail=hammered(.0003), dens=1.35)
    return dict(groups=[dict(name='claymore', charts=ch, W=2048, H=1024)], ao=.05, info=info(1.75, .355, .0178, -.19, [0, .30, 0], [0, 1.37, 0], .07, .42, 1.40, 4.6))

def lancet(cx, y0, hw, h, cusp=0.):
    """pointed gothic window: half width hw, total height h"""
    r = hw*(3.1 if cusp else 2.1); ya = y0+h-np.sqrt(max(r*r-(r-hw)**2, 1e-9)); a = np.linspace(0, np.arccos((r-hw)/r), 10); R_ = np.stack([cx+hw-r+r*np.cos(a), ya+r*np.sin(a)], 1); L_ = np.stack([2*cx-R_[:, 0], R_[:, 1]], 1)[::-1]; g = poly(np.vstack([[(cx-hw, y0), (cx+hw, y0)], R_, L_[1:]]))
    if cusp: g = g.difference(so.unary_union([poly([(cx+s*hw*1.2, ya+hw*1.10), (cx+s*hw*(1-cusp), ya+hw*.62), (cx+s*hw*1.2, ya+hw*.20)]) for s in (-1, 1)]))
    return max(g.geoms, key=lambda p: p.area) if hasattr(g, 'geoms') else g
def skull_shape(x, y, r): return sa.translate(so.unary_union([sg.Point(0, .18*r).buffer(.78*r, 16), sg.box(-.42*r, -.95*r, .42*r, 0).buffer(.08*r)]), x, y)
def skull_eyes(x, y, r): return sa.translate(so.unary_union([sg.Point(-.33*r, .02*r).buffer(.21*r), sg.Point(.33*r, .02*r).buffer(.21*r), poly([(-.10*r, -.40*r), (.10*r, -.40*r), (0, -.16*r)]), *[sg.box(k*.17*r-.02*r, -.98*r, k*.17*r+.02*r, -.62*r) for k in (-2, -1, 0, 1, 2)]]), x, y)

@weapon
def katana():
    XC = lambda y: .035*y-np.asarray(y)**2/8.4; Y0, YT = .058, .838; YK = YT-.040; Wd = lambda y: np.interp(y, [Y0, .3, .7, YT], [.0315, .0288, .0248, .0232])
    y = np.linspace(Y0-.01, YT, 120); sp = np.stack([XC(y)-.5*Wd(y), y], 1); ye = np.concatenate([np.linspace(Y0-.01, YK, 90), YK+(YT-YK)*np.sin(np.linspace(0, np.pi/2, 26)[1:])]); f = np.clip((ye-YK)/(YT-YK), 0, 1); ed = np.stack([XC(ye)-.5*Wd(ye)+Wd(ye)*(1-f**1.9), ye], 1); ed[-1] = sp[-1]
    g = poly(np.vstack([ed, sp[::-1][1:]])); eL = sg.LineString(ed); ET = SDF_line(eL); SPL = SDF_line(sg.LineString(sp)); TH = .0037
    def z(x, y): d = ET(x, y); s = SPL(x, y); t = np.interp(y, [Y0, YT], [1, .78]); return np.maximum(np.minimum(np.minimum(TH*t+0*d, d*.178), (.0024+s*.15)*t), 0)
    mei = TextSDF('夕霧', 'YujiSyuku-Regular.ttf', .0135, 160, True)
    def det(q):
        q.m['d'] = ET(q.x, q.y); q.m['s'] = SPL(q.x, q.y); m = mei(q.x-(XC(q.y)-.0030), q.y-.150) if 'F' in q.name else -1+0*q.s; q.m['mei'] = sstep(-.0002, .00012, m); return -.0006*q.m['mei']+.000018*nz(q, 160, 2, 3)
    def paint(q):
        d, s, yy = q.m['d'], q.m['s'], q.t; per = .031+.007*np.sin(yy*23); w1 = np.abs(np.sin(np.pi*yy/per+.8*np.sin(yy*31))); lim = .0068+.0042*w1**1.6+.0016*nz(q, 60, 3, 5)+.0011*nz(q, 190, 2, 6)
        ha = sstep(.0009, -.0009, d-lim); nioi = np.exp(-((d-lim)/.0010)**2); mist = np.exp(-np.maximum(d-lim, 0)/.0038)*sstep(-.2, .9, .4+nz(q, (60, 22, 60), 4, 8)); flat = z(q.x, q.y); shin = sstep(.0150, .0162, d)
        jh = fbm(np.stack([q.x*3, q.y*.35, 0*q.x], -1), 190, 3, 12); C = np.array([.30, .315, .345], f4)*(1+.10*jh)[..., None]; C = mix(C, (.25, .262, .29), shin*.8); C = mix(C, (.60, .62, .65), ha*.80); C = mix(C, (.80, .83, .87), np.clip(nioi*.75+mist*.38, 0, 1)); R = .30+.03*jh; R = lerp(R, .25, shin); R = lerp(R, .40, ha); R = lerp(R, .46, np.clip(nioi*.7+mist*.4, 0, 1))
        sc_ = scratches(q, 90, (.004, .03), 3, 90)*.5; C = C*(1+.3*sc_)[..., None]; R = R+.06*sc_; cl = sstep(.55, .95, .5+.7*nz(q, 26, 4, 30))*.35; C = C*(1-.45*cl)[..., None]; R = R+.18*cl; e = sstep(.0007, .0001, d); C = mix(C, (.86, .87, .88), e); mk = q.m['mei']; C = C*(1-.8*mk)[..., None]; R = lerp(R, .8, mk)
        return dict(col=C, rough=R, metal=1-.5*mk)
    def spine(q): n = nz(q, 40, 3, 2); return dict(col=np.array([.24, .25, .275], f4)*(1+.15*n)[..., None], rough=.24+.05*n, metal=1+0*n)
    sl = [(float(XC(v)-.5*Wd(v)+.0101), float(v)) for v in np.linspace(Y0, YK+.004, 26)]
    ch = slab('blade', g, z, step=.0085, tol=.00025, ky=3.4, feats=[sl, [(float(XC(YK)-.5*Wd(YK)+.0101), YK+.004), (float(XC(YK)+.5*Wd(YK)-.001), YK)]], bstep=.008, detail=det, paint=paint, wpaint=spine)
    XX = lambda ys: np.stack([XC(np.asarray(ys)), ys, 0*np.asarray(ys)], 1); gold = lambda q: bronze(q, (.60, .45, .22), (.16, .11, .06), .36, .12, 4, wear=1.); shak = lambda q: steel(q, (.20, .20, .215), (.05, .05, .056), .38, wear=1.2, grime=.8, rust=.08, seed=8)
    ch.append(tube('habaki', XX([.054, .058, .078, .0855, .0862]), [.0172, .0172, .0166, .0163, .0150], [.0054, .0054, .0049, .0046, .0030], n=5, seg=20, detail=lambda q: .00016*np.sin((q.P0[..., 1]*2.2+np.abs(q.P0[..., 0])*.9)*2600)*sstep(.062, .064, q.P0[..., 1]), paint=gold))
    # tsuba: four lobed iron guard, moon and mist openwork
    th = np.linspace(0, 2*np.pi, 96, endpoint=False); rr = .0385+.0022*np.cos(4*th); tg = poly(np.stack([rr*np.cos(th), rr*np.sin(th)*.97], 1)); moon = sg.Point(-.004, .0215).buffer(.0088, 20).difference(sg.Point(-.0005, .0235).buffer(.0080, 20)); bars = [sa.translate(sg.LineString([(-l, 0), (l, 0)]).buffer(.00165, 8), x, yv) for x, yv, l in ((.006, -.0185, .0100), (-.007, -.0235, .0095), (.009, -.0282, .0068), (.0185, .0205, .0055))]
    ob = sg.Point(0, 0).buffer(.0085, 12); hitsu = [sa.translate(sa.scale(ob, .55, 1.0), sx*.0258, 0) for sx in (-1, 1)]; tg = tg.difference(so.unary_union([moon, *bars, *hitsu])); TD = SDF(tg); OD = SDF(sg.Polygon(tg.exterior)); tz = lambda x, y: np.minimum(np.where(OD(x, y) < .0034, .0031, .0024), .0013+np.maximum(TD(x, y), 0)*1.1)
    tet = lambda q: steel(q, (.27, .265, .27), (.075, .07, .07), .48, wear=1.25, grime=.9, rust=.20, seed=9); tdet = lambda q: .00016*nz(q, 170, 3, 2)
    ts = slab('tsuba', tg, tz, step=.0062, tol=.0002, detail=tdet, paint=tet, wpaint=tet, dens=1.5); M = lambda P: np.stack([P[..., 0]+XC(.0515), P[..., 2]+.0515, -P[..., 1]], -1); ch += xform(M, ts)
    ch.append(tube('seppa', XX([.0540, .0542, .0556, .0558]), [.0150, .0196, .0196, .0150], [.0080, .0128, .0128, .0080], n=2.4, seg=20, paint=gold, detail=None, dens=.7)); ch.append(tube('seppb', XX([.0460, .0462, .0487, .0489]), [.0150, .0200, .0200, .0150], [.0080, .0132, .0132, .0080], n=2.4, seg=20, paint=gold, dens=.7))
    # tsuka: black silk ito in diamonds over ray skin
    ky = np.array([-.198, -.14, -.075, -.01, .038]); G = tube('tsuka', XX(ky), [.0170, .0162, .0158, .0166, .0178], [.0122, .0114, .0111, .0116, .0126], n=2.35, seg=22, rings=np.linspace(0, 1, 13), dens=1.6); per = .0177
    def td(q):
        Lc = G.Lc; fs = np.mod(q.s/Lc+.25, 1.); fd = np.abs(np.mod(fs*2+.5, 1)-.5)*Lc/2   # distance along the girth from the centre line of a face
        # find which phase is the face centre (z axis): use geometry instead
        P = q.P0; nx = np.abs(P[..., 0]-XC(P[..., 1])); a = np.arctan2(nx/.0165, np.abs(P[..., 2])/.0118); fd = a*.0145; side = (P[..., 2] > 0)*.5; yy = P[..., 1]/per+side*0; k = np.floor(yy); v = (yy-k-.5)*per
        di = 1-(fd/.0086+np.abs(v)/.0064); q.m['same'] = sstep(-.02, .10, di); band = sstep(.0, -.34, di); h = .0017*band
        gr = np.exp(-(v/.00065)**2)*sstep(.0080, .0100, fd); h = h-.0009*gr; q.m['gr'] = gr; X_ = np.abs(np.abs(v)-per/2); tw = np.exp(-(X_/.0032)**2-(fd/.0040)**2); h = h+.0011*tw; sg_ = np.where(np.mod(k, 2) > 0, 1, -1)*np.sign(P[..., 0]-XC(P[..., 1])); dia = (v*np.sign(v)*0+(np.abs(v)-per/2)*sg_); fold = np.exp(-((dia*.7-fd*.0)/.0007)**2)*tw; h = h-.0006*fold
        st = np.sin((v*np.sign(P[..., 0])*sg_+fd)*5200); q.m['st'] = st*band; h = h+.00007*st*band
        w, i, vv = cells(P*[1, 1, 1], .0019, 3); h = h+(1-band)*.0005*np.sqrt(np.clip(1-(vv**2).sum(-1)/.0011**2, 0, 1)); q.m['nod'] = sstep(.0002, .0005, w)
        mk = np.minimum(np.abs(P[..., 1]+.045), np.abs(P[..., 1]+.128)); q.m['men'] = sstep(.019, .016, mk)*sstep(.0052, .0042, fd); h = h+q.m['men']*(1-band)*(.0011+.0004*np.sin(P[..., 1]*900)); return h
    def tp(q):
        n = nz(q, 45, 3, 5); same = np.array([.60, .55, .45], f4)*(.62+.45*q.m['nod']+.12*n)[..., None]; sk = dict(col=same, rough=.55+.1*n, metal=0*n); cv = cavity(q, .0012); ew = edge_wear(q, .0012, .9); C = np.array([.052, .055, .072], f4)*(1+.35*q.m['st']+.4*n)[..., None]; C = mix(C, (.150, .145, .155), ew*.55); C = C*(1-.6*q.m['gr'])[..., None]
        r = over(dict(col=C, rough=.70-.12*ew, metal=0*n), sk, q.m['same']); g_ = gold(q); r = over(r, g_, q.m['same']*q.m['men']); r['col'] = r['col']*(1-.6*cv)[..., None]; return r
    G.detail = td; G.paint = tp; ch.append(G)
    ch.append(tube('fuchi', XX([.0345, .0350, .0400, .0465, .0470]), [.0170, .0188, .0194, .0197, .0170], [.0120, .0136, .0140, .0143, .0120], n=2.4, seg=20, detail=lambda q: .0005*np.exp(-((q.P0[..., 1]-.0372)/.0008)**2)+.0005*np.exp(-((q.P0[..., 1]-.0443)/.0008)**2)+.0001*nz(q, 200, 2, 3), paint=shak))
    ch.append(tube('kashira', XX([-.2125, -.2120, -.2080, -.2000, -.1925, -.1920]), [.0001, .0100, .0165, .0186, .0188, .0172], [.0001, .0070, .0118, .0138, .0140, .0124], n=2.5, seg=20, detail=lambda q: .0005*np.exp(-((q.P0[..., 1]+.1955)/.0008)**2)+.0001*nz(q, 200, 2, 3), paint=shak))
    return dict(groups=[dict(name='katana', charts=ch, W=2048, H=1024)], ao=.025, info=info(1.05, .245, .0165, -.135, [float(XC(.10)+.004), .10, 0], [float(XC(.82)), .82, 0], .035, .22, .835, 1.2, curve=[.035, -1/8.4]))

@weapon
def bonesword():
    Y0, YT = .055, .775; v = np.linspace(0, 1, 60); w = spl(v, [0, .4, .75, 1], [.0245, .0228, .0196, .0172]); g0 = outline(Y0-.01+v*(YT-Y0+.01), w); g0 = g0.difference(poly([(-.03, .688), (-.006, .712), (.003, .735), (.012, .742), (.030, .762), (.03, .80), (-.03, .80)]))
    r = np.random.default_rng(11); sp = [(sx*np.interp(y, Y0+v*(YT-Y0), w)*1.03, y, .0022+.0062*r.random()**2.2, .5+.5*r.random(), r.normal()*25) for sx in (-1, 1) for y in np.sort(r.uniform(.10, .70, 11))]; g = nicks(g0, sp+[(.0240, .352, .0105, .7, 20), (-.0225, .515, .0090, .6, -25)]); D = SDF(g); fe = .50
    def z(x, y): x = np.asarray(x, float); d = np.maximum(D(x, y), 0); T = np.interp(y, [Y0, YT], [.0030, .0021]); hw = .0062*np.sqrt(np.clip((fe-np.asarray(y))/.05, 0, 1)); return np.maximum(smin(T-.0012*np.sqrt(np.clip(1-(x/np.maximum(hw, 1e-5))**2, 0, 1))*(hw > 1e-4), .0002+.36*d, .0006), 0)
    def det(q): q.m['d'] = D(q.x, q.y); p = .55*nz(q, 190, 4, 8)+.7*nz(q, 26, 3, 9); q.m['pit'] = sstep(.05, .6, p); return -.0010*q.m['pit']+.00035*nz(q, 60, 4, 2)-.0004*sstep(.35, .7, nz(q, 480, 2, 5))
    def rusty(seed, amt=.72, ed=0.):
        def f(q):
            r = steel(q, (.40, .39, .38), (.13, .12, .115), .5, wear=.8, grime=.9, rust=0, seed=seed, edge=None if not ed else sstep(.0026, .0003, q.m['d']+.0014*nz(q, 80, 3, 4))*ed); n = nz(q, 20, 5, seed+2)
            m = sstep(1-amt-.15, 1-amt+.2, .5+.6*n+.25*q.m.get('pit', 0*n)+.3*r['cav'])*(1-.75*r['wear']); return over(r, rust_layer(q, seed, tone=.66), m)
        return f
    ch = slab('blade', g, z, step=.0075, tol=.0004, ky=2.6, wall=False, split=[.40], feats=[[(0, .07), (0, .70)]], bstep=.009, detail=det, paint=rusty(1, .68, .75)); ph_ = lambda q: .0006*nz(q, 90, 4, 3)-.0005*sstep(.1, .6, nz(q, 210, 3, 6))
    xs = np.array([-.088, -.087, -.076, -.05, -.02, 0, .02, .05, .068, .0705]); cy = np.array([.0565, .0565, .0560, .0540, .0520, .0515, .0520, .0500, .0440, .0430]); ch.append(tube('guard', np.stack([xs, cy, .010*(xs/.09)**2], 1), [.0001, .0066, .0076, .0062, .0068, .0074, .0068, .0062, .0070, .0001], [.0001, .0052, .0058, .0056, .0066, .0078, .0066, .0056, .0052, .0001], X=(0, 1, 0), n=3.2, seg=12, rings=np.linspace(0, 1, 13), detail=ph_, paint=rusty(3, .74)))
    gy = np.array([-.060, -.03, 0, .025, .046]); G = tube('grip', np.stack([0*gy, gy, 0*gy], 1), [.0122, .0140, .0146, .0142, .0134], [.0100, .0116, .0122, .0118, .0110], n=2.3, seg=20, rings=np.linspace(0, 1, 10), dens=1.1)
    def gd(q): y = q.P0[..., 1]; th = q.s/G.Lc; m = sstep(-.004, .002, y+.012+.006*nz(q, 50, 2, 3)); saw = np.mod(y*74+th, 1); rag = .0015*sstep(0, .25, saw)*sstep(1, .82, saw)+.0003*nz(q, 170, 3, 5); q.m['rag'] = m; q.m['saw'] = saw; wd = .0005*(woodh(q.s, q.t, .22)); return rag*m+wd*(1-m)-.0007*(1-m)
    def gp(q): f = ph('fabric_leather_02', q.s, q.t, .1).mean(-1); n = nz(q, 40, 3, 7); rg = dict(col=np.array([.235, .200, .155], f4)*(.55+1.0*f+.35*n)[..., None]*(.55+.45*sstep(0, .3, q.m['saw']))[..., None], rough=.92+0*n, metal=0*n); return over(wood(q, (.17, .125, .09), tile=.25, seed=2), rg, q.m['rag'])
    G.detail = gd; G.paint = gp; ch.append(G)
    ch.append(tube('pom', [[0, y, 0] for y in (-.1030, -.1025, -.0960, -.0840, -.0720, -.0620, -.0585)], [.0001, .0085, .0195, .0250, .0205, .0130, .0120], [.0001, .0075, .0130, .0150, .0130, .0108, .0100], n=2.1, seg=22, rings=np.linspace(0, 1, 13), detail=ph_, paint=rusty(5, .74)))
    return dict(groups=[dict(name='bonesword', charts=ch, W=1024, H=1024)], ao=.03, info=info(.865, .105, .0135, -.075, [0, .09, 0], [0, .74, 0], .035, .18, .755, 1.2))

# ------------------------------------------------------------------ REQUIEM
def feather(L_, W_, bend=.0, tipc=.35, broken=None):
    """blade-like flight feather along +x, root at 0"""
    t = np.linspace(0, 1, 15); up = W_*spl(t, [0, .12, .4, .72, .9, 1], [.26, .40, .46, .33, .13, 0]); dn = W_*spl(t, [0, .12, .4, .72, .9, 1], [.26, .42, .54, .47, .24, 0]); c = bend*L_*t**2; g = poly(np.vstack([np.stack([t*L_, c+up], 1), np.stack([t*L_, c-dn], 1)[::-1][1:-1]]))
    if broken: b = broken*L_; k = np.array([(-1, -W_*2), (b, -W_*2), (b+.018, -W_*.45), (b-.022, -W_*.12), (b+.012, W_*.10), (b-.012, W_*.40), (b+.02, W_*3), (-1, W_*3)]); g = g.intersection(poly(k)); g = max(g.geoms, key=lambda p: p.area) if hasattr(g, 'geoms') else g
    return g, (lambda x: bend*L_*np.clip(np.asarray(x)/L_, 0, 1)**2)

def requiem_shape():
    edge = [(.085, .30, 1), (.085, .40), (.090, .455), (.150, .520), (.262, .665, 1), (.205, .700), (.176, .770, 1), (.224, .885, 1), (.176, .925), (.152, 1.00), (.154, 1.22), (.170, 1.52), (.180, 1.80), (.170, 2.05), (.128, 2.28), (.030, 2.47, 1)]
    spine = [(.030, 2.47, 1), (-.020, 2.315), (-.052, 2.150, 1), (-.092, 2.175, 1), (-.098, 1.95), (-.100, 1.70), (-.108, 1.395, 1), (-.160, 1.560, 1), (-.150, 1.34), (-.134, 1.085, 1), (-.206, 1.315, 1), (-.192, 1.06), (-.152, .800, 1), (-.258, 1.035, 1), (-.226, .765), (-.150, .565), (-.088, .455), (-.085, .40), (-.085, .30, 1)]
    g = poly(np.vstack([crv(edge, 14), crv(spine, 12)[1:-1]])); g = nicks(g, [(.182, 1.655, .020, .7, 15), (.176, 1.985, .013, .6, -20), (.161, 1.365, .009, .7, 0), (-.103, 1.86, .010, .6, 0), (.110, 2.335, .012, .7, 30)])
    # gothic openwork
    H = []; rc = (-.004, .672); H += [sg.Point(rc[0]+.0580*np.cos(a), rc[1]+.0580*np.sin(a)).buffer(.0192, 10) for a in np.arange(8)*np.pi/4+np.pi/8]; H.append(sg.Point(*rc).buffer(.0275, 14))
    H += [lancet(-.045, .785, .0300, .310, .34), lancet(.037, .785, .0300, .310, .34)]; qf = so.unary_union([sg.Point(-.004+.0190*np.cos(a), 1.142+.0190*np.sin(a)).buffer(.0178, 8) for a in np.arange(4)*np.pi/2+np.pi/4]); H.append(qf)
    H.append(lancet(-.004, 1.205, .0240, .325, .34)); f = lambda cx, cy, l, w, r: sa.translate(sa.rotate(poly(crv([(0, -l/2, 1), (w/2, -l*.05), (0, l/2, 1), (-w/2, -l*.05)], 7, True)), r, origin=(0, 0)), cx, cy)
    H += [f(-.178, .800, .200, .030, 14), f(-.166, 1.105, .175, .025, 9), f(.190, .628, .088, .022, -52)]
    return g, so.unary_union(H)

def fissure(seed, a, b, amp, n=9, br=0, blen=.12, side=None):
    """jagged lightning polyline a->b with branches: list of (LineString, width scale)"""
    r = np.random.default_rng(seed); a = np.array(a, float); b = np.array(b, float); p = [a, b]
    amp_ = amp
    for _ in range(5):
        q = [p[0]]
        for u, v in zip(p[:-1], p[1:]): d = v-u; m = (u+v)/2+np.array([-d[1], d[0]])/max(np.linalg.norm(d), 1e-9)*r.normal()*amp_; q += [m, v]
        p = q; amp_ *= .52
    out = [(sg.LineString(p), 1.)]; P_ = np.array(p)
    for k in range(br):
        i = int(len(P_)*(k+.5+.3*r.normal())/br); i = min(max(i, 1), len(P_)-2); d = P_[i+1]-P_[i-1]; d /= np.linalg.norm(d); s_ = side if side else r.choice([-1, 1]); th = np.radians(r.uniform(28, 62))*s_; e = np.array([d[0]*np.cos(th)-d[1]*np.sin(th), d[0]*np.sin(th)+d[1]*np.cos(th)]); l = blen*r.uniform(.5, 1.25)
        out += [(ls, w*.62) for ls, w in fissure(seed*31+k+1, P_[i], P_[i]+e*l, amp*.55, br=0 if blen < .06 else 2, blen=blen*.45)]
    return out

@weapon
def requiem():
    g0, holes = requiem_shape(); g = g0.difference(holes); g = max(g.geoms, key=lambda p: p.area) if hasattr(g, 'geoms') else g
    OUT = SDF(sg.Polygon(g.exterior)); HO = SDF(holes)
    # iron "cathedral" frame over the glass: everything around the openwork + buttress fins, ending in a flamboyant arch
    frame = poly(crv([(.30, .20, 1), (.30, .72), (.235, .92), (.150, .985, 1), (.108, 1.08), (.094, 1.25), (.062, 1.42), (.050, 1.56), (-.004, 1.835, 1), (-.056, 1.58), (-.080, 1.60, 1), (-.30, 1.62, 1), (-.30, .20, 1)], 12, True)); FR = SDF(frame)
    cr = []
    for sd, a, b, amp, br, bl, side in ((3, (-.004, 1.50), (.045, 2.40), .028, 8, .125, None), (8, (.020, 1.52), (.165, 1.86), .020, 4, .08, None), (12, (.075, 1.05), (.168, 1.62), .020, 5, .07, -1), (17, (-.02, 1.75), (-.090, 2.06), .016, 3, .06, None), (23, (.045, 1.95), (.160, 2.12), .016, 3, .05, None), (29, (.085, .97), (.150, 1.18), .012, 2, .05, None)): cr += fissure(sd, a, b, amp, br=br, blen=bl, side=side)
    big = SDF_line([l for l, w in cr if w > .9]); med = SDF_line([l for l, w in cr if .5 < w <= .9]); sml = SDF_line([l for l, w in cr if w <= .5])
    T = lambda y: np.interp(y, [.3, .5, 1.2, 1.8, 2.47], [.030, .027, .0245, .019, .010])
    def z(x, y):
        x = np.asarray(x, float); y = np.asarray(y, float); d = np.maximum(OUT(x, y), 0); sd = sstep(-.02, .05, x); ric = sstep(.50, .44, y); up = sstep(1.0, 1.35, y); slope = lerp(lerp(.62, .50, up), lerp(.42, .235, up), sd); slope = lerp(slope, 1.6, ric); body = smin(T(y), .0008+d*slope, .003)
        ridge = 1-.10*np.clip(np.abs(x-.01)/.1, 0, 1)**2; h = np.maximum(-HO(x, y), 0); return np.maximum(np.minimum(body*ridge, .0125+h*.95), .0003)*1.
    ts = TextSDF('REQVIEM · AETERNAM', 'UncialAntiqua-Regular.ttf', .0200); tw = lambda q: sstep(-.0004, .0004, ts(q.t-.905, -(q.s-(-.0985 if 'B' in q.name else .0985))))*q.m['fr']
    bl = [lancet(-.118, .860, .0135, .150), lancet(-.112, 1.045, .0100, .120), lancet(-.069, 1.240, .0110, .135), lancet(.054, 1.240, .0110, .135), lancet(-.066, 1.405, .0075, .100), lancet(-.050, .455, .0145, .085), lancet(0, .455, .0145, .098), lancet(.050, .455, .0145, .085)]
    bl += [sg.Point(x, y).buffer(r, 10) for x, y, r in ((-.118, 1.030, .0085), (-.092, 1.375, .0075), (-.004, 1.578, .010), (-.004, 1.612, .0075), (-.004, 1.640, .0055), (.150, .760, .011), (.150, .728, .008))]; BLD = SDF(so.unary_union(bl)); RC = (-.004, .672)
    fins = SDF_line([sg.LineString(crv(p, 10)) for p in ([(-.150, .600), (-.215, .800), (-.250, .995)], [(-.150, .900), (-.180, 1.110), (-.201, 1.285)], [(-.128, 1.200), (-.143, 1.360), (-.157, 1.530)], [(.120, .545), (.180, .605), (.245, .655)])])
    def relief(q):
        d, ho = q.m['d'], q.m['ho']; b = BLD(q.x, q.y); q.m['bl'] = sstep(-.0003, .0008, b); h = -.0030*sstep(0, .0025, b)+.0012*np.exp(-((b+.0026)/.0012)**2)
        h = h+.0018*np.exp(-((d-.0135)/.0026)**2)-.0014*np.exp(-((d-.0195)/.0016)**2); r = np.hypot(q.x-RC[0], q.y-RC[1]); a = np.arctan2(q.y-RC[1], q.x-RC[0]); vs = np.abs(np.mod(a*24/2/np.pi, 1)-.5)*2; ring = sstep(.0905, .0925, r)*sstep(.1165, .1145, r)*(d > .012)
        h = h+.0020*ring*(1-.9*sstep(.90, .985, vs))-.0016*np.exp(-((r-.1195)/.0014)**2)*(d > .012); f = fins(q.x, q.y); g_ = np.exp(-(f/.0022)**2); out_ = sstep(.120, .145, np.abs(q.x))*(ho > .008); barb = sstep(.86, .97, np.sin((q.y+np.abs(f)*1.3)*330)); q.m['gild'] = np.maximum(np.exp(-((b+.0026)/.0018)**2), ring*sstep(.86, .97, vs)*.6)
        h = h+(.0020*g_-.0013*barb*sstep(.004, .010, f)*sstep(.050, .035, f)*sstep(.020, .026, d))*out_; q.m['bb'] = barb*sstep(.004, .010, f)*sstep(.050, .035, f)*sstep(.020, .026, d)*out_; return h
    def masks(q):
        x, y = q.x, q.y; q.m['d'] = np.maximum(OUT(x, y), 0); q.m['ho'] = np.maximum(-HO(x, y), 0); fr = FR(x, y); q.m['fr'] = sstep(-.0012, .0012, fr); q.m['fe'] = fr
        jit = .6+.7*(nz(q, 16, 3, 71)*.5+.5); fade = np.interp(y, [.9, 1.3, 2.2, 2.47], [1, 1, .8, .45]); q.m['w'] = [(big(x, y), .0052*jit*fade), (med(x, y), .0030*jit*fade), (sml(x, y), .0016*jit)]
        cw, ci, cv = cells(np.stack([x+.012*nz(q, 26, 3, 81), y+.012*nz(q, 26, 3, 82)], -1), .046, 21); near = np.exp(-np.minimum(q.m['w'][0][0], q.m['w'][1][0]*1.3)/.030); q.m['w'].append((cw, .0011*sstep(.45, .85, near+.35*nz(q, 11, 3, 83))+1e-6))
        return x, y
    def det(q):
        x, y = masks(q); gl = 1-q.m['fr']; p2 = np.stack([x+.010*nz(q, 9, 2, 61), y*.72+.012*nz(q, 9, 2, 62)], -1); w1, i1, v1 = cells(p2, .092, 31); w2, i2, v2 = cells(p2*1.0+.3, .030, 32); bev = sstep(.085, .02, q.m['d']); scoop = .0026*((v1**2).sum(-1)/.046**2-.6)+.0010*bev*((v2**2).sum(-1)/.015**2-.6)+.000045*np.sin(np.linalg.norm(v1, axis=-1)*620+2.6*nz(q, 26, 3, 63))*sstep(.012, .045, np.linalg.norm(v1, axis=-1))*sstep(.05, .6, nz(q, 11, 2, 64))
        cut = 0; q.m['core'] = 0*x; q.m['glow'] = 0*x
        for (d, w), am in zip(q.m['w'], (1, .9, .75, .55)): c = sstep(w, w*.35, d); cut = np.maximum(cut, c*np.minimum(w*1.1, .0045)); q.m['core'] = np.maximum(q.m['core'], c*am); q.m['glow'] = np.maximum(q.m['glow'], am*np.exp(-np.maximum(d-w*.4, 0)/(w*2.1+.0015)))
        for k in ('core', 'glow'): q.m[k] = q.m[k]*gl
        # frame: raised iron with a bevelled rim, moulded tracery, hammer marks
        rim = np.exp(-((q.m['fe']-.0085)/.0022)**2); mould = -.0016*np.exp(-((q.m['ho']-.0075)/.0016)**2)*sstep(.0, .002, q.m['ho']); ir = .0042*sstep(-.001, .0032, q.m['fe'])+.0016*rim+mould+hammered(.00040, 30)(q)+relief(q); th = tw(q); q.m['txt'] = th; return scoop*gl*sstep(0, .006, q.m['d'])-cut*gl+ir*q.m['fr']-.0016*th
    blk = iron(12, (.205, .200, .204), (.034, .032, .036), rust=.07, wear=1.3, rough=.40)
    def paint(q):
        n = nz(q, 13, 4, 91); d = q.m['d']; C = np.array([.030, .028, .034], f4)*(1+.6*n)[..., None]; R = .23+.10*np.clip(n, -.5, 1)+.12*sstep(.3, .8, nz(q, 40, 3, 92)); thin = sstep(.026, .0015, d+.006*nz(q, 24, 3, 93)); C = mix(C, (.170, .118, .105), thin*.60); ew = edge_wear(q, .0025, .8, 94); C = mix(C, (.26, .235, .245), ew*.55); R = lerp(R, .34, ew*.6)
        ash = sstep(.25, .8, .5*nz(q, 7, 4, 95)+.5*nz(q, 60, 3, 96)+.2*q.m['fr'])*.5; C = mix(C, (.21, .20, .195), ash*.55); R = lerp(R, .75, ash); char = q.m['glow']; C = mix(C, (.085, .030, .018), np.clip(char*.9, 0, 1)); R = lerp(R, .7, q.m['core']); r = dict(col=C, rough=R, metal=0*n+.0)
        r = over(r, blk(q), q.m['fr']); gold = bronze(q, (.56, .41, .23), (.10, .075, .05), .40, .10, 5); tl = np.clip(np.exp(-((q.m['fe']-.0085)/.0026)**2)+np.exp(-((q.m['ho']-.0040)/.0018)**2)*(q.m['ho'] > .0004), 0, 1)*sstep(.25, .55, .5+.6*nz(q, 30, 3, 97)); r = over(r, gold, np.clip(np.maximum(tl, q.m['gild']*sstep(.35, .6, .5+.6*nz(q, 24, 3, 99))), 0, 1)*q.m['fr']*.85); dk = np.clip(q.m['bl']*.65+q.m['bb']*.5, 0, 1)*q.m['fr']; r['col'] = r['col']*(1-.7*dk)[..., None]; r['rough'] = lerp(r['rough'], .85, dk)
        tk = q.m['txt']; r['col'] = r['col']*(1-.7*tk)[..., None]; hot = sstep(.55, .95, nz(q, 34, 3, 98)*.35+.62); inner = np.exp(-q.m['ho']/.0055)*(q.m['ho'] < .05)*q.m['fr']; em = np.clip(np.maximum(q.m['core']*(.72+.28*hot), q.m['glow']**2*.32), 0, 1); em = np.maximum(em, tk*.55*(.6+.4*hot)); em = np.maximum(em, inner*.16*sstep(1.75, .45, q.y))
        r['emit'] = em; r['occ'] = 1-.6*q.m['core']; return r
    def inwall(q): r = blk(q); r['rough'] = r['rough']*.4+.45; r['col'] = r['col']*.6; n = .5+.5*nz(q, 24, 4, 44); hole = '_' in q.name and 'W0' not in q.name; r['emit'] = (.10+.42*n**2)*np.interp(q.P0[..., 1], [.5, 1.2, 1.5], [1, .85, .7]) if hole else 0*n; return r
    ch = slab('blade', g, z, step=.030, tol=.0011, ky=2.4, bstep=.034, detail=det, paint=paint, wpaint=inwall, wdetail=hammered(.0004, 40), split=[1.36], dens=1., wdens=.7)
    # ember glass pane in the rose window
    pane = sg.Point(-.004, .672).buffer(.0815, 24); pz = lambda x, y: .0052+0*np.asarray(x)
    def pd(q): w, i, v = cells(np.stack([q.x+.004*nz(q, 50, 2, 1), q.y], -1), .021, 7); q.m['l'] = w; q.m['i'] = i; return .0012*sstep(0, .003, w)+.0005*nz(q, 70, 3, 2)
    def pp(q): l = sstep(.0004, .0016, q.m['l']); C = lerp(np.array([.05, .012, .006], f4), np.array([.30, .075, .022], f4), (l*(.35+.65*q.m['i']))[..., None]); r_ = np.hypot(q.x+.004, q.y-.672); return dict(col=C, rough=.16+0*l, metal=0*l, emit=np.clip(l*(.34+.40*q.m['i'])*(1.15-.6*r_/.08)+.42*np.exp(-(r_/.024)**2), 0, 1))
    ch += slab('pane', pane, pz, step=.045, tol=.0015, detail=pd, paint=pp, wall=None, dens=.8)
    # ---- guard: one wing raised, one wing fallen
    arm = iron(15, (.225, .220, .222), (.036, .034, .037), rust=.08, wear=1.35, rough=.40)
    def fe_(L_, W_, bend, brk, seed, th=.0068):
        gp, cl = feather(L_, W_, bend, broken=brk); FD = SDF(gp); fz = lambda x, y: np.maximum(smin(np.maximum(.0006+FD(x, y)*.42, 0), th*np.interp(np.asarray(x)/L_, [0, .3, 1], [1.15, 1, .55]), .0016), .0002)
        def fd(q): v = q.y-cl(q.x); rach = np.exp(-(v/(.0024*(1.3-q.x/L_)))**2); barb = np.sin((q.x*.80-np.abs(v)*1.0)*820+1.5*nz(q, 30, 2, seed)); q.m['r'] = rach; dd = FD(q.x, q.y); bv = np.exp(-((dd-.0085)/.0011)**2); spl_ = sstep(.93, .99, np.sin((q.x*.80-np.abs(v)*1.0)*70+seed*2.1+1.2*nz(q, 18, 2, seed+1))); q.m['sp'] = spl_*sstep(.004, .010, np.abs(v)); return .0020*rach+.00013*barb*(1-rach)*sstep(.009, .012, dd)-.0010*bv-.0012*q.m['sp']+hammered(.00025, 40)(q)
        def fp(q): r = arm(q); e = sstep(.0075, .0010, FD(q.x, q.y)+.0022*nz(q, 60, 3, seed)); r['col'] = mix(r['col'], (.44, .43, .425), e*.70); r['rough'] = lerp(r['rough'], .30, e*.7); r['col'] = r['col']*(1-.6*q.m.get('sp', 0*e))[..., None]; root = sstep(.42, .05, q.x/L_); r = over(r, bronze(q, (.50, .37, .21), (.09, .07, .05), .42, .1, seed), root*q.m.get('r', 0*e)*.9); r['emit'] = 0*e; return r
        return slab(f'f{seed}', gp, fz, step=.030, tol=.0011, ky=1., bstep=.045, feats=[[(L_*.04, 0), (L_*.45, float(cl(L_*.45))), (L_*.9*(brk or 1), float(cl(L_*.9*(brk or 1))))]], detail=fd, paint=fp, wall=False, dens=.62)
    def wing(sgn, base, spread, scale, broken, seed, lift):
        out = []; n = 7
        for i in range(n):  # primaries
            a = base+spread*i/(n-1); L_ = scale*np.interp(i/(n-1), [0, .35, 1], [.430, .450, .290]); r0 = np.array([.066+.020*np.cos(np.radians(a)), .268+.052*np.sin(np.radians(a))+.005*i]); out.append((L_, .062, .115*lift, a, r0, (i-3)*.0021, broken.get(i), seed+i))
        for i in range(5):  # coverts, both faces
            a = base+4+spread*(i+.25)/5; L_ = scale*np.interp(i/4, [0, 1], [.255, .175])
            for zz in (1, -1): out.append((L_, .050, .10*lift, a, np.array([.060, .262+.013*i]), zz*(.0135+.0010*i), None, seed+20+i+(6 if zz < 0 else 0)))
        res = []
        for L_, W_, b, a, r0, zo, brk, sd in out:
            ca, sa_ = np.cos(np.radians(a)), np.sin(np.radians(a)); cone = .10*np.sign(zo)*0
            def f(P, ca=ca, sa_=sa_, r0=r0, zo=zo): x, y, z_ = P[..., 0], P[..., 1], P[..., 2]; X = r0[0]+x*ca-y*sa_; Y = r0[1]+x*sa_+y*ca; return np.stack([sgn*X, Y, sgn*(z_+zo) if sgn < 0 else z_+zo], -1)
            res += xform(f, fe_(L_, W_, b, brk, sd))
        return res
    ch += wing(1, 0, 60, 1.05, {}, 100, 1.); ch += wing(-1, -36, 56, 1.0, {1: .62, 4: .52}, 200, -1.)
    # wing arms (carpal bones) with talons
    def armt(nm, pts, r): pts = np.array(pts, float); return tube(nm, pts, r, np.array(r)*.95, X=(0, 0, 1), n=2.2, seg=10, rings=np.linspace(0, 1, 11), detail=lambda q: hammered(.0005, 40)(q)+.0011*np.sin(q.t*330)*np.exp(-((q.t-.06)/.05)**2), paint=arm, dens=.8)
    ch.append(armt('arm1', [(.05, .262, 0), (.11, .288, 0), (.155, .345, 0), (.165, .415, 0), (.150, .470, 0)], [.030, .026, .021, .013, .0005])); ch.append(armt('arm2', [(-.05, .258, 0), (-.11, .240, 0), (-.160, .196, 0), (-.182, .140, 0), (-.178, .088, 0)], [.030, .026, .021, .013, .0005]))
    # central gothic block with an ember eye
    bg = poly(crv([(0, .520, 1), (.030, .445), (.078, .395, 1), (.092, .300), (.070, .215, 1), (.030, .205), (0, .178, 1), (-.030, .205), (-.070, .215, 1), (-.092, .300), (-.078, .395, 1), (-.030, .445)], 7, True)); BD = SDF(bg); eye = SDF(poly(crv([(0, .400, 1), (.0245, .318), (0, .240, 1), (-.0245, .318)], 10, True)))
    bz = lambda x, y: np.maximum(smin(.024+np.maximum(BD(x, y), 0)*.85, np.interp(y, [.178, .30, .42, .52], [.044, .052, .044, .032]), .006), .001)
    def bd(q): e = eye(q.x, q.y); q.m['eye'] = e; w, i, v = cells(np.stack([q.x, q.y], -1), .017, 17); q.m['cw'] = w; ins = sstep(-.0004, .0006, e); return hammered(.0006, 34)(q)+.0055*np.exp(-((e+.0050)/.0030)**2)-.0070*ins*(1-.75*np.clip(e/.022, 0, 1)**.7)-.0012*ins*sstep(.0012, .0002, w)-.0022*np.exp(-((BD(q.x, q.y)-.012)/.0022)**2)
    def bp(q):
        r = arm(q); e = q.m.get('eye', None)
        if e is None: r['emit'] = 0*q.s; return r
        r = over(r, bronze(q, (.56, .41, .23), (.10, .075, .05), .40, .1, 6), np.exp(-((e+.0050)/.0036)**2)*.9); ins = sstep(-.0002, .0006, e); crk = sstep(.0016, .0004, q.m['cw']); r = over(r, dict(col=np.array([.11, .030, .014], f4)*(1+0*crk)[..., None], rough=.14, metal=0), ins); slit = np.exp(-(q.x/(.0032+.0*q.y))**2)*sstep(.0, .010, e); r['emit'] = ins*np.clip(.16+.55*crk+slit, 0, 1); return r
    ch += slab('block', bg, bz, step=.024, tol=.0010, detail=bd, paint=bp, wpaint=arm, wdetail=hammered(.0006, 34), dens=1.)
    # grip + collars
    gy = np.array([-.440, -.32, -.20, -.13, 0, .10, .20]); G = tube('grip', np.stack([0*gy, gy, 0*gy], 1), [.0315, .0350, .0335, .0330, .0360, .0355, .0340], [.0270, .0300, .0290, .0285, .0310, .0305, .0290], n=2.25, seg=20, rings=np.linspace(0, 1, 15), detail=wrap_leather(46, .0030, 1, False), dens=.85, paint=None)
    def gpnt(q): r = leather(q, (.095, .060, .050), .60, 1.3, 6, .3); cl = ph('fabric_leather_02', q.s, q.t, .33).mean(-1); r['col'] = r['col']*(1-.55*q.m['groove'])[..., None]*(.72+.8*cl)[..., None]; return r
    G.paint = gpnt; ch.append(G); prof = np.array([-.013, -.011, -.004, .004, .011, .013]); pr = np.array([.0, .0060, .0100, .0100, .0060, .0])
    for k, (y, r0) in enumerate(((-.135, .0345), (.176, .0360))): ch.append(tube(f'ring{k}', np.stack([0*prof, y+prof*1.25, 0*prof], 1), r0+pr, r0*.86+pr, n=2.2, seg=20, detail=lambda q, y=y: hammered(.0005, 34)(q)-.0016*np.exp(-((q.P0[..., 1]-y)/.0026)**2), paint=arm))
    # pommel: gothic cage around a coal, crowned by a spire
    ch.append(tube('col', [[0, y, 0] for y in (-.482, -.478, -.462, -.446, -.428, -.424)], [.020, .034, .0415, .0420, .0385, .032], [.018, .031, .0375, .0380, .0345, .028], n=2.1, seg=18, detail=lambda q: hammered(.0005, 34)(q)-.0016*np.exp(-((q.P0[..., 1]+.454)/.0024)**2), paint=arm))
    def coal(q): w, i, v = cells(q.P0, .017, 5); r_ = sstep(.0030, .0004, w); return dict(col=np.array([.05, .022, .016], f4)*(1+0*w)[..., None], rough=.7+0*w, metal=0*w, emit=np.clip(.26+.74*r_, 0, 1))
    ch.append(tube('coal', [[0, y, 0] for y in (-.578, -.574, -.555, -.530, -.505, -.484, -.480)], [.0005, .0120, .0240, .0290, .0240, .0120, .0005], seg=12, detail=lambda q: -.0022*sstep(.0030, .0002, cells(q.P0, .017, 5)[0])+.0010*nz(q, 60, 3, 2), paint=coal))
    for k in range(6):
        a = k*np.pi/3+np.pi/6; ys = np.array([-.468, -.485, -.510, -.540, -.566, -.586, -.600]); rr = np.array([.030, .0375, .0425, .0415, .0330, .0200, .0100]); rib = np.stack([rr*np.cos(a), ys, rr*np.sin(a)], 1); ch.append(tube(f'rib{k}', rib, [.0058, .0056, .0050, .0050, .0054, .0060, .0050], [.0046, .0044, .0040, .0040, .0044, .0050, .0046], X=(np.cos(a), 0, np.sin(a)), n=3, seg=6, rings=np.linspace(0, 1, 7), detail=hammered(.0003, 60), paint=arm, dens=.7))
    ch.append(tube('spire', [[0, y, 0] for y in (-.6300, -.6290, -.6220, -.6120, -.6040, -.5960, -.5900, -.5820, -.5780)], [.0004, .0035, .0068, .0098, .0128, .0175, .0190, .0150, .006], seg=12, rings=np.linspace(0, 1, 9), detail=hammered(.0004, 60), paint=arm))
    return dict(groups=[dict(name='requiem', charts=ch, W=2048, H=2048, emissive=[1., .30, .055], estr=4., pad=4)], ao=.16, post=requiem_fx, info=info(3.10, .62, .034, -.27, [.03, .56, 0], [.05, 2.40, 0], .15, .62, 2.46, 58., hit2=dict(note='wing guard, optional', a=[-.30, .20, 0], b=[.36, .42, 0], r=.07)))
def requiem_fx(g): pass
