"""Contact sheets for the loco library: shield + weapon on the sockets (also on the mannequin), root shown moving at the clip's ground speed, trails, single poses in a row."""
from anim_loco_rig import *
import view3d as V3
from PIL import Image, ImageDraw
import os; GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game')
_B = {}
def body(char):
    if char not in _B:
        if len(_B) > 1: _B.clear()
        prims, bs = V3.load_body(char or UAL2); bs = add_sockets(bs); _B[char] = (prims, bs, {})
    return _B[char]
def static(p, C={}):
    if p not in C: C[p] = V3.load_static(p)
    return C[p]
SHIELD_ARM = dict(q=[.4255, -.5647, -.5647, .4255], p=[-.0917, .1943, 0.])   # recommended mount: fist on the grip, elbow end tilted 16 deg off the forearm + 1.5 cm, so that the couter stays behind the plate (measured on player.glb)
OPT = dict(mount='game')   # 'game' = player.json shield_arm, 'rec' = SHIELD_ARM
def info():
    import json; return json.load(open(GAME+'/char/player.json'))
def mount(p):
    """how the kite shield sits on shield_l. The proxy is modelled in the socket's own frame."""
    if not p.endswith('kshield.glb'): return R.identity(), np.zeros(3)
    h = (info().get('shield_arm') if OPT['mount'] == 'game' else None) or SHIELD_ARM; return R.from_quat(h['q']), np.array(h['p'], float)
def drive(bs, rot):
    """the game's helper bones (player.json drivers): pauldrons and knee cops follow a fraction of the upper arm / shin"""
    if 'pauldron_l' not in bs.ix: return
    for d in info().get('drivers', []):
        b, a = bs.ix[d['bone']], bs.ix[d['source']]; v = (R.from_quat(rot[:, a])*R.from_quat(bs.r[a]).inv()).as_rotvec(); n = np.linalg.norm(v, axis=1, keepdims=True); v = v*np.minimum(1, np.radians(d['max_deg'])/np.maximum(n, 1e-9))*d['factor']; rot[:, b] = (R.from_rotvec(v)*R.from_quat(bs.r[b])).as_quat()
def on_body(c, bs, ms):
    rot = np.repeat(bs.r[None], c.frames, 0)
    for i, n in enumerate(bs.names):
        if n in c.skel.ix: rot[:, i] = c.rot[:, c.skel.ix[n]]
    drive(bs, rot)
    return Clip(c.name, bs, rot, {k: v*ms for k, v in c.pos.items() if k in bs.ix}, c.fps, c.loop)
def tiles(c, frames, views, size, char, weapon, blade, shield=None, half=1.35, cy=.95, trail=True, follow=True, speed=0., wbone='weapon_r', prop=None):
    prims, bs, _ = body(char); ms = bs.fk()[0][bs.ix['pelvis'], 1]/.917 if char else 1.; b = on_body(c, bs, ms); P, M = fkb(b); wi, si = bs.ix[wbone], bs.ix['shield_l']; tip = P[:, wi]+M[:, wi, :, 1]*blade; out = {v: [] for v in views}
    for f in frames:
        r, t = b.pose(f); MM = V3.skin_mats(bs, r, t)[0]; pw = [(*V3.skin(p, MM), p['UV'], p['I'], p['color'], p['tex']) for p in prims]; wq = R.from_matrix(M[f, wi]); wx = P[f, wi]
        if weapon: pw += [(wq.apply(a)+wx, wq.apply(n), u, i, col, tx) for a, n, u, i, col, tx in static(weapon)]
        elif blade:
            for a, e, w, d_, col, ox in ((.02, blade, .026, .006, (.7, .78, .9), 0), (-.18, .02, .016, .016, (.25, .15, .08), 0), (.05, blade*.96, .008, .009, (1, .08, .05), .024), (.0, .03, .09, .014, (.5, .45, .3), 0)): v, I = V3._tube(a, e, w, d_); v = v+[ox, 0, 0]; pw.append((wq.apply(v)+wx, V3._vn(wq.apply(v), I), np.zeros((36, 2)), I, col, None))
        if shield: hq, hp = mount(shield); sq = R.from_matrix(M[f, si])*hq; sx = P[f, si]+M[f, si]@hp; pw += [(sq.apply(a)+sx, sq.apply(n), u, i, col, tx) for a, n, u, i, col, tx in static(shield)]
        if prop is not None: oi = bs.ix['weapon_l']; oq = R.from_matrix(M[f, oi]); pw += [(oq.apply(a)+P[f, oi], oq.apply(n), u, i, col, tx) for a, n, u, i, col, tx in static(prop)]
        ce = np.array([P[f, bs.ix['pelvis'], 0] if follow else 0, cy, P[f, bs.ix['pelvis'], 2] if follow else 0]); 
        for vw in views:
            im, (r_, u_) = V3.draw(pw, vw, ce, half, size); q = ImageDraw.Draw(im); off = np.outer(np.arange(c.frames)-f, [0, 0, speed/60.])
            if trail and f > 0 and (weapon or blade): q.line([(size/2+float((p-ce)@r_)*size/2/half, size/2-float((p-ce)@u_)*size/2/half) for p in tip[max(0, f-20):f+1]], fill=(255, 150, 60), width=2)
            q.text((3, 3), f'{f/c.fps:.2f} f{f}', fill=(255, 255, 255)); out[vw].append(im)
    return out
def sheet(clips, out, A, views=('q', 'side', 'front', 'qb'), n=10, size=230, frames=None, cols=9, **kw):
    """A(clip) -> dict(char, weapon, blade, shield)"""
    rows = []
    for c in clips:
        fr = [min(f, c.frames-1) for f in frames] if frames else [int(round((c.frames-1)*k/(n-1 if not c.loop else n))) for k in range(n)]; T = tiles(c, fr, views, size, **{**A(c), **kw})
        if len(fr) == 1: rows.append((f'{c.name} {c.length:.2f}s  '+' | '.join(views), [T[v][0] for v in views]))
        else: rows += [(f'{c.name} [{v}] {c.length:.2f}s', T[v][k:k+cols]) for k in range(0, len(fr), cols) for v in views]
    W = Image.new('RGB', (size*max(len(r[1]) for r in rows), (size+13)*len(rows))); d = ImageDraw.Draw(W)
    for j, (tx, ims) in enumerate(rows):
        d.text((4, j*(size+13)+1), tx, fill=(255, 220, 90))
        for k, i in enumerate(ims): W.paste(i, (k*size, j*(size+13)+13))
    W.save(out, quality=88); return out
