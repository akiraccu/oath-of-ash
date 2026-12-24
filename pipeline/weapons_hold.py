"""python weapons_hold.py out.jpg weapon[:clip[:frame]] ... : holds weapons in the canonical mannequin's right fist (kit.add_sockets weapon_r), close-ups + swing + edge-lead angle."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf_kit import *
import view3d as V
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); G = ROOT+'/game/weapons/'
def scene(bd, sk, clip, f, items, scale=1.):
    r, t = clip.pose(f); r2 = sk.r.copy(); t2 = sk.t.copy(); ix = clip.skel.ix
    for n, i in sk.ix.items():
        if n in ix: r2[i] = r[ix[n]] if not n.startswith(('weapon', 'shield')) else sk.r[i]
    for b in clip.pos: t2[sk.ix[b]] = t[ix[b]]
    M, P, Q = V.skin_mats(sk, r2, t2); o = []
    for p in bd: a, n = V.skin(p, M); o.append((a, n, p['UV'], p['I'], (.52, .55, .60) if p['tex'] is None else p['color'], p['tex']))
    for prims, bone, q, off in items:
        w = sk.ix[bone]; R1 = R.from_quat(Q[w]); Rw = R1*R.from_quat(q)
        for a, n, uv, I, c, tx in prims: o.append((Rw.apply(a)*1.+P[w]+R1.apply(off), Rw.apply(n), uv, I, c, tx))
    return o, P, Q
if __name__ == '__main__':
    out = sys.argv[1]; char = os.environ.get('CHAR'); base = add_sockets(load_skeleton()); bd, sk = V.load_body(char or UAL2, None if char else base); clips = {**load_clips(UAL1, base, names=['Sword_Idle', 'Sword_Attack']), **load_clips(UAL2, base, names=['Sword_Regular_A', 'Sword_Regular_B', 'Idle_Shield_Loop'])}; print(list(clips)); rows = []
    for a in sys.argv[2:]:
        nm = a; J = json.load(open(G+'weapons.json')); it = [(V.load_static(G+nm+'.glb'), 'weapon_r', [0, 0, 0, 1], np.zeros(3))]; tiles = []; L = J[nm]['length']
        for view in ((-.75, .25, .6), (.35, .2, .95), (-1, .1, -.35)):
            pr, P, Q = scene(bd, sk, clips['Sword_Idle'], 10, it); c = P[sk.ix['weapon_r']]; tiles.append(V.draw(pr, view, c, .17, 330, False)[0])
        for f in (0, 8, 13, 18): pr, P, Q = scene(bd, sk, clips['Sword_Regular_A'], f, it); tiles.append(V.draw(pr, 'q', np.array([P[sk.ix['pelvis'], 0], 1.0, P[sk.ix['pelvis'], 2]]), 1.25 if L < 1.5 else 1.7, 330)[0])
        im = V.Image.new('RGB', (330*len(tiles), 330)); [im.paste(t, (330*i, 0)) for i, t in enumerate(tiles)]; V.ImageDraw.Draw(im).text((6, 6), nm, fill=(255, 255, 0)); rows.append(im)
    W = V.Image.new('RGB', (rows[0].width, 330*len(rows))); [W.paste(r_, (0, 330*i)) for i, r_ in enumerate(rows)]; W.save(out, quality=90)
    for cn in ('Sword_Regular_A', 'Sword_Regular_B', 'Sword_Attack'):
        if cn not in clips: continue
        c = clips[cn]; w = base.ix['weapon_r']; T = []; X = []
        for f in range(c.frames): P, Q = c.fk(f); q = R.from_quat(Q[w]); T.append(P[w]+q.apply([0, .8, 0])); X.append(q)
        T = np.array(T); v = np.gradient(T, axis=0)*c.fps; sp = np.linalg.norm(v, axis=1); k = int(sp.argmax()); loc = np.array([X[f].inv().apply(v[f]) for f in range(c.frames)]); s_ = sp > .5*sp.max(); ang = np.degrees(np.arctan2(loc[:, 2], loc[:, 0])); print(cn, 'peak tip speed %.1f m/s at frame %d' % (sp[k], k), 'edge-lead angle at peak %.0f deg (0 = +X leads)' % ang[k], 'over the cut', np.round(ang[s_]).astype(int).tolist())
